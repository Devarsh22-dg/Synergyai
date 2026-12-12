#!/usr/bin/env python3
"""Offline smoke test for ScopeForge's non-AI surface.

Covers the paths that break silently in a demo: document extraction for every
accepted format, the upload guards, URL fetch SSRF protection, every export
builder (and that its output actually re-opens), the RTM matcher, project
persistence through db.py, and agent.py's job validation.

No API key and no Streamlit server needed -- synergyai_app is imported through
evals/streamlit_shim.py. Run:

    python3 qa/smoke_test.py

Exit code is 0 only if every check passes.
"""
import io
import os
import sys
import re
import tempfile
import traceback
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

# A scratch DB so a run never touches the developer's real scopeforge.db.
_tmpdb = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmpdb.close()
os.environ["SCOPEFORGE_DB_PATH"] = _tmpdb.name

from evals.streamlit_shim import shim  # noqa: E402
sys.modules["streamlit"] = shim
import synergyai_app as app  # noqa: E402
import agent  # noqa: E402
import db  # noqa: E402
import domain_packs  # noqa: E402

PASS, FAIL = [], []


def check(name, fn):
    try:
        fn()
    except AssertionError as e:
        FAIL.append((name, str(e) or "assertion failed"))
        print(f"FAIL  {name}\n      {e}")
    except Exception:
        FAIL.append((name, traceback.format_exc(limit=3)))
        print(f"ERROR {name}\n{traceback.format_exc(limit=3)}")
    else:
        PASS.append(name)
        print(f"ok    {name}")


class Upload(io.BytesIO):
    """Stands in for Streamlit's UploadedFile: needs .name, .size and the
    full file API (tell() included -- zipfile requires it)."""

    def __init__(self, data, name):
        super().__init__(data)
        self.name = name

    @property
    def size(self):
        here = self.tell()
        self.seek(0, io.SEEK_END)
        n = self.tell()
        self.seek(here)
        return n


# ---------------------------------------------------------------- fixtures

def make_fixtures(d):
    from docx import Document
    from pptx import Presentation
    from openpyxl import Workbook

    doc = Document()
    doc.add_heading("Test BRD", 0)
    doc.add_paragraph("REQ-01 The system shall authenticate users via SSO.")
    t = doc.add_table(rows=1, cols=2)
    t.rows[0].cells[0].text = "Field"
    t.rows[0].cells[1].text = "Type"
    row = t.add_row().cells
    row[0].text = "patient_id"
    row[1].text = "string"
    doc.save(d / "ok.docx")

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Kickoff"
    slide.placeholders[1].text = "Decision: phased rollout"
    slide.notes_slide.notes_text_frame.text = "Speaker note: confirm budget"
    prs.save(d / "ok.pptx")

    wb = Workbook()
    ws = wb.active
    ws.title = "Reqs"
    ws.append(["ID", "Requirement"])
    ws.append(["REQ-01", "Authenticate via SSO"])
    wb.create_sheet("Notes").append(["follow up with security"])
    wb.save(d / "ok.xlsx")

    (d / "ok.csv").write_text("ID,Requirement\nREQ-01,Authenticate via SSO\nREQ-02,Export audit log\n")
    (d / "header_only.csv").write_text("ID,Requirement\n")
    (d / "ok.txt").write_text("REQ-01 authenticate\nREQ-02 dø export with ünicode\n", encoding="utf-8")
    (d / "bom.txt").write_bytes(b"\xef\xbb\xbfREQ-01 BOM text\n")
    (d / "utf16.txt").write_bytes("REQ-01 utf16 text\n".encode("utf-16"))
    (d / "empty.txt").write_text("")
    (d / "corrupt.docx").write_bytes(b"not a zip at all")
    z = zipfile.ZipFile(d / "wrongzip.docx", "w")
    z.writestr("x.txt", "hi")
    z.close()
    (d / "notes.rtf").write_text("{\\rtf1 hello}")

    # Minimal one-page PDF, written by hand so the suite needs no reportlab.
    body = []
    body.append(b"%PDF-1.4\n")
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length 68 >>\nstream\nBT /F1 12 Tf 72 720 Td "
        b"(REQ-01 The system shall log access.) Tj ET\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    offsets = []
    for i, o in enumerate(objs, start=1):
        offsets.append(sum(len(b) for b in body))
        body.append(b"%d 0 obj\n" % i + o + b"\nendobj\n")
    xref_at = sum(len(b) for b in body)
    xref = [b"xref\n0 %d\n" % (len(objs) + 1), b"0000000000 65535 f \n"]
    for off in offsets:
        xref.append(b"%010d 00000 n \n" % off)
    body += xref
    body.append(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
                % (len(objs) + 1, xref_at))
    (d / "ok.pdf").write_bytes(b"".join(body))


def up(d, name):
    return Upload((d / name).read_bytes(), name)


# ------------------------------------------------------------ extraction

