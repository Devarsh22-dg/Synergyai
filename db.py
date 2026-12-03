"""Storage abstraction for ScopeForge's user accounts.

The rest of the app (auth.py) only calls the functions below — it never
touches SQL or a file path directly. That boundary is deliberate: today this
is backed by a local SQLite file (free, zero-setup, good for development and
testing), but SQLite's file is NOT persistent on Streamlit Community Cloud
(its filesystem is ephemeral and gets wiped on every redeploy). Moving to a
real backend — Postgres, Supabase, a client's own SQL instance — later means
writing one new class that implements the same functions below and pointing
get_storage() at it. Nothing in auth.py or synergyai_app.py should need to
change.

Schema (users):
    id, username, email, password_hash, email_verified (0/1, currently always
    set true at signup — email OTP verification was removed 2026-08-17),
    mfa_enabled (0/1, reserved for a future phase), created_at

Schema (prefs):
    username, key, value — small per-user settings such as which project was
    last open. Kept separate from projects on purpose: an earlier attempt
    stored it as a reserved entry inside the projects set, which meant every
    place that listed projects had to remember to filter it out or it showed
    up as a phantom project.

Schema (projects):
    username, name, data (the project dict as JSON), updated_at.
    Added 2026-12-02: project work previously lived only in st.session_state,
    so creating a project, naming a client or uploading documents survived
    exactly until the next page refresh, after which init_projects() rebuilt
    the three hardcoded starters and the work was gone with no warning.
    Projects are keyed by username, so each account sees only its own.
"""
import os
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

DB_PATH = os.environ.get("SCOPEFORGE_DB_PATH", os.path.join(os.path.dirname(__file__), "scopeforge.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    email_verified INTEGER NOT NULL DEFAULT 0,
    mfa_enabled INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
    username TEXT NOT NULL,
    name TEXT NOT NULL,
    data TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (username, name)
);

CREATE TABLE IF NOT EXISTS prefs (
    username TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY (username, key)
);
"""


@contextmanager
def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _connect() as conn:
        conn.executescript(SCHEMA)


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


# --- Users ---

def create_user(username, email, password_hash):
    """Creates an unverified user (email_verified=0). Raises sqlite3.IntegrityError
    if the username or email is already taken — callers should catch this and show
    a friendly message rather than letting it surface raw."""
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO users (username, email, password_hash, email_verified, mfa_enabled, created_at) "
            "VALUES (?, ?, ?, 0, 0, ?)",
            (username, email, password_hash, _now_iso()),
        )
        return cur.lastrowid


def update_pending_user(user_id, username, password_hash):
    """Updates an unverified account's username/password — handles a
    pre-existing unverified row left over from before email OTP verification
    was removed, or a create_user() that partially failed previously. Only
    ever call this on a row where email_verified = 0; verified accounts must
    not be silently modified this way."""
    with _connect() as conn:
        conn.execute(
            "UPDATE users SET username = ?, password_hash = ? WHERE id = ? AND email_verified = 0",
            (username, password_hash, user_id),
        )


def get_user_by_username(username):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        return dict(row) if row else None


def get_user_by_email(email):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return dict(row) if row else None


def mark_email_verified(user_id):
    with _connect() as conn:
        conn.execute("UPDATE users SET email_verified = 1 WHERE id = ?", (user_id,))


def get_all_verified_users():
    """Used to build the credentials dict streamlit-authenticator needs at login time."""
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM users WHERE email_verified = 1").fetchall()
        return [dict(r) for r in rows]


# --- Projects ---

def save_projects(username, projects):
    """Writes this user's whole project set, replacing what was stored.

    Whole-set rather than per-project because a save also has to capture
    deletions and renames, and the set is small (a handful of projects per
    user). Values are JSON, so the project dict's shape can change without a
    migration — a key added to default_project() simply appears on next save.
    """
    if not username:
        return
    now = _now_iso()
    with _connect() as conn:
        conn.execute("DELETE FROM projects WHERE username = ?", (username,))
        conn.executemany(
            "INSERT INTO projects (username, name, data, updated_at) VALUES (?, ?, ?, ?)",
            [(username, name, json.dumps(data), now) for name, data in projects.items()],
        )


def load_projects(username):
    """Returns {name: project_dict} for this user, or {} if they have none.

    A row whose JSON will not parse is skipped rather than raising: one bad
    row should not make every project unreachable.
    """
    if not username:
        return {}
    out = {}
    with _connect() as conn:
        for row in conn.execute(
            "SELECT name, data FROM projects WHERE username = ? ORDER BY name", (username,)
        ):
            try:
                out[row["name"]] = json.loads(row["data"])
            except (ValueError, TypeError):
                continue
    return out


def set_pref(username, key, value):
    if not username:
        return
    with _connect() as conn:
        conn.execute(
            "INSERT INTO prefs (username, key, value) VALUES (?, ?, ?) "
            "ON CONFLICT(username, key) DO UPDATE SET value = excluded.value",
            (username, key, str(value)),
        )


def get_pref(username, key, default=None):
    if not username:
        return default
    with _connect() as conn:
        row = conn.execute(
            "SELECT value FROM prefs WHERE username = ? AND key = ?", (username, key)
        ).fetchone()
        return row["value"] if row else default