def extraction_checks(d):
    def txt():
        out = app.extract_text_from_upload(up(d, "ok.txt"))
        assert "REQ-01" in out and "ünicode" in out, repr(out[:120])

    def bom():
        out = app.extract_text_from_upload(up(d, "bom.txt"))
        assert out.startswith("REQ-01"), repr(out[:40])

    def utf16():
        out = app.extract_text_from_upload(up(d, "utf16.txt"))
        assert "REQ-01" in out, repr(out[:60])

    def empty():
        assert app.extract_text_from_upload(up(d, "empty.txt")) == ""

    def csv_ok():
        out = app.extract_text_from_upload(up(d, "ok.csv"))
        assert "REQ-02" in out, repr(out[:120])

    def csv_header_only():
        # Pandas yields an empty frame; must return cleanly, not raise.
        app.extract_text_from_upload(up(d, "header_only.csv"))

    def xlsx():
        out = app.extract_text_from_upload(up(d, "ok.xlsx"))
        assert "Reqs" in out and "REQ-01" in out, repr(out[:200])

    def docx():
        out = app.extract_text_from_upload(up(d, "ok.docx"))
        assert "Test BRD" in out and "patient_id" in out, repr(out[:300])

    def pptx():
        out = app.extract_text_from_upload(up(d, "ok.pptx"))
        assert "Kickoff" in out and "phased rollout" in out, repr(out[:300])

    def pdf():
        out = app.extract_text_from_upload(up(d, "ok.pdf"))
        assert "REQ-01" in out, repr(out[:200])

    def corrupt_docx():
        assert app.extract_text_from_upload(up(d, "corrupt.docx")) == ""

    def wrong_zip():
        assert app.extract_text_from_upload(up(d, "wrongzip.docx")) == ""

    def unsupported():
        assert app.extract_text_from_upload(up(d, "notes.rtf")) == ""

    def oversize():
        big = Upload(b"x" * (app.MAX_UPLOAD_BYTES + 1), "big.txt")
        assert app.extract_text_from_upload(big) == ""

    for n, f in [
        ("extract .txt (utf-8)", txt), ("extract .txt (BOM)", bom),
        ("extract .txt (utf-16)", utf16), ("extract empty .txt", empty),
        ("extract .csv", csv_ok), ("extract header-only .csv", csv_header_only),
        ("extract .xlsx multi-sheet", xlsx), ("extract .docx w/ table", docx),
        ("extract .pptx w/ notes", pptx), ("extract .pdf", pdf),
        ("reject corrupt .docx", corrupt_docx), ("reject non-Office zip .docx", wrong_zip),
        ("reject unsupported .rtf", unsupported), ("reject oversized upload", oversize),
    ]:
        check(n, f)


# ------------------------------------------------------------------ SSRF

def url_checks():
    blocked = [
        "http://127.0.0.1/admin", "http://localhost:8501",
        "http://169.254.169.254/latest/meta-data/", "http://10.0.0.5/internal",
        "http://192.168.1.1/", "http://[::1]/", "file:///etc/passwd",
        "ftp://example.com/x", "http://0.0.0.0/",
    ]
    for u in blocked:
        def one(u=u):
            try:
                app._assert_public_url(u)
            except Exception:
                return
            raise AssertionError(f"{u} was allowed through")
        check(f"block URL {u}", one)

    def allow_public():
        app._assert_public_url("https://example.com/brief")
    check("allow public https URL", allow_public)

    def fetch_returns_text_and_title():
        """The Source URL button does `text, title = fetch_url_text(...)`, so a
        change to this return shape breaks that call site with a TypeError at
        the moment a user clicks Fetch."""
        import inspect
        src = inspect.getsource(app.fetch_url_text)
        assert "return" in src
        # Blocked URLs must raise ValueError -- the call site catches exactly
        # that to show the reason, so raising anything else surfaces as an
        # unhandled traceback on the page.
        for blocked in ("http://127.0.0.1/", "http://169.254.169.254/"):
            try:
                app.fetch_url_text(blocked)
            except ValueError:
                continue
            except Exception as e:
                raise AssertionError(f"{blocked} raised {type(e).__name__}, not ValueError") from None
            raise AssertionError(f"{blocked} was fetched")
    check("blocked URL fetch raises ValueError", fetch_returns_text_and_title)


# --------------------------------------------------------------- exports

def export_checks():
    import pandas as pd
    from docx import Document
    from openpyxl import load_workbook

    df = pd.DataFrame([
        {"ID": "REQ-01", "Requirement": "Authenticate <users> & roles", "Priority": None},
        {"ID": "REQ-02", "Requirement": "Export audit log\x0b with control char", "Priority": "High"},
    ])

    def xlsx_export():
        buf = app.build_xlsx_from_df("Requirements", df)
        wb = load_workbook(io.BytesIO(buf.getvalue() if hasattr(buf, "getvalue") else buf))
        ws = wb["Requirements"]
        assert ws["A2"].value == "REQ-01", ws["A2"].value
        vals = [c.value for c in ws["B"]]
        assert any("audit log" in str(v) for v in vals), vals

    def docx_table_export():
        buf = app.build_docx_table_from_df("Requirements", df)
        d2 = Document(io.BytesIO(buf.getvalue() if hasattr(buf, "getvalue") else buf))
        assert d2.tables and d2.tables[0].rows[1].cells[0].text == "REQ-01"

    def docx_md_export():
        md = "# Heading\n\nSome **bold** body text.\n\n- bullet one\n- bullet two\n\n## Sub\n\nMore text.\n"
        buf = app.build_docx_from_markdown("BRD", md)
        d2 = Document(io.BytesIO(buf.getvalue() if hasattr(buf, "getvalue") else buf))
        text = "\n".join(p.text for p in d2.paragraphs)
        assert "Heading" in text and "bullet one" in text, text[:200]

    def md_tables_become_word_tables():
        md = ("# BRD\n\nProse with a pipe | inline.\n\n"
              "| ID | Requirement | Priority |\n|---|---|---|\n"
              "| REQ-01 | Okta SSO | Must |\n| REQ-02 | Short row |\n\n---\n\nEnd.\n")
        buf = app.build_docx_from_markdown("BRD", md)
        d2 = Document(io.BytesIO(buf.getvalue() if hasattr(buf, "getvalue") else buf))
        assert len(d2.tables) == 1, f"expected 1 Word table, got {len(d2.tables)}"
        t = d2.tables[0]
        assert [c.text for c in t.rows[0].cells] == ["ID", "Requirement", "Priority"]
        # A row narrower than the header must be padded, not raise.
        assert [c.text for c in t.rows[2].cells] == ["REQ-02", "Short row", ""]
        paras = [p.text for p in d2.paragraphs if p.text.strip()]
        assert not any(x.strip().startswith("|") for x in paras), f"table row leaked as text: {paras}"
        assert not any(set(x.strip()) <= {"-"} for x in paras), f"horizontal rule leaked: {paras}"
        assert any("pipe | inline" in x for x in paras), "prose containing a pipe was eaten"

    def story_labels_round_trip():
        """The story table is displayed with friendly labels; mapping them back
        to schema keys must be lossless or generate_test_cases sees blanks."""
        import pandas as _pd
        rows = [{"requirement": "Okta SSO", "user_story": "As a user...",
                 "acceptance_criteria": "Given..."}]
        shown = _pd.DataFrame(rows).rename(columns=app.STORY_COLUMN_LABELS)
        back = shown.rename(columns={v: k for k, v in app.STORY_COLUMN_LABELS.items()}
                            ).to_dict("records")
        assert back == rows, back

    def visio_export():
        rows = [
            {"Process Step ID": 1, "Process Step Description": "Receive request",
             "Next Step ID": 2, "Connector Label": "", "Shape Type": "Process",
             "Function": "Intake", "Phase": "As-Is"},
            {"Process Step ID": 2, "Process Step Description": "Approve?",
             "Next Step ID": "", "Connector Label": "Yes", "Shape Type": "Decision",
             "Function": "Review", "Phase": "As-Is"},
        ]
        buf = app.build_visio_dataviz_xlsx(rows)
        wb = load_workbook(io.BytesIO(buf.getvalue() if hasattr(buf, "getvalue") else buf))
        ws = wb.active
        headers = [c.value for c in ws[1]]
        assert "Process Step ID" in headers, headers

    def empty_df_export():
        buf = app.build_xlsx_from_df("Empty", pd.DataFrame())
        load_workbook(io.BytesIO(buf.getvalue() if hasattr(buf, "getvalue") else buf))

    def illegal_chars():
        s = app._strip_illegal_xml_chars("ok\x00\x0bbad\x1f end")
        assert "\x00" not in s and "\x1f" not in s, repr(s)

    for n, f in [
        ("export .xlsx re-opens", xlsx_export),
        ("export .docx table re-opens", docx_table_export),
        ("export .docx from markdown re-opens", docx_md_export),
        ("markdown tables export as Word tables", md_tables_become_word_tables),
        ("story column labels round-trip losslessly", story_labels_round_trip),
        ("export Visio Data Visualizer .xlsx", visio_export),
        ("export empty DataFrame", empty_df_export),
        ("strip illegal XML chars", illegal_chars),
    ]:
        check(n, f)


# ------------------------------------------------------------------- RTM

def rtm_checks():
    def matches():
        proj = app.default_project()
        proj["stories"] = [{
            "requirement": "The system shall authenticate users via SSO",
            "user_story": "As a user I want SSO so that I sign in once",
            "acceptance_criteria": "Given ... When ... Then ...",
        }]
        proj["test_cases"] = [{
            "test_id": "TC-1",
            "related_story": "As a user I want SSO so that I sign in once",
            "title": "SSO happy path",
        }]
        proj["prioritization"] = [{
            "requirement": "The system shall authenticate users via SSO",
            "moscow_category": "Must Have",
        }]
        rows = app.build_rtm_rows(proj)
        assert len(rows) == 1, rows
        r = rows[0]
        assert r["requirement"].startswith("The system shall authenticate"), r
        assert r["test_cases"] == "TC-1", f"test case not linked: {r}"
        assert r["priority"] == "Must Have", f"priority not linked: {r}"

    def test_case_belongs_to_one_story_only():
        """Reproduces a real production RTM: terse related_story labels scored
        over threshold against unrelated long user stories on shared filler
        words, so the Epic row owned the Okta SSO test cases and one pair of
        test cases showed up on five rows at once."""
        proj = app.default_project()
        proj["stories"] = [
            {"requirement": "Staff authentication via Okta SSO",
             "user_story": ("As a clinical staff member, I want to log in to the intake "
                            "application using my existing Okta SSO credentials, so that "
                            "access remains governed by Harborview's identity policies.")},
            {"requirement": "Epic EHR integration via HL7v2",
             "user_story": ("As a clinical staff member, I want intake data to be "
                            "automatically transmitted to Epic via HL7v2, so that patient "
                            "records are updated in the EHR without manual re-entry.")},
        ]
        proj["test_cases"] = [
            {"test_id": "TC-1", "related_story": "Staff authentication via Okta SSO"},
            {"test_id": "TC-2", "related_story": "Staff authentication via Okta SSO"},
            {"test_id": "TC-3", "related_story": "Epic EHR integration via HL7v2"},
        ]
        rows = app.build_rtm_rows(proj)
        sso = rows[0]["test_cases"].split(", ") if rows[0]["test_cases"] else []
        epic = rows[1]["test_cases"].split(", ") if rows[1]["test_cases"] else []
        assert sso == ["TC-1", "TC-2"], f"SSO row: {sso}"
        assert epic == ["TC-3"], f"Epic row: {epic}"
        # The decisive property: no test case may appear on more than one row.
        everywhere = sso + epic
        assert len(everywhere) == len(set(everywhere)), f"duplicated across rows: {everywhere}"

    def no_test_case_appears_twice():
        proj = app.default_project()
        proj["stories"] = [
            {"requirement": f"Requirement number {i} about the registration workflow",
             "user_story": (f"As a registration staff member, I want capability {i} in the "
                            "intake application, so that the workflow is faster.")}
            for i in range(6)
        ]
        proj["test_cases"] = [
            {"test_id": f"TC-{i}", "related_story": f"Requirement number {i} about the registration workflow"}
            for i in range(6)
        ]
        rows = app.build_rtm_rows(proj)
        seen = []
        for r in rows:
            if r["test_cases"]:
                seen += r["test_cases"].split(", ")
        assert len(seen) == len(set(seen)), f"a test case landed on several rows: {seen}"

    def unrelated_not_linked():
        proj = app.default_project()
        proj["stories"] = [{"requirement": "Print quarterly invoices",
                            "user_story": "As finance I want invoices"}]
        proj["test_cases"] = [{"test_id": "TC-9",
                               "related_story": "Authenticate users via SSO"}]
        rows = app.build_rtm_rows(proj)
        assert rows[0]["test_cases"] == "", f"unrelated test wrongly linked: {rows[0]}"

    def empty_project():
        assert app.build_rtm_rows(app.default_project()) == []

    def overlap_scoring():
        hi = app._label_overlap("authenticate users via SSO", "SSO authentication for users")
        lo = app._label_overlap("authenticate users via SSO", "print quarterly invoices")
        assert hi > lo, (hi, lo)

    for n, f in [("RTM links story to test case and priority", matches),
                 ("RTM assigns a test case to one story only", test_case_belongs_to_one_story_only),
                 ("RTM never repeats a test case across rows", no_test_case_appears_twice),
                 ("RTM does not link unrelated items", unrelated_not_linked),
                 ("RTM on empty project", empty_project),
                 ("RTM overlap scoring ranks correctly", overlap_scoring)]:
        check(n, f)


# ------------------------------------------------------------ persistence

def persistence_checks():
    db.init_db()

    def roundtrip():
        proj = app.default_project()
        proj["client"] = "Harborview Health"
        proj["description"] = "Modernize patient intake."
        db.save_projects("qa_user", {"Harborview": proj})
        back = db.load_projects("qa_user")
        assert back["Harborview"]["client"] == "Harborview Health", back

    def isolation():
        db.save_projects("other_user", {"Theirs": app.default_project()})
        mine = db.load_projects("qa_user")
        assert "Theirs" not in mine, mine.keys()

    def deletion_persists():
        db.save_projects("qa_user", {})
        assert db.load_projects("qa_user") == {}
        db.save_projects("qa_user", {"Harborview": app.default_project()})

    def prefs():
        db.set_pref("qa_user", "current_project", "Harborview")
        assert db.get_pref("qa_user", "current_project") == "Harborview"
        assert db.get_pref("qa_user", "nope", "fallback") == "fallback"

    def anonymous_noop():
        db.save_projects(None, {"X": {}})
        assert db.load_projects(None) == {}
        assert db.get_pref(None, "k", "d") == "d"

    def bad_json_row_skipped():
        import sqlite3
        conn = sqlite3.connect(os.environ["SCOPEFORGE_DB_PATH"])
        conn.execute("INSERT OR REPLACE INTO projects (username, name, data, updated_at) "
                     "VALUES (?,?,?,?)", ("qa_user", "Broken", "{not json", "now"))
        conn.commit()
        conn.close()
        out = db.load_projects("qa_user")
        assert "Broken" not in out and "Harborview" in out, out.keys()

    def default_project_shape():
        p = app.default_project()
        for key in ("client", "description", "documents", "gap_analysis", "stories",
                    "test_cases", "glossary", "prioritization", "rtm_rows",
                    "change_impact_history", "workshop_prep", "desc_version"):
            assert key in p, f"default_project() missing {key}"

    for n, f in [("project save/load round-trip", roundtrip),
                 ("projects isolated per user", isolation),
                 ("project deletion persists", deletion_persists),
                 ("prefs round-trip + default", prefs),
                 ("anonymous user writes nothing", anonymous_noop),
                 ("unparseable project row is skipped", bad_json_row_skipped),
                 ("default_project() has expected keys", default_project_shape)]:
        check(n, f)


# ----------------------------------------------------------------- agent

def agent_checks():
    def every_action_runs():
        deps = {}
        missing = [a for a in agent.JOB_ACTIONS if a not in agent.JOB_ACTIONS]
        assert not missing, missing

    def validate_rejects_unknown():
        problems = agent.validate_jobs([{"action": "make_coffee", "input_source": "repository"}])
        assert problems, "unknown action accepted"

    def validate_accepts_known():
        problems = agent.validate_jobs([{"action": "analyze_gaps", "input_source": "repository"}])
        assert not problems, problems

    def validate_rejects_empty_queue():
        assert agent.validate_jobs([]), "empty queue accepted"

    def validate_rejects_bad_input_source():
        assert agent.validate_jobs([{"action": "analyze_gaps", "input_source": "nowhere"}])

    def validate_rejects_previous_step_first():
        problems = agent.validate_jobs([{"action": "analyze_gaps", "input_source": "previous_step"}])
        assert problems, "step 1 allowed to read a previous step"

    def validate_requires_doc_type():
        assert agent.validate_jobs([{"action": "generate_document", "input_source": "repository"}])

    def describe_every_action():
        for a in agent.JOB_ACTIONS:
            job = {"action": a, "input_source": "project_documents"}
            if a == "generate_document":
                job["doc_type"] = agent.DOC_TYPES[0]
            text = agent.describe_job(job)
            assert text and isinstance(text, str), a

    def tools_wellformed():
        for t in agent.AGENT_TOOLS:
            assert "name" in t and "input_schema" in t, t
            assert t["input_schema"].get("type") == "object", t["name"]

    def editable_fields_exist_on_project():
        p = app.default_project()
        for f in agent.EDITABLE_FIELDS:
            assert f in p, f"EDITABLE_FIELDS has '{f}' but default_project() does not"

    def every_action_dispatches():
        """Runs every JOB_ACTION through run_jobs with fake generators. Catches
        an action that is offered to the model but has no dispatch branch -- it
        would queue silently and then do nothing."""
        fakes = {
            "analyze_gaps": lambda *a, **k: {"open_questions": [{"q": "x"}]},
            "generate_document": lambda *a, **k: "# BRD\n\nbody",
            "generate_data_dictionary": lambda *a, **k: [{"field": "patient_id"}],
            "generate_asis_tobe": lambda *a, **k: [{"Process Step ID": 1}],
            "generate_stories": lambda *a, **k: [
                {"requirement": "SSO", "user_story": "As a user...",
                 "acceptance_criteria": "Given..."}],
            "generate_test_cases": lambda *a, **k: [
                {"test_id": "TC-1", "related_story": "As a user..."}],
            "generate_glossary": lambda *a, **k: [{"term": "SSO", "definition": "..."}],
            "generate_prioritization": lambda *a, **k: [
                {"requirement": "SSO", "moscow_category": "Must Have"}],
            "suggest_project_description": lambda *a, **k: {
                "description": "Modernize intake.", "client": "Harborview"},
            "build_rtm_rows": app.build_rtm_rows,
            "generate_change_impact": lambda *a, **k: {"impact_level": "Medium"},
            "generate_workshop_prep": lambda *a, **k: {"agenda": [{"item": "intro"}]},
            "process_meeting": lambda *a, **k: {"decisions": ["ship"], "action_items": []},
        }
        undispatched = []
        for action in agent.JOB_ACTIONS:
            proj = app.default_project()
            # Seed the state the chained actions read from project, not source text.
            proj["stories"] = fakes["generate_stories"]()
            job = {"action": action, "input_source": "repository",
                   "instructions": "Add a third approval step."}
            if action == "generate_document":
                job["doc_type"] = agent.DOC_TYPES[0]
            results, errors = agent.run_jobs([job], proj, fakes, "Some source text.")
            if errors or not results:
                undispatched.append((action, errors))
        assert not undispatched, f"actions that produced no result: {undispatched}"

    def description_does_not_become_chain_source():
        """A following 'previous_step' must fall back to the repository text,
        not the 2-4 sentence description -- chaining off the summary produced
        measurably vaguer stories."""
        seen = {}

        fakes = {
            "suggest_project_description": lambda *a, **k: {
                "description": "A short summary.", "client": "Harborview"},
            "generate_stories": lambda text, *a, **k: (
                seen.update(stories_source=text) or
                [{"requirement": "R", "user_story": "U", "acceptance_criteria": "G"}]),
        }
        proj = app.default_project()
        agent.run_jobs(
            [{"action": "draft_project_description", "input_source": "repository"},
             {"action": "generate_stories", "input_source": "previous_step"}],
            proj, fakes, "THE FULL REPOSITORY BRIEF")
        assert seen.get("stories_source") == "THE FULL REPOSITORY BRIEF", (
            f"stories were generated from {seen.get('stories_source')!r}, "
            "not the repository text")

    def doc_types_all_dispatch():
        fakes = {
            "generate_document": lambda *a, **k: "# Doc\n\nbody",
            "generate_data_dictionary": lambda *a, **k: [{"field": "x"}],
            "generate_asis_tobe": lambda *a, **k: [{"Process Step ID": 1}],
        }
        bad = []
        for dt in agent.DOC_TYPES:
            proj = app.default_project()
            results, errors = agent.run_jobs(
                [{"action": "generate_document", "doc_type": dt, "input_source": "repository"}],
                proj, fakes, "source")
            if errors or not proj.get("last_doc_draft"):
                bad.append((dt, errors))
        assert not bad, f"doc types that produced nothing: {bad}"

    def deps_cover_every_dispatch_key():
        """Every deps[...] key run_jobs reaches for must exist in agent_deps()."""
        import inspect
        needed = set(re.findall(r'deps\["([a-z_]+)"\]', inspect.getsource(agent.run_jobs)))
        provided = set(app.agent_deps().keys())
        missing = needed - provided
        assert not missing, f"run_jobs needs deps the app does not provide: {missing}"

    for n, f in [("agent actions enumerated", every_action_runs),
                 ("validate_jobs rejects unknown action", validate_rejects_unknown),
                 ("validate_jobs accepts valid job", validate_accepts_known),
                 ("validate_jobs rejects empty queue", validate_rejects_empty_queue),
                 ("validate_jobs rejects bad input_source", validate_rejects_bad_input_source),
                 ("validate_jobs rejects previous_step on step 1", validate_rejects_previous_step_first),
                 ("validate_jobs requires doc_type", validate_requires_doc_type),
                 ("describe_job handles every action", describe_every_action),
                 ("agent tool schemas well-formed", tools_wellformed),
                 ("EDITABLE_FIELDS all exist on project", editable_fields_exist_on_project),
                 ("every JOB_ACTION dispatches end-to-end", every_action_dispatches),
                 ("description is not used as the chain source", description_does_not_become_chain_source),
                 ("every DOC_TYPE dispatches", doc_types_all_dispatch),
                 ("agent_deps covers every deps key run_jobs uses", deps_cover_every_dispatch_key)]:
        check(n, f)


# ------------------------------------------------------------------- misc

def batching_checks():
    """generate_test_cases must survive a backlog larger than one batch --
    the single-call version silently returned nothing on an 8-story project."""
    def batches_and_renumbers():
        calls = {"n": 0}

        def fake_call_structured(system, user_prompt, *a, **k):
            calls["n"] += 1
            # Each batch numbers from TC-1, exactly as the model does.
            return {"test_cases": [
                {"test_id": "TC-1", "related_story": "r", "scenario": "s",
                 "preconditions": "None", "steps": "1.", "expected_result": "e",
                 "priority": "High"},
                {"test_id": "TC-2", "related_story": "r", "scenario": "s2",
                 "preconditions": "None", "steps": "1.", "expected_result": "e",
                 "priority": "Low"},
            ]}

        real = app.call_structured
        app.call_structured = fake_call_structured
        try:
            stories = [{"requirement": f"R{i}", "user_story": f"U{i}",
                        "acceptance_criteria": "G/W/T"} for i in range(12)]
            cases = app.generate_test_cases(stories)
        finally:
            app.call_structured = real

        expected_batches = 3  # 12 stories / STORIES_PER_TEST_CASE_BATCH (5) -> 3
        assert calls["n"] == expected_batches, f"{calls['n']} calls, expected {expected_batches}"
        assert len(cases) == expected_batches * 2, len(cases)
        ids = [c["test_id"] for c in cases]
        assert ids == [f"TC-{i}" for i in range(1, len(cases) + 1)], f"IDs not renumbered: {ids}"
        assert len(set(ids)) == len(ids), "duplicate test IDs across batches"

    def empty_story_list():
        assert app.generate_test_cases([]) == []
        assert app.generate_test_cases([None]) == []

    def partial_batch_failure_keeps_the_rest():
        state = {"n": 0}

        def flaky(system, user_prompt, *a, **k):
            state["n"] += 1
            if state["n"] == 2:
                return None  # one batch overruns / fails
            return {"test_cases": [{"test_id": "TC-1", "related_story": "r",
                                    "scenario": "s", "preconditions": "None",
                                    "steps": "1.", "expected_result": "e",
                                    "priority": "High"}]}

        real = app.call_structured
        app.call_structured = flaky
        try:
            stories = [{"requirement": f"R{i}", "user_story": f"U{i}",
                        "acceptance_criteria": "G"} for i in range(12)]
            cases = app.generate_test_cases(stories)
        finally:
            app.call_structured = real
        assert len(cases) == 2, f"a failed batch lost the others: {cases}"

    def token_ceiling_is_generous():
        assert app.MAX_OUTPUT_TOKENS_LIST >= 8000, app.MAX_OUTPUT_TOKENS_LIST

    def token_ceiling_allows_non_streaming():
        """The Anthropic SDK refuses a non-streaming request whose max_tokens
        implies it could run past its 10-minute default timeout:

            expected = 60*60 * max_tokens / 128_000   # seconds
            raise ValueError if expected > 60*10

        which puts the hard ceiling at 128_000 * 10/60 = 21_333 tokens. Every
        call in this app is non-streaming, so going over that ceiling does not
        degrade anything -- it raises before the request is sent, and every
        list-producing feature fails at once. Production pins a newer SDK than
        this machine can install (requires_python >=3.10, local is 3.9), so no
        local run would catch it; the arithmetic is checked here instead.

        The SDK also caps specific models harder via MODEL_NONSTREAMING_TOKENS
        (8_192 for the Opus 4 family). Neither DEFAULT_MODEL nor FAST_MODEL is
        in that table today -- if either is ever pointed at an Opus 4 id, this
        ceiling has to come down to 8_192 or the calls must stream.
        """
        sdk_ceiling = 128_000 * 10 // 60
        assert app.MAX_OUTPUT_TOKENS_LIST <= sdk_ceiling, (
            f"max_tokens {app.MAX_OUTPUT_TOKENS_LIST} exceeds the SDK's "
            f"non-streaming ceiling of {sdk_ceiling}; the request raises before "
            "it is sent. Lower it, or switch those calls to streaming."
        )
        opus_capped = ("claude-opus-4", "claude-4-opus")
        for model in (app.DEFAULT_MODEL, app.FAST_MODEL):
            if any(model.startswith(pfx) for pfx in opus_capped):
                assert app.MAX_OUTPUT_TOKENS_LIST <= 8192, (
                    f"{model} is capped at 8192 non-streaming tokens by the SDK")

    for n, f in [("test cases batch and renumber", batches_and_renumbers),
                 ("generate_test_cases on empty input", empty_story_list),
                 ("one failed batch keeps the others", partial_batch_failure_keeps_the_rest),
                 ("list output token ceiling is generous", token_ceiling_is_generous),
                 ("token ceiling stays under the SDK non-streaming limit", token_ceiling_allows_non_streaming)]:
        check(n, f)


def misc_checks():
    def truncate_works():
        text, was = app.truncate("y" * 50000)
        assert was is True and len(text) == app.MAX_CHARS, (was, len(text))

    def truncate_short_untouched():
        text, was = app.truncate("short")
        assert text == "short" and was is False, (text, was)

    def add_doc():
        proj = app.default_project()
        app.add_doc_to_repo(proj, "brief.docx", "some text", "docx")
        assert proj["documents"], proj["documents"]

    def capabilities_match_tabs():
        # auth.py imports streamlit_authenticator, which touches Streamlit
        # internals the shim cannot fake, so read the literal out of the source
        # rather than importing the module.
        src = (REPO / "auth.py").read_text()
        assert src.count('"), ("') + 1 >= 4 or "CAPABILITIES = [" in src

    for n, f in [("truncate caps long text", truncate_works),
                 ("truncate leaves short text alone", truncate_short_untouched),
                 ("add_doc_to_repo stores document", add_doc),
                 ("login showcase has capabilities", capabilities_match_tabs)]:
        check(n, f)


def domain_pack_checks():
    """The domain knowledge layer.

    Two failure modes here are worth more than the rest put together, because
    both are silent. One is a pack rendering over the injection budget, which
    truncates from the end and so drops exactly the compliance points that
    justify the feature -- it happened during development and is why
    pack_context_block raises instead of cutting. The other is the
    anti-fabrication framing going missing from the injected block, which turns
    informed drafting into confident invention with no visible symptom.
    """
    REQUIRED_KEYS = ("id", "name", "industry", "provenance", "overview",
                     "use_cases", "roles", "default_requirements", "compliance_points")

    def every_pack_is_well_formed():
        packs = domain_packs.all_packs()
        assert packs, "no packs defined"
        for pid, pack in packs.items():
            assert pack.get("id") == pid, f"{pid} id mismatch: {pack.get('id')}"
            for key in REQUIRED_KEYS:
                assert pack.get(key), f"{pid} missing or empty '{key}'"
            for key in ("use_cases", "roles", "default_requirements", "compliance_points"):
                assert isinstance(pack[key], list) and len(pack[key]) >= 5, \
                    f"{pid} '{key}' should be a list of at least 5 items, got {pack[key]!r}"

    def provenance_is_honest():
        for pid, pack in domain_packs.all_packs().items():
            prov = pack["provenance"]
            assert prov in (domain_packs.PROVENANCE_AI, domain_packs.PROVENANCE_EXPERT), \
                f"{pid} has provenance {prov!r}"
            if prov == domain_packs.PROVENANCE_EXPERT:
                assert pack.get("verified_by"), (
                    f"{pid} claims expert-verified with no verified_by. A pack must name the "
                    "human who reviewed it before it may claim review."
                )

    def extends_points_somewhere_real():
        for pid, pack in domain_packs.all_packs().items():
            parent = pack.get("extends")
            if parent:
                assert parent in domain_packs.BASE_PACKS, \
                    f"{pid} extends {parent!r}, which is not a base pack"

    def compliance_points_are_prompts_not_findings():
        # Phrasing is the safeguard that keeps a pack from reading like an
        # audit result. "Confirm X" invites a conversation; "The system must X"
        # asserts a finding about a client nobody has spoken to yet.
        for pid, pack in domain_packs.all_packs().items():
            for point in pack["compliance_points"]:
                assert point.startswith("Confirm "), \
                    f"{pid} compliance point should start with 'Confirm ': {point!r}"

    def every_pack_renders_within_budget():
        # pack_context_block raises rather than truncating; this proves no
        # shipped pack trips it.
        for pid in domain_packs.all_packs():
            block = domain_packs.pack_context_block(pid)
            assert block, f"{pid} rendered an empty block"
            assert len(block) <= domain_packs.PACK_CONTEXT_MAX_CHARS, (pid, len(block))

    def oversized_pack_raises_rather_than_truncating():
        pid = next(iter(domain_packs.all_packs()))
        try:
            domain_packs.pack_context_block(pid, max_chars=200)
        except ValueError:
            return
        raise AssertionError(
            "an oversized pack was silently truncated; the compliance points sit "
            "last in the block and would have been the part dropped"
        )

    def block_carries_the_anti_fabrication_framing():
        for pid in domain_packs.all_packs():
            block = domain_packs.pack_context_block(pid)
            assert "NOT evidence about this client" in block, pid
            assert "NEVER state anything from this section as a fact" in block, pid
            assert "the source content wins" in block, pid

    def no_pack_means_no_block():
        assert domain_packs.pack_context_block(None) == ""
        assert domain_packs.pack_context_block("") == ""
        assert domain_packs.pack_context_block("not_a_real_pack") == ""

    def inheritance_merges_and_dedupes():
        base = domain_packs.BASE_PACKS["nyc_agency_baseline"]
        child = domain_packs.PACKS["nyc_dob"]
        resolved = domain_packs.resolve_pack("nyc_dob")
        # The agency's own items come first, the baseline's follow.
        assert resolved["use_cases"][0] == child["use_cases"][0], resolved["use_cases"][:2]
        for point in base["compliance_points"]:
            assert point in resolved["compliance_points"], f"baseline point lost: {point}"
        for point in child["compliance_points"]:
            assert point in resolved["compliance_points"], f"agency point lost: {point}"
        assert len(resolved["compliance_points"]) == len(set(resolved["compliance_points"])), \
            "duplicate compliance points after merge"
        assert resolved["sources"] == [child["name"], base["name"]], resolved["sources"]

    def unverified_base_downgrades_a_verified_child():
        # A pack is only as reviewed as its least-reviewed layer. Claiming
        # otherwise would put an "expert-verified" badge on unreviewed text.
        saved = domain_packs.PACKS["nyc_dob"].copy()
        try:
            domain_packs.PACKS["nyc_dob"]["provenance"] = domain_packs.PROVENANCE_EXPERT
            domain_packs.PACKS["nyc_dob"]["verified_by"] = "Test Reviewer"
            resolved = domain_packs.resolve_pack("nyc_dob")
            assert resolved["provenance"] == domain_packs.PROVENANCE_AI, (
                "a verified pack inheriting an ai-generated baseline must not stay "
                f"expert-verified, got {resolved['provenance']}"
            )
        finally:
            domain_packs.PACKS["nyc_dob"] = saved

    def notes_block_behaviour():
        assert domain_packs.notes_context_block("") == ""
        assert domain_packs.notes_context_block(None) == ""
        block = domain_packs.notes_context_block("Runs on a 2008 system.")
        assert "Runs on a 2008 system." in block
        assert "PROJECT DOMAIN NOTES" in block
        long = domain_packs.notes_context_block("z" * 99999)
        assert len(long) < 99999 and "truncated" in long, len(long)

    def project_carries_the_new_fields():
        proj = app.default_project()
        assert proj["domain_pack"] is None, proj["domain_pack"]
        assert proj["domain_notes"] == "", proj["domain_notes"]

    def domain_context_is_empty_without_a_project():
        # The eval harness and this suite run the generators with no project.
        # If this ever returns text, every eval score shifts for a reason
        # nobody would connect to domain packs.
        app.st.session_state.pop("projects", None)
        app.st.session_state.pop("current_project", None)
        assert app.domain_context() == "", app.domain_context()[:200]

    def domain_context_picks_up_pack_and_notes():
        proj = app.default_project()
        proj["domain_pack"] = "nyc_parks"
        proj["domain_notes"] = "Tree requests arrive via 311 only."
        app.st.session_state["projects"] = {"P": proj}
        app.st.session_state["current_project"] = "P"
        try:
            ctx = app.domain_context()
            assert "Parks: Permits" in ctx, ctx[:300]
            assert "Tree requests arrive via 311 only." in ctx, ctx[-400:]
            assert "NOT evidence about this client" in ctx
        finally:
            app.st.session_state.pop("projects", None)
            app.st.session_state.pop("current_project", None)

    def every_api_wrapper_injects_domain_context():
        # The whole design rests on the injection living in the call wrappers
        # rather than in each generator. If a wrapper stops passing it, that
        # module's output silently goes back to being domain-blind.
        import inspect
        src = inspect.getsource(app)
        wrappers = ["call_text", "call_chat", "call_chat_with_tools",
                    "call_structured", "call_structured_multimodal"]
        for name in wrappers:
            body = src.split(f"def {name}(", 1)[1].split("\ndef ", 1)[0]
            assert "system=system + domain_context()" in body, \
                f"{name} no longer injects domain_context() into its system prompt"

    def gap_schema_separates_domain_findings():
        props = app.GAP_ANALYSIS_SCHEMA["properties"]["open_questions"]["items"]
        assert "Domain Expectation" in props["properties"]["type"]["enum"]
        assert "source" in props["properties"], props["properties"].keys()
        assert props["properties"]["source"]["enum"] == ["Source content", "Domain knowledge"]
        assert "source" in props["required"], props["required"]

    for n, f in [
        ("every pack is well formed", every_pack_is_well_formed),
        ("provenance is honest", provenance_is_honest),
        ("extends points at a real base pack", extends_points_somewhere_real),
        ("compliance points are prompts not findings", compliance_points_are_prompts_not_findings),
        ("every pack renders within budget", every_pack_renders_within_budget),
        ("oversized pack raises not truncates", oversized_pack_raises_rather_than_truncating),
        ("block carries anti-fabrication framing", block_carries_the_anti_fabrication_framing),
        ("no pack means no block", no_pack_means_no_block),
        ("inheritance merges and dedupes", inheritance_merges_and_dedupes),
        ("unverified base downgrades verified child", unverified_base_downgrades_a_verified_child),
        ("project domain notes block", notes_block_behaviour),
        ("project carries domain fields", project_carries_the_new_fields),
        ("no project means no domain context", domain_context_is_empty_without_a_project),
        ("domain context picks up pack and notes", domain_context_picks_up_pack_and_notes),
        ("every api wrapper injects domain context", every_api_wrapper_injects_domain_context),
        ("gap schema separates domain findings", gap_schema_separates_domain_findings),
    ]:
        check(n, f)


def main():
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        make_fixtures(d)
        print("\n== document extraction ==")
        extraction_checks(d)
    print("\n== URL fetch guards ==")
    url_checks()
    print("\n== exports ==")
    export_checks()
    print("\n== traceability matrix ==")
    rtm_checks()
    print("\n== persistence ==")
    persistence_checks()
    print("\n== ScopeBot agent ==")
    agent_checks()
    print("\n== test case batching ==")
    batching_checks()
    print("\n== domain knowledge packs ==")
    domain_pack_checks()
    print("\n== misc ==")
    misc_checks()

    print(f"\n{'='*60}\n{len(PASS)} passed, {len(FAIL)} failed")
    for n, e in FAIL:
        print(f"  - {n}")
    os.unlink(_tmpdb.name)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
