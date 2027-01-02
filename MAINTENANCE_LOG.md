# Nightly Maintenance Log

A durable record of what the "SynergyAI Nightly Maintenance" routine does each
night. It runs at 08:00 UTC against `main` — see the prompt in its
[routine settings](https://claude.ai/code/routines/trig_01H2YoqPK99K3Sic5ejeqDQk).

**Why this file exists.** Commits already record what changed. What they do not
record is what the routine *considered and deliberately did not do* — the
"Suggestions — needs approval" items it raises each night. Those lived only in
claude.ai session transcripts, which are hard to search, easy to lose track of,
and were being lost entirely on nights when the routine could not push. This
file keeps that half of the record in the repo alongside the code.

**How it is maintained.** The routine appends a dated section at the end of each
run, before finishing. Entries are append-only: correct a wrong entry by adding
a follow-up note under a later date rather than rewriting history, so the
reasoning trail stays intact.

---

## Open items awaiting a decision

Carried forward until resolved. The routine adds to this list; remove an item
only once it is actually decided.

- **Pillow and pypdf — both used to parse untrusted user-uploaded files —
  are pinned to versions with a combined 70 known CVEs fixed upstream**
  (raised 2026-12-31). Ran `pip-audit` against `requirements.txt` for the
  first time (no prior night had checked pinned versions against a CVE
  database, only import-vs-pin drift). Result: `Pillow==12.3.0` (fix:
  `13.0.0`) and `pypdf==6.16.2` (fix: `7.2.0`) account for all 70 findings;
  every other pinned package (`streamlit`, `pandas`, `anthropic`,
  `python-docx`, `python-pptx`, `openpyxl`, `requests`, `beautifulsoup4`,
  `streamlit-authenticator`) came back clean. Worth flagging with above-
  normal priority: both libraries sit directly on the untrusted-input path
  (`Pillow` decodes every image extracted from an uploaded docx/pptx/pdf
  before it reaches Claude's vision API; `pypdf` parses the raw bytes of
  every uploaded PDF, including the embedded-image decompression path
  already tracked as a separate open item above) — this is exactly the
  attack surface a government/finance/healthcare-adjacent app should keep
  current. Deliberately not bumped tonight: both are *major* version jumps
  (12→13, 6→7), the `requirements.txt` header itself says to "bump them
  deliberately, and re-run... the document parsing/export paths" check,
  and this routine has no real sample documents or an API key to verify
  image/PDF extraction still behaves correctly after a major bump — a
  blind major-version upgrade of a core parsing dependency is outside what
  a nightly routine should do unsupervised, even though the upgrade
  command itself is one line per package. Needs Devarsh (or a session with
  real test documents) to bump both and re-run the full parsing/export
  path by hand before merging.

- **ScopeBot's tool-calling is not yet verified against the live API** (raised
  2026-11-18, replacing the closed "ScopeBot cannot act on requests" item).
  The planner, queue executor, chaining, validation and failure handling are
  unit-tested with injected fakes (15 cases) and the app/agent contract is
  tested (9 cases), but no round trip through the real model has been run:
  there is no `ANTHROPIC_API_KEY` on the development machine, and the
  production key could not be exercised without logging in to the deployed
  app. So what the model actually *plans* for a given phrasing — whether it
  queues two chained jobs for "update the BRD and write stories for it",
  whether it asks rather than guesses on a vague request — is unproven.
  Needs one session against a real key to confirm, and the planner prompt in
  `agent.py` likely needs tuning once its real behaviour is observable.

- **`call_structured_multimodal` (image descriptions) doesn't warn on a
  truncated response** (raised 2026-08-28). `call_text` and `call_chat` were
  brought in line with `call_structured`'s truncation check tonight; this
  third call site still has none. Left alone deliberately: its docstring
  frames image description as a "bonus signal" that already silently returns
  `[]` on failure, so it's a real open question whether a truncation warning
  fits that intentional silent-degrade design or is just noise — needs a call
  on whether to align it with the other two.

- **Explore a standalone, sellable AI test-matrix product** (raised
  2026-08-28, interactive planning session, not the nightly routine;
  corrected same day — first logged this as "build an in-app QA module for
  ScopeForge," which was a misread of what was actually said). While kicking
  off a one-week manual QA pass, a one-off "ScopeForge Test Matrix" artifact
  was generated as internal tooling: reading the actual app code (not specs)
  to produce use cases, detailed test cases, and a trackable pass/fail
  matrix. Devarsh's actual idea is that *the tool that generates artifacts
  like this* — pointed at a client's codebase — might be sellable on its
  own, as a separate product/offering, independent of ScopeForge's BA
  niche. Very early conversation, no direction chosen (feature vs. spinoff
  vs. consulting-accelerator angle all still open, see the same day's
  session for the first pass at this). Revisit after the freeze.

- **Nightly Evals GitHub Action has been failing every single night since
  2026-08-19, and still is** (raised 2026-08-29). Every scheduled run from
  #2 (2026-08-19) through last night's #27 (2026-08-28) shows
  `conclusion: failure`, including two nights *after* the 2026-08-26 commit
  (`7eefbd0`, "Revert the custom http_client — it broke production on newer
  SDKs") that was believed to have closed this out. Last night's actual
  job log: every one of the 7 fixtures failed with
  `[st.error] AI request failed: Connection error.` — the exact same
  symptom chased on 2026-08-18 through three different diagnoses (IPv6
  routing, a malformed secret value, an httpx/httpx2 SDK mismatch). The
  `ANTHROPIC_API_KEY` secret is confirmed present (masked but non-empty in
  the job env), so either the "malformed secret" fix didn't fully take, or
  the connection failure has a different/additional cause specific to the
  GitHub Actions network path that hasn't been isolated yet. Net effect:
  **no eval run has actually scored a fixture since 2026-08-18**, and
  `evals/latest_report.md` / `LEARNED.md` are silently stale (the
  "Commit results" step is skipped whenever the harness step fails, so
  nothing ever overwrites the old, artificially-clean report from before
  the harness's own error-surfacing bug was fixed — see run #10's commit
  message). This routine reads those files every night to decide what
  counts as a confirmed AI-output regression; that signal has effectively
  been dark for 11 nights. Needs Devarsh to check the actual secret value
  and/or investigate connectivity from a GitHub Actions runner to
  api.anthropic.com directly — not a nightly-routine fix, and given two
  earlier "fixes" for this exact symptom already turned out wrong (one of
  them broke production), a third guess isn't warranted without new
  evidence.

- **Raw exception text is shown directly to end users in several
  `st.error`/`st.warning` calls** (raised 2026-08-29). E.g. `f"AI request
  failed: {e}"` (four call sites: `call_text`, `call_chat`,
  `call_structured`, `call_structured_multimodal`) and `f"Couldn't read
  this file: {e}"` / `f"Couldn't reach this URL: {e}"`. For a tool heading
  toward SOC2-relevant use, surfacing raw library/exception internals to
  end users is worth a deliberate decision — there's a real tradeoff
  (sanitizing also removes legitimate troubleshooting detail for the BA
  using the tool), and it's six-plus call sites, not one narrow fix, so
  left for Devarsh's judgment rather than an automated change.

- **Edits made in the Story / Test Case `st.data_editor` tables are never
  written back to project state, so the RTM and Change Impact Analyzer
  silently use the stale, pre-edit AI output** (raised 2026-08-30).
  `proj["stories"]` is set once, at generation time (`synergyai_app.py`
  around line 2291); the `story_editor`'s edited frame (`edited_df`,
  ~line 2298) is used locally for exports and to build test cases but
  never written back. `proj["test_cases"]` (~line 2319) has the same gap:
  the `tc_editor`'s edited frame (`edited_tc_df`, ~line 2332) is likewise
  never saved. `build_rtm_rows()` (~line 1521) and the Change Impact
  Analyzer's context builder both read `proj["stories"]`/
  `proj["test_cases"]` directly, so a BA who corrects a bad story or
  deletes a wrong test case in the table, then builds the RTM or runs a
  change-impact check, gets results based on the discarded version with
  no indication anything was dropped. Not a one-line fix: the story table's
  display/storage split was done tonight (2026-12-03 note below) for a
  different reason (Title Case headers), so the story half of a write-back
  fix could reuse that shape directly, but the test-case table is still
  rendered with raw schema keys with no such split yet, so writing
  `edited_tc_df` back needs that same groundwork first — not a trivial
  patch either way.

- **Six `generate_*` functions give no UI feedback when the AI validly
  returns an empty list** (raised 2026-08-30). Data Dictionary
  (`generate_data_dictionary`, line 1352, called ~2150), As-Is/To-Be
  (~2157), Stories (`generate_stories`, line 1399, called ~2280), Test
  Cases (`generate_test_cases`, line 1418, called ~2317), Glossary
  (`generate_glossary`, line 1445, called ~1846), and Prioritization
  (`generate_prioritization`, line 1463, called ~2079) all follow the
  pattern `if <rows>: <save + counters>` with no `else` — a real API
  failure and a legitimate "the AI found nothing here" response look
  identical to the end user (screen unchanged, no message). `analyze_gaps`
  already handles this correctly, showing `st.info("No significant gaps
  detected...")` even for zero results. Fixing this cleanly touches 6
  call sites and needs a wording/UX call (what should each of the six
  empty-state messages say), so left for a decision rather than an
  automated guess.

- **Generated download filenames never include the project name**
  (raised 2026-09-05). All `st.download_button(..., file_name=...)` call
  sites use fixed generic names (`test_cases.xlsx`,
  `business_glossary.xlsx`, `requirements_traceability_matrix.xlsx`,
  etc. — roughly 10 call sites across the file). A BA working several
  client projects in the same session gets identically-named files
  across projects, risking an accidental overwrite or mix-up once saved
  locally. The individual change (prefix each with a sanitized project
  name) is mechanically simple and needs no UX wording judgment, but it
  touches enough call sites, and enough already-downloaded-file naming
  conventions in the wild, that it's left for a decision rather than an
  automated sweep across all of them in one night.

- **Dashboard "drafted"/"found" counters mix additive and replace
  semantics** (raised 2026-09-06). `documents_drafted` (~line 2216,
  2223, 2230), `stories_drafted` (~2346), and `test_cases_drafted`
  (~2374) all increment (`+= len(...)`) every time the user
  regenerates, even though the underlying data (`proj["stories"]`,
  `proj["test_cases"]`, `proj["last_doc_draft"]`) is replaced, not
  appended to, on each regeneration. `glossary_terms_found` (~1919-1920),
  by contrast, is reassigned (`= len(terms)`) on every regeneration. A
  BA who regenerates User Stories three times (5 stories each time)
  sees "User Stories Drafted: 15" on the dashboard while the actual
  Story table has 5 rows; regenerating the glossary three times (10
  terms each time) shows "Glossary Terms: 10", not 30. The dashboard's
  own caption calls these "activity" metrics, so it's a real judgment
  call whether all four should read as cumulative activity or as a
  current count — not a one-line fix, needs a decision on intended
  semantics (and possibly a wording change either way).

- **Two tabs silently truncate carried-over context to 2,000
  characters, with no notice, unlike every other truncation point in
  the file** (raised 2026-09-06). Documentation Generator (~line
  2198-2202) and Story Creator (~line 2331-2335) both pre-fill their
  notes text area with `proj.get("extracted_text", "")[:2000]` when a
  project has no repository documents selected. Every other place the
  file truncates AI-bound text (the shared `truncate()`/`MAX_CHARS`
  15,000-char path) shows a `st.caption(...)` notice when it cuts
  something off; this 2,000-char slice does not. A BA who ran a
  10,000+ character gap analysis, then opens Documentation Generator or
  Story Creator with no repo docs selected, gets a silently truncated
  starting point and may generate a document from a fraction of their
  actual source material without any indication anything was cut.
  Whether the right fix is a truncation caption, raising the limit to
  match `MAX_CHARS`, or dropping the slice entirely is a UX call, not a
  mechanical one — left for a decision.

- **`.txt` uploads have no binary-content check, unlike Source URL
  fetches and zip-backed uploads** (raised 2026-09-07).
  `extract_text_from_upload`'s `.txt` branch (~line 1063-1071) falls
  back to `raw.decode("cp1252", errors="ignore")` whenever
  `utf-8-sig` decoding fails, and `cp1252` maps every byte 0-255 to
  some character, so that fallback can never itself raise. A binary
  file renamed to end in `.txt` (a screenshot or PDF saved with the
  wrong extension, plausible since `file_uploader(type=[...])` only
  filters by extension) is silently accepted as garbled "text" with no
  warning, and can reach an AI prompt as meaningless content — the
  same failure class already fixed for Source URL fetches
  (2026-09-05) and for zip-backed uploads (see today's entry below).
  The obvious fix is a binary-content heuristic before decoding (e.g.
  rejecting raw bytes containing a NUL byte), but that has a genuine
  tradeoff: a small number of real `.txt` files saved as UTF-16
  without a BOM would also contain NUL bytes and currently still
  decode (as garbled-but-non-erroring text) via the same cp1252
  fallback, so a NUL-byte reject would newly block a rare but genuine
  case. Whether that tradeoff is acceptable, and the exact wording, is
  a decision, not a mechanical fix.

- **No cap on repository size or document count per project** (raised
  2026-09-09). Individual uploads are size-capped (`MAX_UPLOAD_BYTES`,
  plus the zip-bomb guard), but nothing bounds how many documents or
  how much cumulative text a project's `proj["documents"]` list can
  hold (`st.file_uploader(..., accept_multiple_files=True)` with no
  batch or session limit, all held in `st.session_state`). Every
  downstream tab concatenates all *selected* repo docs into one
  prompt, bounded only at the AI-call layer by `MAX_CHARS` truncation,
  not before. A user repeatedly uploading large files can grow session
  memory without bound. The right cap (doc count vs. total chars vs.
  total bytes) and what happens at the limit (reject newest, warn-only,
  evict oldest) is a product decision, not a mechanical fix.

- **Chat transcript display is never trimmed, unlike what's sent to the
  API** (raised 2026-09-09). `st.session_state["chat_history"]` is
  rendered in full on every rerun (~line 2613-2634:
  `for msg in st.session_state["chat_history"]: st.chat_message(...)`),
  while only what's *sent to Claude* is capped
  (`_recent_chat_messages`, `MAX_CHAT_MESSAGES_SENT`). In a very
  long-lived session this means unbounded DOM/session-state growth for
  display, even though the original API-cost/context-limit problem is
  already solved. Minor, non-urgent — but capping *displayed* history
  is itself a UX call (truncate vs. paginate vs. "load earlier
  messages"), not a mechanical fix.

- **Individual chat messages are silently truncated for the API with no
  on-screen trace anywhere** (raised 2026-09-10). `_recent_chat_messages`
  (~line 1658-1679, `MAX_CHAT_MESSAGE_CHARS = 6000`) appends a
  `"[...truncated for length...]"` marker to any single message over
  6,000 characters, but only in the copy sent to Claude — the message
  stored in `chat_history` and rendered on screen is untouched, per the
  function's own docstring. Every other truncation point in the file
  (`truncate()`/`MAX_CHARS`) shows an `st.caption` notice when it cuts
  something off; this one shows nothing, anywhere. Distinct from the
  open "chat transcript display never trimmed" item directly above
  (that one is unbounded *display* growth over a long session; this is
  a truncation that already happens per-message today with zero visible
  trace). Whether to surface it — an inline caption under the sent
  message, a toast, or leaving it as intentionally invisible cost/
  context-limit plumbing — is a UX call, not a mechanical fix.

- **PDF embedded images are fully decompressed into memory before any
  size check runs, unlike docx/pptx uploads** (raised 2026-09-11).
  `extract_pdf_with_annotations()` (~line 881) accesses `img.data`
  (~line 926) to get each embedded image's raw bytes; pypdf inflates
  the image's compressed stream in full at that point.
  `_assert_safe_archive()` (~line 1027) guards zip-backed uploads
  (docx/pptx) against a decompression-bomb by checking each member's
  *declared* uncompressed size before extracting anything — PDFs have
  no equivalent pre-check. `MAX_IMAGE_BYTES` (~line 697) only runs
  afterward, inside `_prepare_image_for_vision()`, by which point the
  oversized buffer already exists in memory. PDF image streams
  commonly use DEFLATE-family compression (the same family zip uses),
  so a small, crafted PDF well under `MAX_UPLOAD_BYTES` could still
  contain a highly-compressible synthetic image that expands to a very
  large in-memory buffer during that single `.data` access — the same
  risk class the archive guard exists to close, via a different file
  format. A robust fix (checking declared pixel dimensions in the
  image's XObject dictionary before pypdf decodes it, mirroring what
  `_assert_safe_archive` does for zip sizes) needs verification against
  real adversarial PDF samples that aren't available in this routine;
  a partial fix (checking `len(img.data)` right after each image, before
  moving to the next) only bounds cumulative damage across a document's
  images, not the peak memory of decoding one crafted image — a
  genuine tradeoff, left for a decision rather than a guessed patch.

- **User-typed free text is echoed back through markdown-interpreting
  widgets, so a BA's own input can visibly mangle the page** (raised
  2026-09-12). `st.caption(f"Notes accounted for: \"{proj['last_notes'][:200]}\"")`
  (~line 2168) and `st.markdown(f"**Change request:** {latest['request_text']}")`
  / `st.markdown(f"**{prev['request_text']}**")` (~lines 2537, 2559) all
  interpolate raw text the BA typed into a `st.text_area` — not AI
  output — directly into a markdown-parsing call. A change request or
  note containing a leading `#`, an unmatched `**`, or a `---` line
  renders as a heading/broken bold run/rule instead of literal text. Not
  an XSS risk (`unsafe_allow_html` isn't set at any of these sites), just
  a rendering/copy bug. The obvious-looking fix (swap `st.markdown` for
  `st.write`) does not actually fix it — `st.write` on a plain string
  falls through to the same markdown renderer. A real fix needs either a
  small markdown-escaping helper before interpolation, or `st.text()`
  (which changes the visual style to monospace/preformatted) — a
  judgment call on the tradeoff, not a mechanical one-line patch, so left
  for a decision.

- **`fetch_url_text`'s per-chunk timeout doesn't bound the total time a
  Source URL fetch can take** (raised 2026-09-13). `requests.get(...,
  timeout=10, stream=True, ...)` (~line 1185) with `requests`, a
  `timeout` on a streamed response bounds connect time and the gap
  between successive reads, not total elapsed time — a server that
  trickles at least one byte every few seconds (deliberately or just
  slow) can keep the request open far longer than the 10s the code
  implies, all while staying under the existing `MAX_FETCH_URL_BYTES`
  size cap. A real gap, but closing it means tracking wall-clock time
  across the `iter_content` loop and picking a ceiling value (and
  whether that ceiling applies to the whole redirect chain or resets
  per hop) — a small design call, not a one-line patch, so left open
  rather than guessed at.

- **New project names are deduplicated case-sensitively** (raised
  2026-09-13). The "create project" flow (~line 1804) checks `new_name
  in st.session_state["projects"]`, a plain dict-key membership test, so
  "Alpha-FinTech Migration" and "alpha-fintech migration" are treated as
  two different projects. The code change itself is small
  (case-fold the comparison), but whether project names should be
  unique case-insensitively, and what to do about any existing
  differently-cased duplicates already sitting in a user's session, is
  a product decision rather than a mechanical fix.

- **Change Impact Analyzer's history list grows unboundedly for the life
  of a session** (raised 2026-09-14). `change_impact_history.append(...)`
  (~line 2542) has no cap, and the full list is rendered via `for prev in
  reversed(change_history[:-1])` in an expander (~line 2573). Same class
  of problem as the already-open "chat transcript display is never
  trimmed" item above, but a distinct list/code path that item's wording
  doesn't cover. Worth deciding together with that item, since both
  likely want the same capping/paging strategy, rather than fixing this
  one in isolation.

- **"Build / Refresh RTM" unconditionally overwrites `rtm_rows` with no
  confirmation** (raised 2026-09-14). `proj["rtm_rows"] =
  build_rtm_rows(proj)` (~line 2478-2479) runs with no confirm prompt.
  Low-stakes today only because Story/Test Case table edits aren't
  persisted back to project state yet (see the already-open "Edits made
  in the Story / Test Case `st.data_editor` tables are never written
  back" item above) — but if that item is ever fixed, this button would
  then silently destroy a BA's manual RTM corrections in one click.
  Flagging now so whoever fixes that item considers pairing it with a
  confirm-before-overwrite (or merge) here too — a design tradeoff, not
  something to fix unilaterally tonight.

- **`.docx` table extraction only dedupes horizontally-merged cells, not
  vertically-merged ones** (raised 2026-09-14). The identity-based dedup
  at ~line 805-818 explicitly handles a cell merged across columns in one
  row, but python-docx returns a vertically-merged (row-spanning) cell's
  content once per spanned row too, with no equivalent dedup for that
  axis — a table with row-spans would duplicate that cell's text down
  every row it visually spans in the text sent to the AI. Real gap in a
  documented feature, but correctly tracking spans across rows is more
  than a one-line change and affects what content reaches the AI, so
  left for a decision rather than a guessed patch.

- **`.docx` embedded-image extraction order isn't guaranteed to be reading
  order, so a vision description could be numbered against the wrong
  image** (raised 2026-09-27). `extract_docx_with_formatting()` (~line
  862-870) collects embedded images by iterating `doc.part.rels.values()`
  — package relationship order, not the order images appear when reading
  the document top-to-bottom. The PPTX extractor (`_iter_pptx_shapes`,
  ~line 944-958) walks shapes in visual/slide order and the PDF extractor
  (~line 919-930) walks pages in order — both preserve true document
  order; the DOCX path doesn't have an equivalent. `describe_images_with_
  vision()`'s prompt (~line 750-759) tells the vision model the images are
  given "in order" and both it and the caller (~line 875) number
  descriptions on that assumption. If a `.docx`'s rels order ever diverges
  from reading order (images anchored in headers/footers, non-sequential
  edits, a file re-saved by a non-Word tool), the numbered description text
  a BA sees could get silently attached to the wrong image — and since the
  loop also caps at `MAX_IMAGES_PER_DOC`, the images chosen for description
  might not even be the first N by reading order. Same risk class as the
  already-open PDF/docx-pptx decompression-bomb items (plausible but
  unverified without testing against a real adversarially-ordered `.docx`),
  and the fix (sorting by body-anchor position) is more than a one-line
  change, so left for a decision rather than a guessed patch.

- **A failed AI regeneration redisplays the previous successful result
  right below the error banner, with no indication it's stale** (raised
  2026-09-28). The pattern `result = proj.get(...); if result: <render as
  a completed, successful-looking result>` repeats across ~7 panels:
  Meeting Intelligence (~line 2064-2099), Gap Analysis (~2227-2244),
  Documentation Generator (~2345-2418), Story Creator (~2459), Test Case
  Generator (~2491), Business Glossary (~2017), and Change Impact Analyzer
  (~2597-2621). Each reads whatever's already in `proj[...]` regardless of
  whether *this* button click produced it. If a user clicks "Analyze," the
  AI call fails (`call_structured` already shows its own `st.error(...)`),
  and the function returns `None`, nothing clears the old result — the
  *previous* successful run (possibly against different source content) is
  still sitting in `proj[...]` and renders right under the error banner
  with its own "✅ ... generated" success message, with nothing marking it
  as leftover from an earlier, unrelated run. Distinct from the already-open
  raw-exception-text item (that's about the error message itself) and the
  six-`generate_*`-functions item (that's about a *valid empty* result
  giving no feedback) — here the user does see an error, but then also sees
  an unrelated old success card right after it, which could read as "it
  actually worked." Fixing it means deciding whether to clear the stale
  result on failure, badge it as "from an earlier run," or leave the
  current behavior as intentional — a UX call across seven call sites, not
  a mechanical one-line patch.

- **Document-repository filenames are deduped case-sensitively, the same
  issue as the open project-name item but at a different call site**
  (raised 2026-09-28). `add_doc_to_repo` (~line 547-557): uploading
  `Requirements.docx` then `requirements.docx` creates two separate
  repository entries instead of treating the second as a replacement —
  same tradeoff already open above as "New project names are deduplicated
  case-sensitively" (2026-09-13), just recurring at the document-repo
  layer rather than the project-name layer. Flagging as a second call site
  in case it wasn't considered part of that same decision; worth deciding
  together rather than separately, same as the chat-history/change-impact-
  history pairing above.

- **Generating a different Document Type silently discards the previous
  draft, with no warning, while the "Documents Drafted" counter implies
  history is preserved** (raised 2026-09-29). `default_project()`'s
  `last_doc_draft`/`last_doc_type` (~lines 515-516) are single top-level
  slots shared across all 5 types in `DOC_TYPE_CODES` (BRD, FRD, Data
  Dictionary, Use Cases, As-Is/To-Be); the Documentation Generator tab
  (~lines 2343-2359) writes into the same pair of slots regardless of
  which type was selected. Generating a BRD, then switching the "Select
  Document Type to Draft" dropdown and generating a Data Dictionary,
  permanently loses access to the BRD draft for the rest of the session
  with no confirmation — yet `documents_drafted` (same three call sites)
  keeps incrementing on every successful generation regardless of type, so
  the dashboard metric ("Documents Drafted: 2") implies two retrievable
  drafts exist when only the most recent one does. Distinct from the
  already-open dashboard-counter-semantics item above (that one is only
  about increment-vs-reassign math, not data loss) and the RTM-overwrite
  item above (that one keeps the RTM's own single artifact type; this
  loses a *different* document type's content entirely). Fixing it means
  choosing between a dict keyed by `doc_type` (keeps all 5 drafts
  simultaneously) vs. a single slot with an explicit "generating a new
  document type will replace your last draft" warning before overwriting
  — a product decision, not a mechanical fix, and touches the
  render/download branch structure for that tab (~lines 2361 onward).

- **`_assert_public_url`'s SSRF guard (~line 1142-1182) does not block two
  IANA special-purpose IPv4 ranges on the pinned Python 3.11.15, confirmed
  by direct testing tonight, not speculation** (raised 2026-10-01). The
  guard checks each resolved address's `is_private`/`is_loopback`/
  `is_link_local`/`is_reserved`/`is_multicast`/`is_unspecified` properties
  (~line 1177-1178) and rejects the fetch if any is true. Tested every
  IANA IPv4 special-purpose range against this exact check on this
  environment's pinned Python (3.11.15, matching `requirements.txt`'s
  target): **100.64.0.0/10** (RFC 6598 Shared Address Space / "CGNAT")
  and **192.88.99.0/24** (RFC 3068, 6to4 relay anycast) both return
  `False` on every one of the six properties checked — a Source URL
  pointed at an address in either range is fetched by the server with no
  guard rejection. This is not a theoretical gap: **100.100.100.200**,
  inside the unblocked 100.64.0.0/10 range, is Alibaba Cloud ECS's
  well-known internal metadata endpoint (analogous in function and risk
  to AWS's 169.254.169.254, which *is* correctly blocked here via
  `is_link_local`); the 100.64.0.0/10 range is also used internally by
  AWS and GCP NAT infrastructure in some configurations. A BA on one of
  those platforms pointing the Source URL fetcher at an address in this
  range would have the server-side request go through unblocked, with
  the response read back into the app same as any other fetched page.
  Every other range in the current IANA special-purpose registry that
  was spot-checked (10/8, 127/8, 169.254/16, 172.16/12, 192.0.0/24,
  192.0.2/24, 192.168/16, 198.18/15, 198.51.100/24, 203.0.113/24, 224/4,
  240/4, 255.255.255.255) **is** correctly blocked by the existing
  checks — this is two specific, narrow gaps, not a broadly broken guard.
  Deliberately not patched tonight: this is the server's SSRF defense
  itself, the exact kind of security-critical logic this routine is
  conservative about even outside the hard `auth.py`/`db.py` ban, and a
  one-line addition done hastily risks either not fully closing the gap
  (there may be other unchecked ranges the spot-check above didn't try)
  or introducing a subtle regression in a function with no existing test
  coverage. The mechanically obvious fix is adding explicit
  `ipaddress.ip_network("100.64.0.0/10")`/`"192.88.99.0/24"` membership
  checks (and IPv6 equivalents — not checked tonight, a separate
  verification pass) alongside the existing property checks, but this
  needs a deliberate review/decision rather than a nightly guess, given
  the severity class. Recommend treating as higher priority than most
  open items above given the confirmed, concrete metadata-endpoint
  angle.

- **No cap on the number or total size of files in a single multi-file
  upload batch** (raised 2026-10-01). `st.file_uploader(...,
  accept_multiple_files=True)` (repository upload, ~line 1890-1895, and
  the Elicitation tab's uploader) checks each file individually against
  `MAX_UPLOAD_BYTES` (20MB) and the zip-bomb guard, but nothing bounds
  how many files or how much total data a single selection can contain
  before all of them are parsed synchronously in one Streamlit rerun. A
  user selecting, say, 50 files at ~20MB each is a real CPU/memory burst
  with no backgrounding or batching, even though each individual file
  passes every existing check. Distinct from the already-open "No cap on
  repository size or document count per project" item above (that one is
  about *persisted* `proj["documents"]` growth across a session; this is
  about the size of one transient upload *request* before anything is
  stored or parsed). Needs a decision on the right batch-count/total-size
  ceiling and how to surface it at the UI layer — same flavor of decision
  as the persisted-storage-cap item, possibly worth deciding together.

- **`fetch_url_text`'s content-type filter doesn't cover structured-text
  types like `application/json`** (raised 2026-10-03). The reject-list at
  ~line 1219-1224 blocks images/video/audio/fonts and a handful of
  explicit binary `application/*` types, then falls through to the HTML
  branch (BeautifulSoup `html.parser`) for everything else. A URL that
  returns JSON (e.g. a BA pastes an API endpoint instead of a webpage by
  mistake) isn't caught by that list, so it's parsed as if it were HTML —
  no crash, but `get_text()` over a JSON body produces garbled,
  meaningless "extracted text" fed silently into the project's document
  repository and from there into AI prompts, with no error or warning
  anywhere. Whether the right fix is rejecting `application/json`
  (and similar structured types) outright like the other binary types,
  or something softer, is a small scope call rather than a one-line
  patch, so left open rather than guessed at.

- **User-controlled filenames and fetched-page titles flow unescaped into
  markdown-rendering Streamlit widgets — a different input channel from
  the already-open "user-typed free text echoed through markdown" item**
  (raised 2026-10-04). That earlier item (2026-09-12) covers text a BA
  *types* into a text area (notes, change-request text) at specific
  sites. This is a separate channel — filenames the user picks when
  saving their own files, and `<title>` text scraped from fetched
  third-party webpages — hitting markdown-rendering widgets at different
  call sites: `c1.write(doc["name"])` in the Document Repository list
  (~line 1952); the filename interpolated into several
  `extract_text_from_upload` `st.error`/`st.warning` messages (~lines
  1068, 1074, 1121, 1124, 1127, 1132, 1134); `new_name` / batch-upload
  filenames / `doc_name` (which embeds a fetched page's `<title>`) in
  `st.success` toasts (~lines 1890, 1943, 1986); and `uploaded_file.name`
  in an `st.caption` (~lines 2243, 2245). Concrete, not hypothetical:
  snake_case is a common business-document naming convention (e.g.
  `Business_Requirements_Draft.docx`), and Markdown treats a matching
  pair of underscores as emphasis, so `c1.write(...)` renders that
  filename as "Business*Requirements*Draft.docx" — "Requirements"
  italicized, underscores silently eaten — instead of the literal name;
  the same corruption hits any error/warning/success/caption message
  that quotes the same filename. Same underlying tradeoff as the
  already-open item: the obvious-looking fix (swap `st.write`/`st.success`
  for a non-markdown call) either doesn't actually fix it (`st.write`
  falls through to the same renderer `st.markdown` uses) or changes
  visual style (`st.text()`), and this spans roughly 11 call sites across
  a different set of widgets than the 2026-09-12 item — a human should
  confirm the site list and pick the fix approach (an escaping helper vs.
  a widget swap) rather than have an automated sweep guess at ~11 sites
  in one pass.

- **CSV uploads have the same unguarded binary-content fallback as the
  already-open `.txt` item, at a separate call site** (raised
  2026-10-06). `extract_text_from_upload`'s `.csv` branch (~line
  1099-1111) uses the identical BOM-detection + `cp1252(errors="ignore")`
  fallback already tracked for the `.txt` branch (2026-09-07), but that
  item's wording only names `.txt`. Somewhat lower-confidence/lower-
  frequency than the `.txt` case since the decoded text is then run
  through `pd.read_csv`, which is more likely (not guaranteed) to raise a
  caught parser error on genuinely binary content — but the risk is real.
  Worth deciding together with the `.txt` item rather than separately,
  same precedent as other same-issue-different-call-site entries above.

- **ScopeBot's chat context note silently truncates the project
  description to 500 chars with no notice** (raised 2026-10-06).
  `chat_with_bot` (~line 1781) sends `proj['description'][:500]` as
  background context with no caption, unlike every other truncation
  point in the file. Low practical impact — this is invisible context
  never shown to the user to edit, and ScopeBot's framing is coarse-
  grained anyway — so this may be a defensible intentional exception
  rather than an oversight; left for a decision rather than assumed.

- **The Project Manager placeholder module's "Select Project to View"
  dropdown does nothing** (raised 2026-10-06). `pm_module` (~line 2668)
  renders a dropdown whose selected value is never read or used
  anywhere. Low priority since the whole module is explicitly documented
  as an unbuilt placeholder, but it currently looks functional to a user
  while silently doing nothing — worth a decision on whether to remove
  it until the module is real, rather than leave a dead control in a
  shipped UI.

- **Two more call sites of the already-open "failed AI regeneration
  redisplays the previous successful result with no staleness
  indication" item** (raised 2026-10-07, extending the 2026-09-28 item).
  That item enumerates 7 panels following the `result = proj.get(x); if
  result: <render as fresh>` pattern with no indication the rendered
  result predates a just-failed regeneration click. Verified two more
  panels follow the identical pattern, not in that enumeration: Workshop
  Prep (`synergyai_app.py` ~line 2147-2186, `proj["workshop_prep"]`) and
  Prioritization (~line 2284-2316, `proj["prioritization"]`). Same fix
  shape as the original item, so should be decided together with it
  rather than in isolation.

- **Several `generate_*`/`analyze_*` panels show no success confirmation
  at all when a generation succeeds, unlike Meeting Intelligence, Gap
  Analysis, and the Documentation Generator, which all show an explicit
  `st.success(...)`** (raised 2026-10-07). Verified by reading each
  panel's render block: Stories (~line 2487-2495), Test Cases (~line
  2519-2521), Business Glossary (~line 2044-2046), Prioritization
  (~line 2284-2296), and Workshop Prep (~line 2147-2158) populate and
  render their tables/content with no success banner — the only signal
  of completion is the table/content appearing. Distinct from the
  already-open "six `generate_*` functions give no UI feedback on a
  valid empty result" item (2026-08-30): that one is about the
  empty-vs-failure ambiguity specifically; this is about the absence of
  positive confirmation on an ordinary successful non-empty result.
  Low severity — the content itself is visible proof of success — so
  flagging as a minor copy/UX consistency gap rather than fixing; the
  right wording/placement is a small judgment call best bundled with
  any future pass on the related stale-result item above, since both
  touch the same panels.

- **The "Client / Stakeholder" project field is captured but never
  surfaced or used anywhere** (raised 2026-10-07). `proj["client"]` is
  set once, at the `st.text_input` on `synergyai_app.py` line 1859
  (default `""` from `default_project()` line 506), and confirmed via
  grep to have no other read site in the whole file — not shown on the
  dashboard, not in any generated document, not sent to any AI prompt.
  Not a bug, just an apparently-incomplete feature noticed during a
  routine read-through — worth a decision on whether to surface it
  somewhere (dashboard, document headers) or drop the field, rather than
  leave a dead input in a shipped UI.

- **The "Create a New Project" form silently discards the Description
  field on a validation failure** (raised 2026-10-08). The form at
  `synergyai_app.py` line 1875 is `st.form(key="new_project_form",
  clear_on_submit=True)`. Streamlit's `clear_on_submit=True` resets every
  widget inside the form to its default on *every* submission, regardless
  of what the handler does — including the two validation-failure
  branches at lines 1882/1884 (`st.warning("Give the project a name.")`
  and `st.warning("A project with this name already exists.")`). A BA who
  types a project name, writes a paragraph of description, and submits
  with a name that's empty or already taken loses the description text
  with no indication anything was cleared — only the warning banner shows,
  not what disappeared. Verified directly against the code (lines
  1875-1891), not just taken on a review agent's word. The mechanically
  obvious-looking fix (`clear_on_submit=False` plus an explicit clear only
  on the success path, ~line 1888-1891) is a real UX call, not a one-line
  patch — e.g. whether the name field should also survive a failed
  submission, and whether `clear_on_submit=False` has any other visible
  effect on this specific form — so left for a decision rather than
  guessed at.

- **`.docx` header/footer content and `.pptx` slide-master/layout content
  are never read at all — not merely mis-ordered, entirely absent**
  (raised 2026-10-09; confirms and upgrades a 2026-10-04 aside that was
  deliberately left unverified/untracked at the time).
  `extract_docx_with_formatting()` (~line 800-802) walks
  `doc.iter_inner_content()`, which is python-docx's
  main-body-only iterator (paragraphs and tables in document order); it
  never visits a header or footer part, each of which keeps its own
  separate paragraphs/relationships. Its embedded-image collection
  (~line 861-863) only reads `doc.part.rels.values()` — the main document
  part's relationships — so an image embedded only in a header or footer
  (e.g. a company logo, or a diagram placed in a template's standing
  header) is never collected, not just mis-ordered relative to body
  images (distinct from the already-open rels-order item above).
  `extract_pptx_with_formatting()` (~line 967-971) iterates only
  `prs.slides`; `prs.slide_masters` and `prs.slide_layouts` are never
  touched, so text or images placed on a slide master/layout (common for
  template boilerplate, a standing diagram, or a company footer applied
  to every slide) are likewise silently invisible to every downstream AI
  call — no error, no warning, just absent from what the AI sees.
  Confirmed directly tonight by reading both functions end to end: these
  are the only iteration points in either extractor. Whether this is
  worth the added parsing complexity, given how rarely a BA's actual
  *requirements* content (as opposed to boilerplate/branding) lives in a
  header, footer, master, or layout rather than the main body/slide area,
  is a product call, not a mechanical fix — left for a decision rather
  than guessed at.

- **Three free-text `st.text_input` fields have no `max_chars`, unlike every
  other free-text widget in the file** (raised 2026-10-14). Every
  `st.text_area` is capped at `max_chars=MAX_CHARS` (15,000) — description
  (~line 1868-1870), `new_desc` (~1877), notes (~2216-2222), `context_text`
  (~2341-2344), `user_suggestion` (~2348-2351), `notes_text` (~2474-2477),
  `change_request_text` (~2599-2605) — and the one other `st.text_input`,
  workshop `focus_area` (~2141-2145), is capped the same way. Three
  `st.text_input` calls are not: `proj["client"]` ("Client / Stakeholder",
  ~line 1859), `new_name` ("New Project Name", ~line 1876), and `url_input`
  ("Public webpage URL", ~line 1969). Verified directly by reading each site
  (not taken on a review agent's word). Concrete, not just theoretical: a BA
  can type an unbounded-length string into any of these three; `new_name`
  becomes an unbounded dict key in `st.session_state["projects"]` and is
  interpolated into dozens of widget keys and (HTML-escaped, not an XSS
  concern) section headers; `url_input` is unbounded before
  `_assert_public_url`/`fetch_url_text` ever see it. None of these crash
  today — this is a consistency/hygiene gap, not an active bug. The
  mechanically-obvious move (copy `max_chars=MAX_CHARS` onto all three)
  isn't actually the right fix: `MAX_CHARS` (15,000) was sized for large
  prompt-bound text bodies, not short identifying fields like a project
  name, client name, or a URL, where a much smaller cap (a few hundred
  chars) is the sane choice — picking the right per-field cap is a UX
  judgment call, so left for a decision rather than guessed at.

- **Two more call sites of the already-open "Edits made in the Story /
  Test Case `st.data_editor` tables are never written back to project
  state" item** (raised 2026-10-18, extending the 2026-08-30 item). That
  item names the Story and Test Case editors; verified directly tonight
  that the Glossary editor (`edited_gl_df = st.data_editor(...)`,
  `synergyai_app.py` ~line 2056) and the RTM editor (`edited_rtm_df =
  st.data_editor(...)`, ~line 2579) have the identical gap: each edited
  frame is used only for the two export buttons directly below it
  (~lines 2061-2068 and 2584-2590) and is never saved back into
  `proj["glossary"]` or `proj["rtm_rows"]`. A BA who corrects a glossary
  term or an RTM link, then re-exports later or lets "Build / Refresh
  RTM" regenerate, silently loses the edit — same fix shape as the
  original item, so should be decided together with it rather than in
  isolation.

- **A sixth call site of the already-open "several `generate_*`/
  `analyze_*` panels show no success confirmation" item** (raised
  2026-10-18, extending the 2026-10-07 item). "Build / Refresh RTM"
  (`synergyai_app.py` ~line 2561-2562) also shows no `st.success`/
  `st.info` after a successful build, the same gap already tracked for
  Stories, Test Cases, Business Glossary, Prioritization, and Workshop
  Prep. Low severity for the same reason as the original item — the RTM
  table appearing is itself visible proof of success — so bundling here
  rather than fixing in isolation.

- **Success messages shown immediately before `st.rerun()` are discarded
  before the user ever sees them, at three call sites — including the
  "replaced an existing document" overwrite/duplicate notes added by
  earlier nightly fixes** (raised 2026-10-19). `st.rerun()` throws away
  everything the current Streamlit run drew; the new run never redraws
  the discarded message, so it cannot be seen even momentarily.
  Confirmed with a minimal `streamlit.testing.v1.AppTest` script
  reproducing the same pattern: the success element is empty on the next
  run even though the underlying state change persisted. Three sites:
  `synergyai_app.py` ~line 1890-1891 ("Created project '…'." before the
  rerun needed for the project switch), ~1943-1944 (the "Added N
  document(s)…" message, including the overwrite/duplicate notes from
  commits `1df5b19` and `6fcbee4` — these are now silently invisible,
  not just inconsistent), and ~1986-1987 ("Added '[URL] …' to the
  repository"). A related gap noticed at the same site: the Source URL
  path (~1984-1986) names the new document `[URL] {title}`, and
  `add_doc_to_repo` silently replaces any existing document with that
  exact name (re-fetching a URL, or fetching two different pages that
  happen to share a `<title>` like "Home", silently overwrites the
  earlier one) — unlike the upload path (~1937-1941) and the Elicitation
  path (~2240-2245), this path has no overwrite/duplicate check or
  message at all, so even fixing the rerun issue wouldn't by itself warn
  the user here. Not a one-line fix: the right approach is either saving
  the message in `st.session_state` and showing it at the top of the
  next run (works at all three sites), or dropping `st.rerun()` at the
  two sites where later code in the same run already redraws the
  affected widgets (looks possible at ~1944 and ~1987, not at ~1891
  which needs the rerun for the project switch itself) — a design choice,
  plus a decision on whether the URL path should gain the same
  "replaced an existing document" note the other two paths have. Left
  for a decision rather than guessed at.

- **CSV exports (4 call sites) can carry CSV/formula injection
  (CWE-1236), the same risk class as the Excel formula-injection issue
  fixed 2026-11-06, but with no safe mechanical fix** (raised
  2026-11-06). `to_csv(...)` is called at `synergyai_app.py` ~lines 2146,
  2333, 2525, and 2563. Any cell whose text starts with `=`, `+`, `-`, or
  `@` (AI output grounded in a fetched webpage, or BA-typed text in a
  `st.data_editor` table) is written byte-for-byte into the CSV, and
  Excel treats such a leading character as a live formula when the file
  is opened there — confirmed as the classic, well-documented CSV-
  injection pattern, not theoretical. Unlike the xlsx case (fixed tonight
  by flipping openpyxl's cell type back to text with zero visible change),
  CSV has no equivalent metadata-only fix: the standard mitigation
  (prefixing the cell with a leading `'`) changes the literal file
  content, and these CSVs are positioned as ready to import into
  JIRA/Azure DevOps — a leading `'` on a legitimate value like `-5%` or a
  step beginning `- click Save` would land in the imported ticket/field
  and could corrupt real data. Picking which leading characters to guard
  against and accepting (or avoiding) that content change is a product
  decision, not a mechanical patch, so left open rather than guessed at.

- **A likely seventh call site of the already-open "six `generate_*`
  functions give no UI feedback when the AI validly returns an empty
  result" item** (raised 2026-11-14, extending the 2026-08-30 item;
  moderate confidence, worth a human glance). `generate_document()`
  (`synergyai_app.py` line 1480) returns `call_text(...)`'s result
  directly, which can be `""` with no signal distinguishing "the model
  validly returned no text" from any other no-op. Its caller's `if
  draft:` (~line 2404, the BRD/FRD/Use Cases branch) treats an empty
  string the same as nothing happened — no counter increment, no error,
  no stale-draft clearing — the identical pattern already tracked for
  the other six `generate_*` functions, just not named in that item's
  enumeration. Same fix-shape and same "needs a wording decision" reason
  the original item is open, so not fixed directly tonight; flagging as
  a probable missing call site for that same item rather than a new one.

- **ScopeBot's job executor silently drops the "previous step" chaining
  for three of its six job types, confirmed by direct repro with fakes,
  not speculation** (raised 2026-11-19). `agent.run_jobs()` tracks a
  `previous_output` variable that a later job's `input_source =
  "previous_step"` reads (~line 232-235). Only `generate_document` and
  `generate_stories` actually set it to their own result. `generate_glossary`
  (~line 312-320) and `generate_prioritization` (~line 322-329) never assign
  it at all; `analyze_gaps` (~line 245) assigns it to `source_text` — the
  text that was just fed *in* to the analysis, not the analysis's own
  findings. Reproduced directly: a two-job queue
  `[generate_glossary(repository), generate_document(BRD, previous_step)]`
  run against fakes with `run_jobs()` produces a BRD drafted from the raw
  repository text, silently ignoring the glossary step entirely — `results`
  shows both steps as having succeeded, with nothing indicating the
  requested chaining didn't happen (the `previous_output` guard at line 232
  is `and previous_output:`, so a falsy/stale value fails open to
  `repository_text` rather than raising anything). This is distinct from
  the already-open "ScopeBot's tool-calling is not yet verified against the
  live API" item above: that one is about what the *model* decides to plan;
  this is a bug in the *executor* itself, present regardless of what gets
  planned, and demonstrated with no model involved. `generate_test_cases`
  (~line 295-310) has the same non-assignment, but that one is explained by
  an in-code comment (it deliberately chains through `proj["stories"]`
  instead) — not clearly a bug, just unverified whether a *following* step
  chaining off test-case output specifically is ever a case users hit.
  Not fixed tonight: the mechanical gap (missing assignments) is obvious,
  but the *right* text to feed forward for a glossary or a prioritization
  result is a real design choice (full term list? a summary? how is it
  worded so the next generator's prompt makes sense of it?), the same kind
  of judgment call this routine leaves for Devarsh elsewhere. Given this
  sits inside the same chaining logic the 2026-11-18 session flagged as
  needing tuning once watched against a real key, recommend deciding this
  alongside that live-verification pass rather than patching it blind.

- **ScopeBot's chat reply text is silently overwritten, not combined, if the
  model emits more than one tool-use block in a single turn** (raised
  2026-12-02). `synergyai_app.py` ~lines 2999-3032: inside `for call in
  tool_uses:`, each branch (`queue_jobs`, `ask_clarifying_question`,
  `update_project_field`) reassigns the single `reply` variable with no
  accumulation across iterations. The Anthropic API permits a response to
  contain multiple `tool_use` blocks in one turn, and `chat_with_bot`'s call
  (`call_chat_with_tools`) passes no `tool_choice` constraint limiting the
  model to one — so a request like "update the project status to In
  Progress and then draft the BRD" could have the model call both
  `update_project_field` and `queue_jobs` in the same response; whichever
  branch runs last wins, and the other tool's explanatory text (e.g.
  `queue_jobs`'s "Here's what I'd run... confirm below") is silently
  dropped from the chat bubble even though the underlying state change
  (the field update, or `pending_jobs`) still happens correctly. Distinct
  from the already-open "ScopeBot's tool-calling is not yet verified
  against the live API" item (2026-11-18): that one is about what the
  *model* decides to plan; this is a bug in the *display* layer, present
  for any multi-tool-use response regardless of what's planned. Whether the
  model actually emits multiple tool-use blocks for a single ScopeBot turn
  in practice is unverified for the same reason that item is open (no live
  API key exercised yet), and the right fix (concatenate all replies in
  order? show only the first? only the last substantive one?) is a UX
  judgment call, not a mechanical patch — recommend deciding alongside the
  live-API verification pass and the 2026-11-19 job-chaining executor bug,
  since all three sit in the same ScopeBot code path and verification
  session.

- **`agent.py`'s module-level `PROJECT_STATUSES` constant (line 43) is
  unreferenced dead code** (raised 2026-12-02). Confirmed via grep that
  nothing in `agent.py` or `synergyai_app.py` ever reads
  `agent.PROJECT_STATUSES` — `synergyai_app.py` has its own separate,
  currently-identical copy (line 46) and uses only that one, both for the
  project-status dropdown (~line 2011-2012) and for `update_project_field`'s
  validation (~line 3026-3027). Not a live bug today (the two lists'
  values match), but it's a duplicate that could silently drift from the
  real list if only one copy is ever edited, and dead code is itself worth
  removing. A trivial one-line deletion with zero behavior change, but
  "remove this dead code" doesn't fit squarely inside tonight's five
  fix-categories (bug / missing error handling / UX polish / requirements
  drift / contained security hygiene), so left for Devarsh's call rather
  than swept out unilaterally.

- **Three more call sites of the already-open "ScopeBot's job executor
  silently drops the 'previous step' chaining" item** (raised 2026-12-07,
  extending the 2026-11-19 item). That item documents `agent.py`'s
  `run_jobs()` failing to assign `previous_output` for `generate_glossary`
  and `generate_prioritization`, and assigning it to the wrong value for
  `analyze_gaps`. Verified directly tonight that three more success
  branches have the identical gap: `generate_change_impact` (~line
  396-397), `generate_workshop_prep` (~line 407-411), and `process_meeting`
  (~line 419-422) never assign `previous_output` either — so a queued job
  chained after any of these three (e.g. "assess this change request's
  impact, then draft an updated BRD from that") silently falls back to the
  raw repository text via the same `and previous_output:` fail-open guard,
  with nothing indicating the requested chaining didn't happen. (`build_rtm`
  has no text output to chain, and `draft_project_description` is already
  documented as deliberately not chaining — neither is a new gap.) Same
  fix-shape and same open design question (what text should chain forward
  for each job type) the original item is already waiting on — not a new
  decision, just more call sites to fold into that same one whenever it's
  addressed.

- **The dashboard's "Open Gaps (latest analysis)" metric conflates
  document-grounded gaps with domain-pack-raised ones, unlike the gap
  analysis panel itself** (raised 2026-12-13, after the domain-packs
  feature landed directly on main the same day — commit `3b46340`, not
  from this routine). `render_dashboard()` (`synergyai_app.py`, the
  `col4.metric("Open Gaps (latest analysis)", open_gaps)` line) counts
  `len(gap_result.get("open_questions", []))` with no filter on the new
  `source` field, so a finding typed `"Domain Expectation"` (the pack
  "expects this and the documents are silent" case) counts identically to
  one actually grounded in the source material. The analysis panel right
  below it deliberately splits these into two visually distinct sections
  specifically so a reader can tell "your document contradicts itself"
  from "your field usually covers this and your document is silent" — the
  dashboard tile undoes that distinction for anyone who only glances at
  the summary view. Not a bug in the new feature's core safety mechanism
  (the anti-fabrication framing, provenance labeling and 84 of 85 new
  smoke-test checks all look solid — see tonight's entry below), just a
  UX consistency gap one layer up. Whether the tile should show two
  numbers, a combined count with a caption, or stay as-is is a small
  judgment call, so left for a decision rather than changed unilaterally.

- **Change Impact Analyzer never reads the project's document repository
  directly, unlike the Documentation Generator and Story Creator tabs**
  (raised 2026-12-15). The "Analyze Change Impact" handler
  (`synergyai_app.py` ~lines 3224-3232) builds `existing_context` from only
  `proj.get("extracted_text")` (whatever was last used in the Elicitation
  Analysis tab) and `proj.get("stories")` (already-generated stories) —
  never from `proj["documents"]` itself. A BA who has uploaded documents to
  the repository but hasn't yet run "Analyze for Gaps" (so `extracted_text`
  is still `""`) and hasn't generated stories gets `existing_context` as
  empty, silently falling back to the system prompt's "assess the change
  request on its own" path — a much weaker analysis than a project with
  real documents loaded would suggest is happening. Whether this is a bug
  (should also read `proj["documents"]` like the other tabs) or intentional
  scope (the tab's own caption says it checks "against this project's
  requirements/stories," not raw source documents) is a real judgment call,
  so left for a decision rather than changed unilaterally.

---

## 2027-01-02

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: still no new commits touching app code since `3b46340`
  (2026-12-12) — 21 quiet nights in a row now.
- Fresh container; built a scratch venv under Python 3.11 (matching CI/
  `requirements.txt`'s target) — installed cleanly, no resolver conflicts.
  `python3 -m py_compile` on all six modules (including `auth.py`/`db.py`,
  compile-only, not opened/edited for content), `python3 evals/run_evals.py
  --dry-run` (7 fixtures loaded, no API calls), and `qa/smoke_test.py`
  (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as every recent night (no outbound DNS resolution in
  this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03) and `evals/LEARNED.md`
  (still no entries) are unchanged — no confirmed repeated AI-output
  regression to act on tonight. Staleness is the already-open "Nightly Evals
  GitHub Action has been failing" item; not re-raised.
- Re-verified `requirements.txt` against actual imports via an AST parse
  (not just a visual grep) across all six modules — every third-party
  import (`PIL`, `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`,
  `pypdf`, `requests`, `streamlit`, `streamlit_authenticator`) maps cleanly
  to a pinned package. No drift.
- Re-ran `pip-audit` against `requirements.txt` (same 70 findings as
  2026-12-31, all in `Pillow==12.3.0`/`pypdf==6.16.2`) and, new tonight,
  checked each finding's fix-version column plus PyPI's actual release
  list for both packages — this refines, but doesn't change the decision
  on, the existing open item just above: **Pillow** genuinely has no
  intermediate release between `12.3.0` and the next one, `13.0.0` — the
  fix really does require the major jump already described. **pypdf**,
  however, has fixes spread across `6.17.0` through `6.21.4` that close
  every one of its findings except one (`CVE-2026-150312`, fixed only in
  `7.2.0`) — so most of pypdf's CVE exposure could in principle be closed
  by a same-major-version bump (`6.16.2` → `6.21.4`) rather than the 6→7
  jump the existing item describes for "both" libraries. Not acting on
  this tonight: the existing item's actual reasoning for leaving it
  open — no real sample PDFs or an API key available to this routine to
  re-verify the parsing/export path after bumping — applies exactly the
  same to a same-major five-minor-version jump as to a cross-major one, so
  this doesn't change the "needs Devarsh or a session with real test
  documents" conclusion, just gives a more precise menu of options for
  whoever does that bump. Recorded here rather than editing the
  2026-12-31 entry, per the append-only rule.
- Grepped all four non-auth modules for doubled words and a list of common
  English typos (a new-ish angle, not tried on recent nights) — nothing
  found.
- No new open item added tonight (one existing item's pypdf framing
  refined by the note above, not changed); none resolved. `auth.py`,
  `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or edited
  tonight.

---

## 2027-01-01

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: still no new commits touching app code since `3b46340`
  (2026-12-12) — 20 quiet nights in a row now.
- Built a scratch venv under Python 3.11 (matching CI/`requirements.txt`'s
  target) from `requirements.txt` — installed cleanly, no resolver conflicts.
  `python3 -m py_compile` on all six modules (including `auth.py`/`db.py`,
  compile-only, not opened/edited for content), `python3 evals/run_evals.py
  --dry-run` (7 fixtures loaded, no API calls), and `qa/smoke_test.py`
  (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as every recent night (confirmed by reading the test:
  it calls `_assert_public_url` against a real hostname, which needs outbound
  DNS resolution this container doesn't have) — not a regression.
- `evals/latest_report.md` and `evals/runs.jsonl` are both still dated
  2026-12-03; `evals/LEARNED.md` still has no entries — no confirmed repeated
  AI-output regression to act on tonight. Report/runs staleness is the
  already-open "Nightly Evals GitHub Action has been failing" item; not
  re-raised, and not a nightly-routine fix per that item's own note.
- Confirmed `requirements.txt` still matches actual imports across all six
  modules (checked via AST parse, not just a visual read) — no drift.
- Ran one more independent review pass (a fresh sub-agent with no memory of
  prior nights' findings, specifically hunting for off-by-one errors, bad
  exception handling, KeyError/IndexError risk, string-formatting bugs, and
  user-facing typos) to cross-check against the now very large open-items
  backlog. It surfaced two things, both already tracked: the multi-
  tool-use-block reply-overwrite bug in the ScopeBot chat handler
  (`synergyai_app.py` ~line 3448-3486) is the same bug as the already-open
  "ScopeBot's chat reply text is silently overwritten... if the model emits
  more than one tool-use block" item (2026-12-02) — same lines, same root
  cause, same two-branch failure scenario already described there — so not
  re-raised as new, just independent confirmation the existing item is real
  and still present. Its "minor note" on `agent.py`'s `PROJECT_STATUSES`
  vs. `synergyai_app.py`'s own copy is likewise the same drift risk as the
  already-open "`agent.py`'s module-level `PROJECT_STATUSES` constant... is
  unreferenced dead code" item (2026-12-02), just restated — not re-raised
  either. Good signal that the backlog is actually comprehensive at this
  point, not that nothing's being checked.
- No new open item added tonight; none resolved. `auth.py`, `db.py`,
  `AUTH_ENABLED`, and `check_access()` were not opened or edited tonight.

---

## 2026-12-31

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits touching app code since `3b46340`
  (2026-12-12) — 19 quiet nights in a row now.
- Fresh container; `python3.11` was available this time. Built a scratch
  venv under 3.11 (matching CI/`requirements.txt`'s target) from
  `requirements.txt` — installed cleanly, no resolver conflicts.
  `python3 -m py_compile` on all six modules (including `auth.py`/`db.py`,
  compile-only, not opened/edited for content), `python3 evals/run_evals.py
  --dry-run` (7 fixtures loaded, no API calls), and `qa/smoke_test.py`
  (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as every recent night (no outbound DNS resolution in
  this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still "No entries yet") are unchanged — no confirmed
  repeated AI-output regression to act on tonight. The report staleness is
  the already-open "Nightly Evals GitHub Action has been failing" item; not
  re-raised.
- Ran `pyflakes` against `synergyai_app.py`, `agent.py`, `domain_packs.py`,
  `theme.py` (zero warnings) and `bandit` against the same four files for a
  dedicated security-linter pass not run on prior nights — only 4 low-
  severity `try/except: pass|continue` findings, all in the image-extraction
  fallback paths (`.docx`/`.pptx` embedded-image collection), which are an
  intentional best-effort skip-the-bad-image design, not a bug; no
  medium/high findings.
- New this tonight: ran `pip-audit` against `requirements.txt` — the pinned
  versions had not previously been checked against a CVE database, only
  checked for import-vs-pin drift. Found 70 known vulnerabilities, all in
  `Pillow==12.3.0` and `pypdf==6.16.2` (every other pinned package came back
  clean). Added as a new, above-normal-priority open item above rather than
  bumped tonight — both are major-version jumps and both libraries sit
  directly on the untrusted-upload parsing path, so this needs a deliberate
  bump-and-reverify pass, not a nightly guess.
- Code is byte-for-byte unchanged since the last several independent full
  read-throughs (2026-12-13 domain-packs read, 2026-12-15 full
  read-through, 2026-12-17 sub-agent full read-through) and the open items
  list already covers everything found across those passes, so a repeat
  full line-by-line review was judged very low-yield again tonight — same
  call made on each of the last several nights. `pip-audit` and `bandit`
  were run instead as two different-angle checks that hadn't been tried
  before.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No code change tonight; one new item added to the Open items list (the
Pillow/pypdf CVE finding above); none resolved.

---

## 2026-12-30

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits touching app code since `3b46340`
  (2026-12-12), confirmed via `git diff 3b46340..HEAD -- synergyai_app.py
  agent.py domain_packs.py theme.py auth.py db.py requirements.txt`
  returning a completely empty diff — 18 quiet nights in a row now.
- Fresh container (Python 3.13.18, no 3.11 available); built a scratch venv
  under the session scratchpad from `requirements.txt` — installed cleanly,
  no resolver conflicts. `python3 -m py_compile` on all six modules
  (including `auth.py`/`db.py`, compile-only, not opened/edited for content),
  `python3 evals/run_evals.py --dry-run` (7 fixtures loaded, no API calls),
  and `qa/smoke_test.py` (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as every recent night (no outbound DNS resolution in
  this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still "No entries yet") are unchanged — no confirmed
  repeated AI-output regression to act on tonight. The report staleness is
  the already-open "Nightly Evals GitHub Action has been failing" item; not
  re-raised.
- Ran an independent hygiene sweep: `pyflakes` against `synergyai_app.py`,
  `agent.py`, `domain_packs.py`, `theme.py` (zero warnings — no unused
  imports, undefined names, or unused local bindings), a grep for
  `otp_email` references (none), `TODO`/`FIXME`/`XXX`/`HACK` markers (none),
  and bare `except:` clauses (none) across those same four files. Also
  re-checked every third-party import in `synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `qa/smoke_test.py`, and
  `evals/run_evals.py` against `requirements.txt` by hand — `PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`, `streamlit_authenticator` all resolve to an
  exact-match pin, no drift either direction.
- Code is byte-for-byte unchanged since the last several independent full
  read-throughs (2026-12-13 domain-packs read, 2026-12-15 full
  read-through, 2026-12-17 sub-agent full read-through) and the open items
  list already covers everything found across those passes, so a repeat
  full line-by-line review was judged very low-yield again tonight — same
  call made on each of the last several nights.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-29

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `d6f7b6c`
  (2026-12-28 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`, `requirements.txt`) is
  still unchanged since `3b46340` (2026-12-12), confirmed via `git log
  3b46340..HEAD -- <those files>` and `git diff 3b46340..HEAD -- <those
  files>` both returning empty — 17 quiet nights in a row now.
- Fresh container; this one actually had `python3.11` available (unlike the
  last several nights, which fell back to 3.13). Built a scratch venv under
  3.11, matching CI/`requirements.txt`'s target, and installed cleanly with
  no resolver conflicts. `python3 -m py_compile` on `synergyai_app.py`,
  `agent.py`, `domain_packs.py`, `theme.py`, `auth.py`, `db.py` (the last two
  compile-only, not opened/edited for content), `python3 evals/run_evals.py
  --dry-run` (7 fixtures loaded, no API calls), and `qa/smoke_test.py`
  (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as every recent night (no outbound DNS resolution in
  this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still "No entries yet") are unchanged — no confirmed
  repeated AI-output regression to act on tonight. The report staleness is
  the already-open "Nightly Evals GitHub Action has been failing" item; not
  re-raised.
- Ran an independent hygiene pass using a tool not used on recent nights:
  `pyflakes` against `synergyai_app.py`, `agent.py`, `domain_packs.py`,
  `theme.py` (the four non-security-critical modules) — zero warnings, so no
  unused imports, undefined names, or unused local bindings anywhere in
  those files. Also re-ran the AST-based import scan against
  `requirements.txt` (`PIL`, `anthropic`, `bs4`, `docx`, `openpyxl`,
  `pandas`, `pptx`, `pypdf`, `requests`, `streamlit`,
  `streamlit_authenticator` — every third-party import resolves to an
  exact-match pin, no drift either direction).
- Code is byte-for-byte unchanged since the last several independent full
  read-throughs (2026-12-13 domain-packs read, 2026-12-15 full
  read-through, 2026-12-17 sub-agent full read-through), so a repeat full
  line-by-line review was judged very low-yield again tonight — same call
  made on each of the last several nights. `pyflakes` was chosen instead as
  a cheap, different-angle check that hadn't been run before.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-28

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits touching app code since `3b46340`
  (2026-12-12), confirmed via `git diff 3b46340..HEAD -- synergyai_app.py
  agent.py domain_packs.py theme.py auth.py db.py requirements.txt`
  returning a completely empty diff — 16 quiet nights in a row now.
- Fresh container; built a scratch venv (Python 3.13.18, no 3.11 available)
  from `requirements.txt` in the session scratchpad — installed cleanly, no
  resolver conflicts. `python3 -m py_compile` on all six modules (including
  `auth.py`/`db.py`, compile-only, not opened/edited for content),
  `python3 evals/run_evals.py --dry-run` (7 fixtures loaded, no API calls),
  and `qa/smoke_test.py` (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as every recent night (no outbound DNS resolution in
  this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still "No entries yet") are unchanged; `evals/runs.jsonl`'s
  last entry is still the same 2026-12-03 02:07 UTC run — no confirmed
  repeated AI-output regression to act on tonight. The report staleness is
  the already-open "Nightly Evals GitHub Action has been failing" item; not
  re-raised.
- Ran my own hygiene sweep rather than relying on precedent: a grep sweep
  (bare `except:`, `eval`/`exec`/`pickle`/`subprocess`/`os.system`, stray
  `print(` calls, `TODO`/`FIXME`/`XXX`/`HACK` markers, stale `otp_email.py`
  references) across `synergyai_app.py`/`agent.py`/`domain_packs.py`/
  `theme.py`, plus a standalone AST-based import scan of
  `synergyai_app.py`/`agent.py`/`domain_packs.py`/`theme.py`/
  `qa/smoke_test.py`/`evals/run_evals.py`/`auth.py` against
  `requirements.txt` — all third-party imports (`PIL`, `anthropic`, `bs4`,
  `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`, `requests`, `streamlit`,
  `streamlit_authenticator`) resolve to an exact-match pin, no drift either
  direction. No stray prints, bare excepts, dangerous builtins, markers, or
  stale references found.
- Given the code is byte-for-byte unchanged since the last several
  independent full read-throughs (2026-12-13 domain-packs read, 2026-12-15
  full read-through, 2026-12-17 sub-agent full read-through) and the open
  items list already covers everything found across those passes, a repeat
  full line-by-line review was judged very low-yield again tonight — same
  call made on each of the last several nights.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-27

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits touching app code since `3b46340`
  (2026-12-12), confirmed via `git log 3b46340..HEAD -- synergyai_app.py
  agent.py domain_packs.py theme.py auth.py db.py requirements.txt`
  returning empty — 18 quiet nights in a row now. Every intervening commit
  on `main` is one of this routine's own log-only entries.
- Fresh container; built a scratch venv (Python 3.13.18, no 3.11 available)
  from `requirements.txt` — installed cleanly, no resolver conflicts.
  `python3 -m py_compile` on all six modules (including `auth.py`/`db.py`,
  compile-only, not opened/edited for content), `python3 evals/run_evals.py
  --dry-run` (7 fixtures loaded, no API calls), and `qa/smoke_test.py`
  (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as every recent night (no outbound DNS resolution in
  this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still "No entries yet") are unchanged — no confirmed
  repeated AI-output regression to act on tonight. The report staleness is
  the already-open "Nightly Evals GitHub Action has been failing" item; not
  re-raised.
- Ran an independent hygiene sweep rather than relying on precedent: an
  AST-based import scan of `synergyai_app.py`/`agent.py`/`domain_packs.py`/
  `theme.py`/`qa/smoke_test.py`/`evals/run_evals.py` against
  `requirements.txt` (every third-party import — `PIL`, `anthropic`, `bs4`,
  `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`, `requests`, `streamlit` —
  resolves to an exact-match pin, confirmed `auth.py`'s
  `streamlit_authenticator` import is likewise pinned and used, no drift
  either direction), plus a grep sweep (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, stray `print(` calls — the only hits
  were `_projects_fingerprint` matching the substring, not real `print()`
  calls — `TODO`/`FIXME`/`XXX`/`HACK` markers, stale `otp_email.py`
  references) — all came back clean.
- Code is byte-for-byte unchanged since the last several independent full
  read-throughs (2026-12-13 domain-packs read, 2026-12-15 full
  read-through, 2026-12-17 sub-agent full read-through), so a repeat full
  line-by-line review was judged very low-yield again tonight — same call
  made on each of the last several nights.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-26

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `214ecde`
  (2026-12-25 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`, `requirements.txt`) is
  still unchanged since `3b46340` (2026-12-12), confirmed via `git log
  3b46340..HEAD -- <those files>` returning empty — 16 quiet nights in a
  row now.
- Fresh container; built a scratch venv under `python3.13` (no `python3.11`
  available in this container) from `requirements.txt` — installed cleanly,
  no resolver conflicts. `python3 -m py_compile` on all six modules
  (including `auth.py`/`db.py`, compile-only, not opened/edited for
  content), `python3 evals/run_evals.py --dry-run` (7 fixtures loaded, no
  API calls), and `qa/smoke_test.py` (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as every recent night (no outbound DNS resolution in
  this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still "No entries yet") are unchanged — no confirmed
  repeated AI-output regression to act on tonight. The report staleness is
  the already-open "Nightly Evals GitHub Action has been failing" item; not
  re-raised.
- Ran my own hygiene grep sweep (bare `except:`, `eval`/`exec`/`pickle`/
  `subprocess`/`os.system`, hardcoded secrets, stray `print(` calls,
  `TODO`/`FIXME`/`XXX`/`HACK` markers, stale `otp_email.py` references)
  across `synergyai_app.py`/`agent.py`/`domain_packs.py`/`theme.py`/
  `qa/smoke_test.py`, an AST-based import scan against `requirements.txt`,
  and a couple of spot-checks not named in recent nights' entries (mutable
  default arguments, unguarded `.iloc[0]`-style indexing) — all came back
  clean: no stale `otp_email.py` references anywhere outside this log's own
  history, every third-party import resolves to an exact-match pin with no
  drift, and no new risky pattern found.
- Code is byte-for-byte unchanged since the last several independent full
  read-throughs (2026-12-13 domain-packs read, 2026-12-15 full
  read-through, 2026-12-17 sub-agent full read-through), so a repeat full
  line-by-line review was judged very low-yield again tonight — same call
  made on each of the last several nights.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-25

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `09fa618`
  (2026-12-24 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`, `requirements.txt`) is
  still unchanged since `3b46340` (2026-12-12), confirmed via `git log
  3b46340..HEAD -- <those files>` returning empty — 15 quiet nights in a
  row now.
- Fresh container; built a scratch venv (Python 3.13.18, no 3.11 available)
  from `requirements.txt` — installed cleanly, no resolver conflicts.
  `python3 -m py_compile` on all six modules (including `auth.py`/`db.py`,
  compile-only, not opened/edited for content), `python3 evals/run_evals.py
  --dry-run` (7 fixtures loaded, no API calls), and `qa/smoke_test.py`
  (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as every recent night (no outbound DNS resolution in
  this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still "No entries yet") are unchanged — no confirmed
  repeated AI-output regression to act on tonight. The report staleness is
  the already-open "Nightly Evals GitHub Action has been failing" item; not
  re-raised.
- Ran an independent hygiene grep sweep (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded secrets, stray `print(`
  calls, `TODO`/`FIXME`/`XXX`/`HACK` markers, stale `otp_email.py`
  references) across `synergyai_app.py`/`agent.py`/`domain_packs.py`/
  `theme.py`/`qa/smoke_test.py`, plus an AST-based import scan against
  `requirements.txt` — both came back clean: no stale `otp_email.py`
  references anywhere outside this log's own history, and every
  third-party import resolves to an exact-match pin, no drift.
- Code is byte-for-byte unchanged since the last several independent full
  read-throughs (2026-12-13 domain-packs read, 2026-12-15 full
  read-through, 2026-12-17 sub-agent full read-through), so a repeat full
  line-by-line review was judged very low-yield again tonight — same call
  made on each of the last several nights.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-24

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `ff3d61a`
  (2026-12-23 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`, `requirements.txt`) is
  still unchanged since `3b46340` (2026-12-12), confirmed via `git log
  3b46340..HEAD -- <those files>` returning empty — 14 quiet nights in a
  row now.
- Fresh container; built a scratch venv (Python 3.13.18, no 3.11 available)
  from `requirements.txt` — installed cleanly, no resolver conflicts.
  `python3 -m py_compile` on all six modules (including `auth.py`/`db.py`,
  compile-only, not opened/edited for content), `python3 evals/run_evals.py
  --dry-run` (7 fixtures loaded, no API calls), and `qa/smoke_test.py`
  (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as every recent night (no outbound DNS resolution in
  this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still "No entries yet") are unchanged — no confirmed
  repeated AI-output regression to act on tonight. The report staleness is
  the already-open "Nightly Evals GitHub Action has been failing" item; not
  re-raised.
- Ran an independent hygiene grep sweep (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded secrets, stray `print(`
  calls, `TODO`/`FIXME`/`XXX`/`HACK` markers, stale `otp_email.py`
  references) across `synergyai_app.py`/`agent.py`/`domain_packs.py`/
  `theme.py`/`qa/smoke_test.py`, plus an AST-based import scan against
  `requirements.txt` — both came back clean: no stale `otp_email.py`
  references anywhere outside this log's own history, and every
  third-party import resolves to an exact-match pin, no drift.
- Code is byte-for-byte unchanged since the last several independent full
  read-throughs (2026-12-13 domain-packs read, 2026-12-15 full
  read-through, 2026-12-17 sub-agent full read-through), so a repeat full
  line-by-line review was judged very low-yield again tonight — same call
  made on each of the last several nights. Did spot-check a couple of
  categories directly rather than relying only on that precedent (a
  duplicate-word/copy-typo grep and a hardcoded-secret-pattern grep); both
  came back clean, no new findings.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-23

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `9611f8b`
  (2026-12-22 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`, `requirements.txt`) is
  still unchanged since `3b46340` (2026-12-12), confirmed via `git log
  3b46340..HEAD -- <those files>` returning empty — 13 quiet nights in a
  row now.
- Fresh container; built a scratch venv under `python3.13` (no `python3.11`
  available in this container) from `requirements.txt` — installed cleanly,
  no resolver conflicts. `python3 -m py_compile` on all six modules
  (including `auth.py`/`db.py`, compile-only, not opened/edited for
  content), `python3 evals/run_evals.py --dry-run` (7 fixtures loaded, no
  API calls), and `qa/smoke_test.py` (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as every recent night (no outbound DNS resolution in
  this container, traced directly tonight to `_assert_public_url`'s DNS
  lookup failing) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still "No entries yet") are unchanged — no confirmed
  repeated AI-output regression to act on tonight. The report staleness
  itself is the already-open "Nightly Evals GitHub Action has been failing"
  item; not re-raised.
- Ran an independent hygiene grep sweep (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded secrets, stray `print(`
  calls, `TODO`/`FIXME`/`XXX`/`HACK` markers, stale `otp_email.py`
  references) across `synergyai_app.py`/`agent.py`/`domain_packs.py`/
  `theme.py`/`qa/smoke_test.py`, plus an AST-based import scan against
  `requirements.txt`, rather than relying on prior nights' findings — both
  came back clean: no stale `otp_email.py` references anywhere outside this
  log's own history, and every third-party import resolves to an
  exact-match pin, no drift.
- Code is byte-for-byte unchanged since the last several independent full
  read-throughs (2026-12-13 domain-packs read, 2026-12-15 full
  read-through, 2026-12-17 sub-agent full read-through), so a repeat full
  line-by-line review was judged very low-yield again tonight, the same
  call made on each of the last several nights.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-22

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `e201748`
  (2026-12-21 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`, `requirements.txt`) is
  still unchanged since `3b46340` (2026-12-12), confirmed via `git log
  3b46340..HEAD -- <those files>` returning empty — 10 quiet nights in a
  row now.
- Fresh container; built a scratch venv under `python3.13` (no `python3.11`
  available in this container) from `requirements.txt` — installed cleanly,
  no resolver conflicts. `python3 -m py_compile` on all six modules
  (including `auth.py`/`db.py`, compile-only, not opened/edited for
  content), `python3 evals/run_evals.py --dry-run` (7 fixtures loaded, no
  API calls), and `qa/smoke_test.py` (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as every recent night (no outbound DNS resolution in
  this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still "No entries yet") are unchanged — no confirmed
  repeated AI-output regression to act on tonight.
- Ran an independent hygiene grep sweep (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded secrets, stray `print(`
  calls, `TODO`/`FIXME`/`XXX`/`HACK` markers, stale `otp_email.py`
  references) across `synergyai_app.py`/`agent.py`/`domain_packs.py`/
  `theme.py`/`qa/smoke_test.py` and an AST-based import scan against
  `requirements.txt` tonight, rather than relying on prior nights' findings
  — both came back clean: no stale `otp_email.py` references anywhere
  outside this log's own history, and every third-party import resolves to
  an exact-match pin, no drift.
- Code is byte-for-byte unchanged since the last several independent full
  read-throughs (2026-12-13 domain-packs read, 2026-12-15 full
  read-through, 2026-12-17 sub-agent full read-through), so a repeat
  full line-by-line review was judged very low-yield again tonight, the
  same call made on each of the last several nights.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-21

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `7ef05f1`
  (2026-12-20 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`, `requirements.txt`) is
  still unchanged since `3b46340` (2026-12-12), confirmed via `git log
  3b46340..HEAD -- <those files>` returning empty.
- Fresh container; built a scratch venv under `python3.13` (no `python3.11`
  available in this container) from `requirements.txt` — installed cleanly,
  no resolver conflicts. `python3 -m py_compile` on all six modules
  (including `auth.py`/`db.py`, compile-only, not opened/edited for
  content), `python3 evals/run_evals.py --dry-run` (7 fixtures loaded, no
  API calls), and `qa/smoke_test.py` (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as the last several nights (no outbound DNS
  resolution in this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still "No entries yet") are unchanged — no confirmed
  repeated AI-output regression to act on tonight.
- Ran my own independent hygiene grep sweep (bare `except:`,
  `eval`/`exec`/`pickle`/`subprocess`/`os.system`, hardcoded secrets, stray
  `print(` calls, `TODO`/`FIXME`/`XXX`/`HACK` markers, stale
  `otp_email.py` references) and an AST-based import scan across
  `synergyai_app.py`/`agent.py`/`domain_packs.py`/`theme.py` against
  `requirements.txt` tonight, rather than relying on prior nights' findings
  — both came back clean, same as reported previously: every third-party
  import resolves to an exact-match pin, no drift.
- Since the code is byte-for-byte unchanged since the last several
  independent full read-throughs (2026-12-13 domain-packs read, 2026-12-15
  full read-through, 2026-12-17 sub-agent full read-through, and three more
  quiet nights confirming no drift since), a repeat full line-by-line
  review was judged very low-yield again tonight — same call made on each
  of the last several nights.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-20

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `1d2ca3d`
  (2026-12-19 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`) is unchanged since
  `3b46340` (2026-12-12), confirmed via `git log 3b46340..HEAD -- <those
  files>` returning empty.
- Fresh container; built a scratch venv under `python3.13` (no `python3.11`
  available in this container) from `requirements.txt` — installed cleanly,
  no resolver conflicts. `python3 -m py_compile` on all six modules
  (including `auth.py`/`db.py`, compile-only, not opened/edited for
  content), `python3 evals/run_evals.py --dry-run` (7 fixtures loaded, no
  API calls), and `qa/smoke_test.py` (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as the last several nights (no outbound DNS
  resolution in this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still no entries) are unchanged — no confirmed
  repeated AI-output regression to act on tonight. Checked the Nightly
  Evals GitHub Action directly via the GitHub API: still stuck at run #75
  (2026-10-15, `conclusion: failure`), no new runs since — same status as
  the already-tracked open item, no change.
- Code is byte-for-byte unchanged since the last several independent
  reviews (2026-12-13 domain-packs read, 2026-12-15 full read-through,
  2026-12-17 sub-agent full read-through), so a repeat full line-by-line
  review was judged very low-yield again tonight, same call made the last
  two nights. Ran the standard hygiene grep sweep (bare `except:`,
  `eval`/`exec`/`pickle`/`subprocess`/`os.system`, hardcoded secrets, stray
  `print(` calls, `TODO`/`FIXME`/`XXX`/`HACK` markers, stale
  `otp_email.py` references) across `synergyai_app.py`/`agent.py`/
  `domain_packs.py`/`theme.py`/`qa/smoke_test.py`: none found. An
  AST-based import scan across those same files plus a read-only pass over
  `auth.py`/`db.py` (reading only, not opened for editing) confirmed every
  third-party import across the whole codebase still resolves to an
  exact-match `requirements.txt` pin — no drift.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not edited
  tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-19

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `bed679d`
  (2026-12-18 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`) is unchanged since
  `3b46340` (2026-12-12), confirmed via `git log 3b46340..HEAD -- <those
  files>` returning empty.
- Fresh container; built a scratch venv under `python3.11` (available in
  this container, unlike a couple of recent nights) from
  `requirements.txt` — installed cleanly, no resolver conflicts. `python3
  -m py_compile` on all six modules (including `auth.py`/`db.py`,
  compile-only, not opened/edited for content), `python3
  evals/run_evals.py --dry-run` (7 fixtures loaded, no API calls), and
  `qa/smoke_test.py` (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as the last several nights (no outbound DNS
  resolution in this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still no entries) are unchanged — no confirmed
  repeated AI-output regression to act on tonight. Checked the Nightly
  Evals GitHub Action directly via the GitHub API: still stuck at run #75
  (2026-10-15, `conclusion: failure`), with no runs at all since then
  despite the workflow showing as `active` — same status as the
  already-tracked open item, no change.
- Code is byte-for-byte unchanged since the last several independent
  reviews (2026-12-13 domain-packs read, 2026-12-15 full read-through,
  2026-12-17 sub-agent full read-through), so a repeat full line-by-line
  review was judged very low-yield again tonight. Ran the standard
  hygiene grep sweep (bare `except:`, `eval`/`exec`/`pickle`/
  `subprocess`/`os.system`, hardcoded secrets, stray `print(` calls,
  `TODO`/`FIXME`/`XXX`/`HACK` markers, stale `otp_email.py` references)
  and an AST-based import scan across `synergyai_app.py`/`agent.py`/
  `domain_packs.py`/`theme.py`/`qa/smoke_test.py` against
  `requirements.txt` (every third-party import resolves to an exact-match
  pin, no drift) — both came back clean.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-18

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `22dcb1e`
  (2026-12-17 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`) is unchanged since
  `3b46340` (2026-12-12), confirmed via `git log 3b46340..HEAD -- <those
  files>` returning empty.
- Fresh container; built a scratch venv under `python3.13` (no `python3.11`
  available in this container) from `requirements.txt` — installed cleanly.
  `python3 -m py_compile` on all six modules (including `auth.py`/`db.py`,
  compile-only, not opened/edited for content), `python3
  evals/run_evals.py --dry-run` (7 fixtures loaded, no API calls), and
  `qa/smoke_test.py` (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as the last several nights (no outbound DNS
  resolution in this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still no entries) are unchanged — no confirmed
  repeated AI-output regression to act on tonight. Checked the Nightly
  Evals GitHub Action directly via the GitHub API: still stuck at run #75
  (2026-10-15, `conclusion: failure`), no new runs since — same status as
  the already-tracked open item, no change.
- Code is byte-for-byte unchanged since the last two independent full
  read-throughs (2026-12-15 and 2026-12-17), so a third full line-by-line
  review was judged very low-yield and not repeated tonight. Instead ran
  the standard hygiene grep sweep (bare `except:`, `eval`/`exec`/`pickle`/
  `subprocess`/`os.system`, hardcoded secrets, stray `print(` calls,
  `TODO`/`FIXME`/`XXX`/`HACK` markers, stale `otp_email.py` references)
  and an AST-based import scan across `synergyai_app.py`/`agent.py`/
  `domain_packs.py`/`theme.py`/`qa/smoke_test.py` against
  `requirements.txt` (every third-party import resolves to an exact-match
  pin, no drift) — both came back clean.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-17

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `e1f225a`
  (2026-12-16 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`) is unchanged since
  `3b46340` (2026-12-12), confirmed via `git log 3b46340..HEAD -- <those
  files>` returning empty.
- Fresh container; built a scratch venv under `python3.13` (no `python3.11`
  available in this container) from `requirements.txt` — installed cleanly,
  no resolver conflicts despite the version difference from the pin notes'
  stated Python 3.11 target. `python3 -m py_compile` on all six modules
  (including `auth.py`/`db.py`, compile-only, not opened/edited for
  content), `python3 evals/run_evals.py --dry-run` (7 fixtures loaded, no
  API calls), and `qa/smoke_test.py` (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as the last several nights (no outbound DNS
  resolution in this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still no entries) are unchanged — no confirmed
  repeated AI-output regression to act on tonight.
- It had been two nights since the last full independent read-through
  (2026-12-15), so rather than repeat only the lighter hygiene sweep again,
  delegated a fresh full read-through of `synergyai_app.py` (all ~3,514
  lines) and `requirements.txt` to a sub-agent with the full open-items
  list in context, specifically hunting for anything new and checking every
  candidate against that list before raising it. It found nothing new:
  every structurally-interesting thing it noticed (the 2,000-char silent
  truncation sites, the Change Impact Analyzer repository gap, the dead PM
  dropdown, the dashboard counter semantics) already matches an existing
  open item exactly. Hygiene grep sweep (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded secrets, stray `print(`,
  `TODO`/`FIXME`/`XXX`/`HACK`, stale `otp_email.py` references) and an
  AST-based import scan (all third-party imports resolve to an exact-match
  `requirements.txt` pin, no drift) both came back clean.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-16

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `145c18e`
  (2026-12-15 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`) is unchanged since
  `3b46340` (2026-12-13), confirmed via `git log 3b46340..HEAD -- <those
  files>` returning empty.
- Fresh container; built a scratch venv under `python3.11` from
  `requirements.txt` (installed cleanly, no resolver conflicts). `python3
  -m py_compile` on all six modules (including `auth.py`/`db.py`,
  compile-only, not opened/edited for content), `python3
  evals/run_evals.py --dry-run` (7 fixtures loaded, no API calls), and
  `qa/smoke_test.py` (84/85 passed) all came back clean.
- The one smoke-test failure, "allow public https URL," is the same
  DNS-sandbox artifact as the last several nights (no outbound DNS
  resolution in this container) — not a regression.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still no entries) are unchanged — no confirmed
  repeated AI-output regression to act on tonight. Checked the Nightly
  Evals GitHub Action directly via the GitHub API: still stuck at run #75
  (2026-10-15, `conclusion: failure`), no new runs since — same status as
  the already-tracked open item, no change.
- Did not repeat a full line-by-line read-through of `synergyai_app.py`
  tonight: the code is byte-for-byte identical to what got a fresh,
  independent full read two nights ago (2026-12-15), which itself followed
  the full review the domain-packs commit got on 2026-12-13. Re-reading
  unchanged code a third time was judged very low-yield, the same call
  made on 2026-12-14. Instead ran the lighter hygiene grep sweep (bare
  `except:`, `eval`/`exec`/`pickle`/`subprocess`/`os.system`, hardcoded
  secrets, debug `print(` calls, `TODO`/`FIXME`/`XXX`/`HACK` markers, stale
  `otp_email.py` references) across `synergyai_app.py`/`agent.py`/
  `theme.py`/`domain_packs.py`: none found. An AST-based import scan
  across the same files plus `qa/smoke_test.py` confirmed every
  third-party import still resolves to an exact-match pin in
  `requirements.txt` — no drift.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-15

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `5e46b1e`
  (2026-12-14 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`) is unchanged since
  `3b46340` (2026-12-13), confirmed via `git log 3b46340..HEAD -- <those
  files>` returning empty.
- Fresh container; built a scratch venv under `python3.11` from
  `requirements.txt` (installed cleanly, no resolver conflicts). `python3
  -m py_compile` on all six modules (including `auth.py`/`db.py`,
  compile-only, not opened/edited for content) and `python3
  evals/run_evals.py --dry-run` both passed clean (7 fixtures loaded, no
  API calls).
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC, all 7
  fixtures at/above threshold the last time the harness actually ran) and
  `evals/LEARNED.md` (still no entries) are unchanged — no confirmed
  repeated AI-output regression to act on tonight. The Nightly Evals
  GitHub Action remains the already-tracked open item (stuck failing since
  2026-08-19); not re-verified tonight since nothing about it has changed
  and it's not a nightly-routine fix.
- Did a fresh, independent full read-through of `synergyai_app.py` (3,514
  lines) and `requirements.txt` myself rather than relying on the last two
  nights' "already reviewed" notes, specifically to check for anything new.
  Found one new suggestion-only item (Change Impact Analyzer repository
  gap, added above). No new safe/mechanical fix found — everything else
  observed either duplicates an already-open item or is itself a judgment
  call, not a one-line patch.
- AST-based import scan across `synergyai_app.py`/`agent.py`/`theme.py`/
  `domain_packs.py` confirmed every third-party import still resolves to
  an exact-match pin in `requirements.txt` — no drift.
- Hygiene grep sweep (bare `except:`, `eval`/`exec`/`pickle`/`subprocess`/
  `os.system`, hardcoded secrets, debug flags, stray `print(` calls,
  `TODO`/`FIXME`/`XXX`/`HACK` markers, stale `otp_email.py` references):
  none found.
- Ran `qa/smoke_test.py`: 84/85 passed, same single failure as the last
  two nights ("allow public https URL") — a DNS-sandbox artifact of this
  container having no outbound DNS resolution, not a regression.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

One new item added to the Open items list tonight (Change Impact Analyzer
repository gap above); none resolved.

---

## 2026-12-14

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's `ff1ef78` (the
  2026-12-13 log-only commit). Code (`synergyai_app.py`, `agent.py`,
  `domain_packs.py`, `theme.py`, `auth.py`, `db.py`) is unchanged since
  `3b46340` (2026-12-13), which was already reviewed in full last night.
- Fresh container again; built a scratch venv under `python3.11` from
  `requirements.txt` (installed cleanly, no resolver conflicts).
  `python3 -m py_compile` on all six modules (including `auth.py`/`db.py`,
  compile-only, not opened/edited for content) and `python3
  evals/run_evals.py --dry-run` both passed clean (7 fixtures loaded, no
  API calls). An AST-based import scan across `synergyai_app.py`/
  `agent.py`/`theme.py`/`domain_packs.py`/`qa/smoke_test.py` confirmed
  every third-party import still resolves to an exact-match pin in
  `requirements.txt` — no drift.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still no entries) are unchanged — no confirmed
  repeated AI-output regression to act on tonight.
- Checked the Nightly Evals GitHub Action directly via the GitHub API:
  still stuck at run #75 (2026-10-15, `conclusion: failure`), same as
  already tracked in the open item — no change to its status.
- Ran the lighter hygiene grep sweep (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded secrets, debug flags, stray
  `print(` calls, `TODO`/`FIXME`/`XXX`/`HACK` markers, stale
  `otp_email.py` references) across `synergyai_app.py`/`agent.py`/
  `theme.py`/`domain_packs.py`: none found. Did not re-run a full forked
  end-to-end read-through tonight — the only code change since the last
  such pass (`3b46340`) was already read in full, line by line, last
  night, with nothing new found beyond the one open item already logged
  then, so repeating an identical pass over identical code was judged
  very low-yield, the same call made 2026-12-12.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-13

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: one substantive commit landed since last night's
  log-only commit (`01ee35c`) — `3b46340`, "Give the agent domain
  knowledge, so it reads documents like someone who knows the field,"
  made directly by Devarsh (co-authored with Claude Opus 5 in an
  interactive session), not by this nightly routine. It adds
  `domain_packs.py` (industry/agency domain-knowledge packs injected into
  every AI call's system prompt as clearly-labelled, non-authoritative
  background) and wires it into `synergyai_app.py`'s five API call
  wrappers, the gap-analysis schema/UI (a new `source` field splitting
  "Source content" from "Domain knowledge" findings), and a new per-
  project "Domain Knowledge" picker in the BA module. It also adds
  `qa/smoke_test.py`, an offline test suite (no API key needed).
- Reviewed the commit's diff and read `domain_packs.py` in full (790
  lines). The anti-fabrication design is explicit and layered: the
  injected block states it is reference knowledge and not evidence about
  the client, compliance points are phrased as "Confirm ..." rather than
  as findings, `pack_context_block` raises rather than silently
  truncating if a pack exceeds its character budget (so the compliance
  points, which sit last, can't be silently dropped), and an
  expert-verified pack that `extends` an ai-generated baseline is
  correctly downgraded to ai-generated as a whole. Did not touch
  `auth.py`/`db.py`/`AUTH_ENABLED`/`check_access()`, and the diff doesn't
  either.
- Fresh container again; built a scratch venv under `python3.11` (the
  container's default `python3` is 3.13) from `requirements.txt`, which
  installed cleanly with no resolver conflicts. `domain_packs.py` and
  `qa/smoke_test.py` add no new third-party imports (confirmed by an
  AST-based import scan), so no `requirements.txt` drift from tonight's
  commit. `python3 -m py_compile` on `synergyai_app.py`, `domain_packs.py`,
  `agent.py`, `theme.py`, and `qa/smoke_test.py`, plus `python3
  evals/run_evals.py --dry-run`, all passed clean (7 fixtures loaded, no
  API calls).
- Ran the new `qa/smoke_test.py` (uses a scratch temp DB, never touches a
  real one): 84 of 85 checks passed, including 16 new domain-pack checks
  ("every pack is well formed," "oversized pack raises not truncates,"
  "block carries anti-fabrication framing," "every api wrapper injects
  domain context," etc.) and all pre-existing persistence/agent/export
  checks. The one failure, "allow public https URL," is an environment
  artifact, not a real regression: confirmed directly that raw DNS
  resolution for `example.com` fails in this container
  (`socket.getaddrinfo` raises `gaierror: Name or service not known`, no
  network path for outbound DNS here), which is exactly what
  `_assert_public_url` would hit for *any* public hostname in this
  sandbox — the SSRF-blocking checks that don't require resolving a real
  public host all passed. Not evidence of a problem with the app or the
  new feature.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) and
  `evals/LEARNED.md` (still no entries) are unchanged — the Nightly Evals
  GitHub Action is still the open, disabled item it already was; no
  confirmed repeated AI-output regression to act on tonight.
- Reviewed the new dashboard/gap-analysis interaction for a UX gap (see
  new Open item added above) but found no other new issue worth flagging
  beyond that one — in particular, old saved `gap_analysis` results from
  before this feature (missing the new `source` key) render correctly
  via the UI's `q.get("source") != "Domain knowledge"` fallback, so
  there's no backward-compatibility break for existing projects.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or edited tonight.

One new item added to the Open items list tonight (dashboard gap-count
conflation above); none resolved.

---

## 2026-12-12

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's log-only commit
  (`c1345c6`). Code (`synergyai_app.py`, `agent.py`, `auth.py`, `db.py`,
  `theme.py`) is still unchanged since `b321a63` (2026-12-03) — now nine
  quiet nights running with no app changes.
- Fresh container again (no Python dependencies pre-installed); built a
  scratch venv under `python3.11` (matching the pin target — the
  container's default `python3` is 3.13) from `requirements.txt`, which
  installed cleanly with no resolver conflicts. `python3 -m py_compile` on
  all three non-auth modules and `python3 evals/run_evals.py --dry-run`
  both passed clean (7 fixtures loaded, no API calls). `pip list
  --format=freeze` plus an AST-based import scan of `synergyai_app.py`/
  `agent.py`/`theme.py` confirmed every third-party import still resolves
  to an exact-match pin in `requirements.txt` — no drift.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) shows all 7
  fixtures at or above threshold; `evals/LEARNED.md` still has no
  entries — no confirmed repeated AI-output regression to act on
  tonight.
- Checked the Nightly Evals GitHub Action directly via the GitHub API:
  still stuck at run #75 (2026-10-15, `conclusion: failure`), schedule
  trigger still disabled — no change to that open item's status.
- Read `theme.py` in full and grepped `synergyai_app.py`/`agent.py`/
  `theme.py` for bare `except:`, `eval`/`exec`/`pickle`/`subprocess`/
  `os.system`, hardcoded secret literals, debug flags, stray `print(`
  calls, `TODO`/`FIXME`/`XXX`/`HACK` markers, and stale `otp_email.py`
  references: none found. Spot-checked the `ANTHROPIC_API_KEY` lookup
  path (`st.secrets`/`os.environ` fallback, ~line 659-680) against the
  2026-08 malformed-secret history — unchanged and still correct. Did not
  re-run a full forked end-to-end read-through of `synergyai_app.py`/
  `agent.py` tonight: five consecutive such reviews (2026-12-07 through
  2026-12-11) against this same unchanged code already came back with
  nothing new, so another identical pass on identical code was judged
  very low-yield relative to its cost; the lighter checks above still ran
  in full.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-11

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's log-only commit
  (`25b463d`). Code (`synergyai_app.py`, `agent.py`, `auth.py`, `db.py`,
  `theme.py`) is still unchanged since `b321a63` (2026-12-03) — now eight
  quiet nights running with no app changes.
- Fresh container again (no Python dependencies pre-installed); built a
  scratch venv under `python3.11` (matching the pin target — the
  container's default `python3` is 3.13) from `requirements.txt`.
  `python3 -m py_compile` on all three non-auth modules and `python3
  evals/run_evals.py --dry-run` both passed clean (7 fixtures loaded, no
  API calls). `pip list --format=freeze` plus an AST-based import scan of
  `synergyai_app.py`/`agent.py`/`theme.py` confirmed every third-party
  import still resolves to an exact-match pin in `requirements.txt` — no
  drift.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) shows all 7
  fixtures at or above threshold; `evals/LEARNED.md` still has no
  entries — no confirmed repeated AI-output regression to act on
  tonight.
- Delegated a full end-to-end read-through of `synergyai_app.py` and
  `agent.py` (`theme.py` in full) to a forked sub-review, explicitly
  barred from opening `auth.py`/`db.py` and tasked with finding anything
  genuinely new, not already among the Open items above. It found
  nothing new: the `run_jobs()` `previous_output`-chaining gaps, the
  pre-`st.rerun()` message-loss sites (line numbers have simply shifted
  as the file grew), and the `PROJECT_STATUSES` duplication all mapped
  onto already-tracked items. It actively investigated one candidate
  that turned out not to be a bug: `extract_pptx_with_formatting`'s
  table-cell loop has no merged-cell dedup, unlike the docx extractor's —
  but a small test script against python-pptx's real behavior confirmed
  a spanned pptx table cell's `.text` comes back empty (`''`), not
  duplicated the way docx's identical-`Cell`-object merge behaves, so
  there's nothing to dedupe. Separately confirmed via `gh api` that the
  Nightly Evals GitHub Action remains exactly where the open item
  describes it: stuck at run #75 (2026-10-15, failure), schedule trigger
  deliberately disabled per the workflow file's own comment — no new
  evidence, no change to that item's status. Grepped for bare `except:`,
  `eval`/`exec`/`pickle`/`subprocess`/`os.system`, hardcoded secret
  literals, `TODO`/`FIXME`/`XXX`/`HACK` markers, and stale `otp_email.py`
  references: none found anywhere outside this log's own history.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or edited by this session or the sub-review fork.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-10

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's log-only commit
  (`e788e5a`). Code (`synergyai_app.py`, `agent.py`, `auth.py`, `db.py`,
  `theme.py`) is still unchanged since `b321a63` (2026-12-03) — now seven
  quiet nights running with no app changes.
- Fresh container again (no Python dependencies pre-installed); built a
  scratch venv under `python3.11` (matching the pin target — the
  container's default `python3` is 3.13) from `requirements.txt`.
  `python3 -m py_compile` on all five modules and `python3
  evals/run_evals.py --dry-run` both passed clean (7 fixtures loaded, no
  API calls). `pip list --format=freeze` plus a manual read of every
  import against `requirements.txt` confirmed every third-party import
  still resolves to an exact-match pin — no drift.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) shows all 7
  fixtures at or above threshold; `evals/LEARNED.md` still has no
  entries — no confirmed repeated AI-output regression to act on
  tonight.
- Did a full read-through of `agent.py` end to end and a targeted read of
  `synergyai_app.py` (export helpers, PDF/image extraction, and a grep
  sweep), explicitly avoiding `auth.py`/`db.py`, looking for anything
  genuinely new and safe to fix, not already among the Open items above.
  Specifically re-verified two candidates that read as suspicious in
  isolation and confirmed both are already correct: `extract_pdf_with_
  annotations`'s `if not unlocked:` check after `reader.decrypt("")`
  (pypdf's `decrypt()` returns a `PasswordType` enum, not a bool —
  `NOT_DECRYPTED` is falsy and correctly raises, `USER_PASSWORD`/
  `OWNER_PASSWORD` are truthy and correctly don't), and
  `build_docx_from_markdown`'s ragged-markdown-table handling (a body row
  with more or fewer cells than the header row is explicitly padded/
  trimmed by column index, not a crash risk). Everything else checked
  (`run_jobs()`'s `previous_output` assignments including `analyze_gaps`'s
  deliberate source-text passthrough, the Excel/CSV export helpers,
  `build_docx_table_from_df`'s empty-dataframe path) mapped onto existing
  Open items or was already correct. Grepped for bare `except:`, `eval`/
  `exec`/`pickle`/`subprocess`/`os.system`, hardcoded secret literals,
  `TODO`/`FIXME`/`XXX`/`HACK` markers, and stale `otp_email.py`
  references: none found anywhere outside this log's own history.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or edited tonight.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-09

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's log-only commit
  (`9d98d62`). Code (`synergyai_app.py`, `agent.py`, `auth.py`, `db.py`,
  `theme.py`) is still unchanged since `b321a63` (2026-12-03) — now six
  quiet nights running with no app changes.
- Fresh container again (no Python dependencies pre-installed); built a
  scratch venv under `python3.11` (matching the pin target — the
  container's default `python3` is 3.13) from `requirements.txt`.
  `python3 -m py_compile` on all five modules and `python3
  evals/run_evals.py --dry-run` both passed clean (7 fixtures loaded, no
  API calls). An AST-based import scan of `synergyai_app.py`/`agent.py`/
  `theme.py` plus `pip list --format=freeze` confirmed every third-party
  import resolves to an exact-match pin in `requirements.txt` — no drift.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) shows all 7
  fixtures at or above threshold; `evals/LEARNED.md` still has no
  entries — no confirmed repeated AI-output regression to act on
  tonight.
- Delegated a full end-to-end read-through of `synergyai_app.py` and
  `agent.py` (`theme.py` skimmed) to a forked sub-review, explicitly
  barred from opening `auth.py`/`db.py` and tasked with finding anything
  genuinely new, not already among the Open items above. It looked hard
  for a zero-judgment-call safe fix (index-keyed delete buttons, PDF
  `decrypt()` truthiness, RTM matching edge cases, chat-history trimming,
  the Project Manager placeholder's unkeyed selectbox, form-key
  collisions) and found none — every candidate was either correct on
  inspection or needs a judgment call. It found no new item for the Open
  list either: candidates it checked (CSV-injection export sites, the
  three pre-`st.rerun()` message-loss sites, `previous_output`-chaining
  gaps across every `agent.py` job type, the RTM's silent-drop of
  unmatched test cases, `PROJECT_STATUSES` duplication) all mapped onto
  existing entries. Grepped for bare `except:`, `eval`/`exec`/`pickle`/
  `subprocess`/`os.system`, hardcoded secret literals, `TODO`/`FIXME`/
  `XXX`/`HACK` markers, and stale `otp_email.py` references: none found
  anywhere outside this log's own history.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or edited by this session or the sub-review fork.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-08

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's log-only commit
  (`09baee8`). Code (`synergyai_app.py`, `agent.py`, `auth.py`, `db.py`,
  `theme.py`) is still unchanged since `b321a63` (2026-12-03) — now five
  quiet nights running with no app changes.
- Fresh container again (no Python dependencies pre-installed); built a
  scratch venv under `python3.11` (matching the pin target — the
  container's default `python3` is 3.13) from `requirements.txt`.
  `python3 -m py_compile` on all five modules and `python3
  evals/run_evals.py --dry-run` both passed clean (7 fixtures loaded, no
  API calls). `pip list --format=freeze` confirmed every installed
  version is an exact pin match for `requirements.txt`; an AST-based
  import scan of `synergyai_app.py` (plus a check that `agent.py`/
  `theme.py` have zero imports) confirmed every third-party import
  resolves to a pin — no drift.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) shows all 7
  fixtures at or above threshold; `evals/LEARNED.md` still has no
  entries — no confirmed repeated AI-output regression to act on
  tonight.
- Delegated a full end-to-end read-through of `synergyai_app.py` and
  `agent.py` (`theme.py` skimmed) to a forked sub-review, explicitly
  barred from opening `auth.py`/`db.py` and tasked with finding anything
  genuinely new, not already among the Open items above. It found
  nothing new: the `run_jobs()` `previous_output`-chaining gaps, the
  `PROJECT_STATUSES` dead-code duplicate, the truncation-without-notice
  sites, and the zip-bomb/SSRF guard locations it checked all matched
  already-tracked items exactly. Grepped for bare `except:`, `eval`/
  `exec`/`pickle`/`subprocess`/`os.system`, hardcoded secret literals,
  `TODO`/`FIXME`/`XXX`/`HACK` markers, and stale `otp_email.py`
  references: none found anywhere outside this log's own history.
- Did not re-check the Nightly Evals GitHub Action tonight (no new
  evidence expected since last night's confirmation it remains stuck at
  run #75 with the schedule trigger deliberately disabled); no change to
  that open item's status either way.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or edited by this session or the sub-review fork.

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-07

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's log-only commit
  (`21723ee`). Code (`synergyai_app.py`, `agent.py`, `auth.py`, `db.py`,
  `theme.py`) is still unchanged since `b321a63` (2026-12-03) — now four
  quiet nights running with no app changes.
- Fresh container again (no Python dependencies pre-installed); built a
  scratch venv under `python3.11` (matching the pin target) from
  `requirements.txt`. `python3 -m py_compile` on all five modules and
  `python3 evals/run_evals.py --dry-run` both passed clean (7 fixtures
  loaded, no API calls). `pip list --format=freeze` plus an AST-based
  import scan of `synergyai_app.py`/`agent.py`/`theme.py` confirmed every
  third-party import resolves to an exact-match pin in `requirements.txt`
  — no drift.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) shows all 7
  fixtures at or above threshold; `evals/LEARNED.md` still has no entries
  — no confirmed repeated AI-output regression to act on tonight.
- Checked the Nightly Evals GitHub Action directly via the GitHub API:
  still stuck at run #75 (2026-10-15, `conclusion: failure`); confirmed by
  reading `.github/workflows/nightly_evals.yml` directly that the
  `schedule:` trigger remains deliberately disabled (`workflow_dispatch`
  only, with a comment explaining why) per the 2026-10-15 decision. No
  change to that open item's status.
- Delegated a full end-to-end read-through of `synergyai_app.py` and
  `agent.py` (`theme.py` skimmed) to a forked sub-review, barred from
  opening `auth.py`/`db.py`, tasked with finding anything genuinely new.
  It found one new item (see Open items above): three more `run_jobs()`
  call sites share the already-open `previous_output`-chaining gap.
  Everything else it noticed — the 2000-char silent prefills,
  `clear_on_submit=True`, CSV-injection export sites, markdown-echoed
  filenames/change-request text, pre-`st.rerun()` message loss,
  `generate_*` empty-vs-failure silence, `PROJECT_STATUSES` dead code, the
  SSRF guard's two unblocked IANA ranges, missing success toasts on
  several panels — already mapped to an existing Open item. It also
  looked specifically for any zero-judgment-call safe fix (a clear bug
  fixable in a few lines with no UX/product ambiguity) and found none.
  Grepped for bare `except:`, `eval`/`exec`/`pickle`/`subprocess`/
  `os.system`, hardcoded secret literals, `TODO`/`FIXME`/`XXX`/`HACK`
  markers, and stale `otp_email.py` references: none found anywhere
  outside this log's own history.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited by this session or the sub-review fork.

One new item added to the Open items list tonight (see above); none
resolved.

---

## 2026-12-06

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's log-only commit
  (`f4910b2`). Code (`synergyai_app.py`, `agent.py`, `auth.py`, `db.py`,
  `theme.py`) is still unchanged since `b321a63` (2026-12-03) — now three
  quiet nights running with no app changes.
- Fresh container again (no Python dependencies pre-installed); built a
  scratch venv under `python3.11` (matching the pin target — the
  container's default `python3` is 3.13) from `requirements.txt`.
  `python3 -m py_compile` on all five modules and `python3
  evals/run_evals.py --dry-run` both passed clean (7 fixtures loaded, no
  API calls). `pip list --format=freeze` confirmed every installed
  version is an exact pin match for `requirements.txt` — no drift.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) shows all 7
  fixtures at or above threshold; `evals/LEARNED.md` still has no
  entries — no confirmed repeated AI-output regression to act on
  tonight.
- Checked the Nightly Evals GitHub Action directly via the GitHub API:
  still stuck at run #75 (2026-10-15, `conclusion: failure`), nothing
  since — consistent with the schedule trigger remaining disabled per
  the 2026-10-15 decision. No change to that open item's status.
- Delegated a full end-to-end read-through of `synergyai_app.py` and
  `agent.py` (`theme.py` skimmed) to a forked sub-review, explicitly
  barred from opening `auth.py`/`db.py` and tasked with finding anything
  genuinely new, not already among the ~40 Open items above. It found
  nothing new: every pattern it noticed (the 2000-char silent
  truncations, CSV-injection export sites, markdown-echo of user-typed/
  filename/title text, the pre-`st.rerun()` message losses,
  `clear_on_submit=True` discarding the description field, the
  `generate_*` empty-result silences, `agent.py`'s `PROJECT_STATUSES`
  dead-code duplicate, the SSRF guard's two unblocked IANA ranges, the
  job-chaining `previous_output` gaps, and the multi-tool-use chat reply
  overwrite) already maps to an existing item. It specifically checked
  the chat-flow/project-switch rerun paths for a new instance of the
  pre-`st.rerun()` message-loss bug and confirmed the chat path is safe
  (the message is appended to `chat_history` session state before the
  rerun and re-rendered from there, not a new case). Grepped for bare
  `except:`, `eval`/`exec`/`pickle`/`subprocess`/`os.system`, hardcoded
  secret literals, `TODO`/`FIXME`/`XXX`/`HACK` markers, and stale
  `otp_email.py` references: none found, in both this session and the
  fork.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or edited by this session or the sub-review fork (the fork
  confirmed it never opened `auth.py`/`db.py`).

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-05

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Pulled latest main: no new commits since last night's log-only commit
  (`7f209c3`). Code (`synergyai_app.py`, `agent.py`, `auth.py`, `db.py`,
  `theme.py`) is unchanged since `b321a63` (2026-12-03) — now two quiet
  nights running with no app changes.
- Fresh container again (no Python dependencies pre-installed); built a
  scratch venv from `requirements.txt`. `python3 -m py_compile` on all five
  modules and `python3 evals/run_evals.py --dry-run` both passed clean (7
  fixtures loaded, no API calls). `pip list --format=freeze` confirmed
  every installed version is an exact pin match for `requirements.txt` —
  no drift. An AST-based import scan (done as part of tonight's review,
  see below) also resolved every third-party import to a pin.
- `evals/latest_report.md` (still dated 2026-12-03 02:07 UTC) shows all 7
  fixtures at or above threshold; `evals/LEARNED.md` still has no entries
  — no confirmed repeated AI-output regression to act on tonight.
- Checked the Nightly Evals GitHub Action directly via the GitHub API:
  still stuck at run #75 (2026-10-15, `conclusion: failure`), nothing
  since — consistent with the schedule trigger remaining disabled per the
  2026-10-15 decision. No change to that open item's status.
- Delegated a full end-to-end read-through of `synergyai_app.py` and
  `agent.py` (`theme.py` skimmed), plus a fresh `requirements.txt`-vs-
  imports check, to a forked sub-review — explicitly barred from opening
  `auth.py`/`db.py` and tasked with finding anything genuinely new, not
  already among the ~40 Open items above. It found nothing new: every
  pattern it noticed (chaining gaps in `run_jobs`, the `PROJECT_STATUSES`
  dead-code duplicate, the `generate_document` `""`/`None` ambiguity, the
  markdown-escaping sites, CSV/Excel-injection call sites, pre-`st.rerun()`
  message loss, the SSRF guard's two unblocked IANA ranges, etc.) already
  maps to an existing item. Grepped for bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded secret literals, `TODO`/
  `FIXME`/`XXX`/`HACK` markers, and stale `otp_email.py` references: none
  found.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited by this session or the sub-review fork (the fork confirmed it
  never opened `auth.py`/`db.py`).

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-04

**Committed**

Nothing committed to app code tonight — only this log entry.

**Worth knowing**

- Confirmed no code has changed since last night's run: `git diff
  b321a63..HEAD --stat` before tonight's entry showed only
  `MAINTENANCE_LOG.md` touched.
- Fresh container again (no Python dependencies pre-installed); built a
  scratch venv from `requirements.txt` and ran `python3 -m py_compile` on
  all five modules (`synergyai_app.py`, `agent.py`, `auth.py`, `db.py`,
  `theme.py`) and `python3 evals/run_evals.py --dry-run` — both passed
  clean (7 fixtures loaded, no API calls). An AST-based import scan of
  `synergyai_app.py`, `agent.py`, and `theme.py` found every third-party
  import (`anthropic`, `streamlit`, `pandas`, `requests`, `bs4`, `docx`,
  `pptx`, `PIL`, `openpyxl`, `pypdf`) resolving to a pin in
  `requirements.txt` — no drift. Grepped for stale `otp_email.py`
  references repo-wide (outside this log's own history): none.
- `evals/latest_report.md` (2026-12-03 02:07 UTC) shows all 7 fixtures at
  or above threshold; `evals/LEARNED.md` still has no entries — no
  confirmed repeated AI-output regression to act on.
- Checked the Nightly Evals GitHub Action directly via the GitHub API:
  still stuck at run #75 (2026-10-15, `conclusion: failure`), nothing
  since — the `schedule` trigger is still disabled per the 2026-10-15
  decision. No change to that open item's status.
- Delegated a full end-to-end read-through of `synergyai_app.py` and
  `agent.py` (`theme.py` skimmed) to a forked sub-review, specifically
  tasked with finding anything genuinely new — not already among the
  ~40 Open items above — and explicitly barred from opening
  `auth.py`/`db.py`. It confirmed every pattern it noticed (the 2000-char
  context pre-fills, the `clear_on_submit=True` form, the three
  pre-`st.rerun()` success messages, the markdown-escaping sites, the
  CSV-injection call sites, `generate_document`'s `""`/`None` ambiguity,
  `agent.py`'s chaining gaps) already maps to an existing Open item.
  Grepped for bare `except:`, `eval`/`exec`/`pickle`/`subprocess`/
  `os.system`, and hardcoded secret literals: none found. One
  sub-observation worth keeping in mind next time the 2026-11-19 job-
  chaining item is actually decided (not a new item, not fixed tonight):
  for a table-shaped document type (Data Dictionary / As-Is-To-Be),
  `run_jobs`'s `generate_document` branch sets `previous_output` to the
  Python dict-repr of each row (`"{'field_name': 'foo', ...}"`) rather
  than readable text — functional, but ugly input for a chained AI call,
  the same "what text should chain forward" question that item already
  raises for the glossary/prioritization branches.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or edited by this session or the sub-review fork (the fork
  confirmed it never opened `auth.py`/`db.py`).

No new items added to the Open items list tonight; none resolved.

---

## 2026-12-03

**Committed**

Nothing committed to app code tonight — only this log entry (removing one
resolved open item and correcting a now-dangling cross-reference in another).

**Worth knowing**

- Pulled nine commits since last night's log entry, all from a direct
  interactive session Devarsh ran himself with Claude Opus 5 earlier tonight
  (Dec 2 evening, commits `9bcc38d` through `b321a63`) — not this routine.
  Confirmed via `git log --follow` on `db.py`/`auth.py` that both touches
  there (`7a25189` adding a `projects`/`prefs` schema to `db.py`, and
  `2047779`'s one-line `auth.py` copy fix) were made directly by Devarsh, not
  by this routine — this routine itself still has not opened either file.
- **Closed the open item** "User Stories table shows raw dict keys instead
  of Title Case headers, unlike every other generated table" (raised
  2026-08-28), removed from the list above. Verified directly: commit
  `bfab9ef` added `STORY_COLUMN_LABELS` (`synergyai_app.py` line 51),
  renders the story table with friendly headers, and maps back to the
  schema keys before `generate_test_cases` reads `edited_df` — exactly the
  separate-display-copy fix the item called for. Also corrected the
  "Edits made in the Story / Test Case `st.data_editor` tables are never
  written back" item's cross-reference to this now-removed item, since it
  named it by title.
- Eval harness news, not acted on by this routine: `evals/latest_report.md`
  and `evals/runs.jsonl` are no longer stale. Devarsh ran `run_evals.py`
  against a real `ANTHROPIC_API_KEY` for the first time ever tonight
  (commit `95893ae`), found two real `process_meeting` defects (an invented
  due date inferred from the *next* meeting's date, and a throwaway aside
  promoted into a fabricated action item), fixed the prompt, and re-ran to
  confirm both resolved (4.5→5.0 and 4.25→4.75). `evals/LEARNED.md` is still
  empty — correctly so, since `LEARNED.md` only gets an entry after 3
  consecutive bad nights for the same (function, fixture) pair, and this was
  a first-ever run, not a repeat pattern. No open LEARNED.md entry existed
  for this routine to act on tonight. The underlying GitHub Action item
  ("Nightly Evals... has been failing") is unaffected by this and remains
  open/unresolved — the `schedule` trigger is still disabled
  (`workflow_dispatch` only, confirmed via the GitHub API: most recent run
  is still #75, 2026-10-15), this was a local run against Devarsh's own key,
  not the CI job. Worth a one-line addendum next time that item is touched:
  the "signal has been dark" framing from 2026-08-29 no longer describes
  tonight's reality — the eval loop demonstrably works and just found and
  fixed two real bugs — the gap is specifically that CI still can't run it,
  not that the harness itself is broken.
- Ran this routine's own checks against a fresh venv built from
  `requirements.txt` (no pre-installed deps in this container):
  `py_compile` on all five app modules and `evals/run_evals.py --dry-run`
  both passed clean (7 fixtures, no API calls). `pip list --format=freeze`
  confirmed every installed version is an exact pin match. An AST-based
  import scan of `synergyai_app.py`, `agent.py`, `theme.py`, and `auth.py`
  found every third-party import resolving to a pinned package — no
  requirements.txt drift. Grepped for bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded secret literals, and
  `TODO`/`FIXME`/`XXX`/`HACK` markers across `synergyai_app.py`, `agent.py`,
  `theme.py`: none found. No stale `otp_email.py` references anywhere.
- Delegated a full read-through of `synergyai_app.py`/`agent.py` (skimming
  `theme.py`) to a forked sub-review, cross-checked against the entire Open
  items list and against tonight's nine pulled commits, specifically to
  check whether any of those commits incidentally resolved an open item.
  It confirmed the Stories-table item above (the only one resolved) and
  found no new safe-fix candidate and nothing new worth flagging — every
  pattern it noticed either matched an existing open item or was already
  Devarsh's own already-tested work. One sub-finding not worth a new
  tracked item on its own: `agent.py`'s `build_rtm` is now reachable via
  ScopeBot (commit `9bcc38d`), so the already-open "'Build/Refresh RTM'
  unconditionally overwrites `rtm_rows` with no confirmation" item now has
  a second trigger path (chat, not just the sidebar button) — worth
  mentioning whenever that item is actually decided, not a reason to open
  a new one.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited by this session or the sub-review fork (the fork explicitly
  confirmed it never opened `auth.py`/`db.py` — the only `db.py`-related
  text it saw was quoted `git show`/grep output, not the file itself).

No new items added to the Open items list tonight; one closed (see above).

## 2026-12-02

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py`, `agent.py`, `auth.py`, `db.py`, and
  `theme.py` are unchanged since `d32df9f` (2026-11-19) — now thirteen
  consecutive quiet nights; confirmed with `git diff d32df9f..HEAD --stat`,
  which shows only `MAINTENANCE_LOG.md` touched by the thirteen intervening
  commits.
- Fresh container again (no Python dependencies pre-installed); installed
  `requirements.txt` into a scratch venv and ran both `python3 -m py_compile
  synergyai_app.py agent.py auth.py db.py theme.py` and `python3
  evals/run_evals.py --dry-run` against the real pinned packages — both
  passed clean (7 fixtures loaded), no API calls made. Verified with `pip
  list --format=freeze` that every installed package version is an exact
  match for its `requirements.txt` pin (no resolver substitutions).
- Ran a fresh AST import scan over `synergyai_app.py`, `agent.py`, `theme.py`,
  `auth.py`, and `db.py` against `requirements.txt`: every third-party
  import resolves to a pinned package; the rest are local modules or stdlib
  — no drift.
- Grepped `synergyai_app.py`, `agent.py`, and `theme.py` for common bug
  shapes not already named in any open item (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded `API_KEY = "..."`/`SECRET =
  "..."`/`PASSWORD = "..."` literals, `TODO`/`FIXME`/`XXX`/`HACK` markers):
  none found. Grepped the whole repo for stale `otp_email.py` references:
  none found outside this log's own history of making that same check.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly via the GitHub API: the
  most recent run is still #75 (2026-10-15, `conclusion: failure`), with
  nothing since — consistent with the schedule trigger remaining disabled
  per the 2026-10-15 decision. No change to the already-open item's status.
- Tonight's full code review was delegated to a forked sub-review (an
  independent end-to-end read of `synergyai_app.py` and `agent.py`,
  `theme.py` skimmed, and `requirements.txt`, explicitly cross-checked
  against every entry in the Open items list), to keep the large read out
  of this session's own context. It surfaced two findings genuinely new
  to the log — both added to the Open items list above rather than fixed:
  ScopeBot's chat reply being silently overwritten (not combined) when the
  model emits multiple tool-use blocks in one turn, and an unreferenced
  dead-code copy of `PROJECT_STATUSES` in `agent.py`. Neither fit tonight's
  "safe, narrowly-scoped, no judgment call" bar: the first needs a UX
  decision (and the same live-API verification the existing ScopeBot items
  are waiting on) and the second, while a zero-risk one-line removal,
  doesn't fit any of the five fix categories the routine is scoped to, so
  it's flagged rather than swept out unilaterally. Every other pattern it
  noticed matched an already-open item.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited by this session or the sub-review (the sub-review explicitly
  confirmed it never opened `auth.py`/`db.py`, and only grepped other
  files' comments that mention the string "auth.py" in prose).

Two new items added to the Open items list tonight (see above): ScopeBot's
reply-overwriting-on-multiple-tool-calls bug, and the unreferenced
`agent.py` `PROJECT_STATUSES` dead code.

---

## 2026-12-01

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py`, `agent.py`, `auth.py`, `db.py`, and
  `theme.py` are unchanged since `d32df9f` (2026-11-19) — now twelve
  consecutive quiet nights; confirmed with `git diff d32df9f..HEAD --stat`,
  which shows only `MAINTENANCE_LOG.md` touched by the twelve intervening
  commits.
- Fresh container again (no Python dependencies pre-installed); installed
  `requirements.txt` into a scratch venv and ran both `python3 -m py_compile
  synergyai_app.py agent.py theme.py` and `python3 evals/run_evals.py
  --dry-run` against the real pinned packages — both passed clean (7
  fixtures loaded), no API calls made.
- Independently ran an AST import scan over `synergyai_app.py`, `agent.py`,
  and `theme.py` against `requirements.txt`: every third-party import
  (`PIL`/Pillow, `anthropic`, `bs4`/beautifulsoup4, `docx`/python-docx,
  `openpyxl`, `pandas`, `pptx`/python-pptx, `pypdf`, `requests`, `streamlit`)
  resolves to a pinned package; everything else is stdlib or a local module.
  No drift.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report.
- Re-checked the Nightly Evals GitHub Action directly via the GitHub API:
  the workflow itself shows `state: active`, but the most recent run is
  still #75 (2026-10-15, `conclusion: failure`), with nothing newer — no
  change to the already-open item's status.
- Tonight's full code review was delegated to a forked sub-review again (an
  independent end-to-end read of `synergyai_app.py`, `agent.py`, `theme.py`,
  and `requirements.txt`, explicitly cross-checked against every entry in
  the Open items list), to keep the large read out of this session's own
  context. It found nothing new: every pattern it noticed maps to an
  already-open item. Checked and clean: bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded `API_KEY`/`SECRET`/`PASSWORD`
  literals, `TODO`/`FIXME`/`XXX`/`HACK` markers, and stale `otp_email.py`
  references.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited by this session or the sub-review (the sub-review explicitly
  confirmed it did not open `auth.py`/`db.py` at all).

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-30

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py`, `agent.py`, `auth.py`, `db.py`, and
  `theme.py` are unchanged since `d32df9f` (2026-11-19) — now eleven
  consecutive quiet nights; confirmed with `git diff d32df9f..HEAD --stat`,
  which shows only `MAINTENANCE_LOG.md` touched by the eleven intervening
  commits.
- Fresh container again (no Python dependencies pre-installed); installed
  `requirements.txt` into a scratch venv and ran both `python3 -m py_compile
  synergyai_app.py agent.py auth.py db.py theme.py` and `python3
  evals/run_evals.py --dry-run` against the real pinned packages — both
  passed clean (7 fixtures loaded), no API calls made. Verified with `pip
  list --format=freeze` that every installed package version is an exact
  match for its `requirements.txt` pin (no resolver substitutions).
- Ran a fresh AST import scan over `synergyai_app.py`, `agent.py`, `theme.py`,
  `auth.py`, and `db.py` against `requirements.txt`: every third-party
  import resolves to a pinned package; the rest are local modules or stdlib
  — no drift.
- Grepped `synergyai_app.py`, `agent.py`, and `theme.py` for common bug
  shapes not already named in any open item (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded `API_KEY = "..."`/`SECRET =
  "..."`/`PASSWORD = "..."` literals, `TODO`/`FIXME`/`XXX`/`HACK` markers):
  none found.
- Grepped the whole repo for stale `otp_email.py` references: none found
  outside this log's own history of making that same check.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report, unaffected by tonight's checks.
- Checked the Nightly Evals GitHub Action directly via the GitHub API: the
  most recent run is still #75 (2026-10-15, `conclusion: failure`), with
  nothing since — consistent with the `schedule` trigger remaining disabled
  per the 2026-10-15 decision. No change to the already-open item's status.
- Given eleven consecutive nights of unchanged code and ten prior independent
  thorough reviews turning up nothing new, tonight's review was again
  delegated to a forked sub-review (a fresh, independent end-to-end read of
  `synergyai_app.py`, `agent.py`, `theme.py`, and `requirements.txt`,
  explicitly cross-checked against every entry in the Open items list) rather
  than done as a direct read in this session, to keep the large read out of
  this session's own context. It confirmed every pattern it noticed matches
  an entry already tracked above and surfaced one additional low-severity
  observation it judged not worth a new top-level entry, logged here for the
  record rather than silently dropped: ScopeBot's `update_project_field` tool
  handler (`synergyai_app.py` ~line 3021-3032) writes the AI-supplied `value`
  straight into `proj["description"]` or `proj["client"]` with no length cap,
  unlike every UI widget that writes to those same two fields (both capped
  at `max_chars=MAX_CHARS`). This is a distinct entry point into the same
  "no `max_chars`" tradeoff already open from 2026-10-14 (that item covers
  direct user typing, not an AI-tool-call path) and the `client` half
  additionally overlaps the 2026-10-07 "client field never read anywhere"
  item — practical impact is low (`client` is unused downstream regardless;
  every reader of `description` truncates its own copy to `MAX_CHARS` before
  any AI call, so the only real effect is unbounded session-state memory,
  not a prompt-size or correctness issue) — so not added as a fresh Open
  item, just folded into the existing 2026-10-14 tradeoff's scope for
  whoever eventually decides it.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  edited by this session (note: `auth.py` was opened for the `py_compile`
  check above only — a syntax check, not a read-or-edit review of its
  contents or logic).

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above (the `update_project_field` observation above
is folded into the existing 2026-10-14 item's scope rather than logged as a
separate one).

---

## 2026-11-29

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py`, `agent.py`, `auth.py`, `db.py`, and
  `theme.py` are unchanged since `d32df9f` (2026-11-19) — now ten consecutive
  quiet nights; confirmed with `git diff d32df9f..HEAD --stat`, which shows
  only `MAINTENANCE_LOG.md` touched by the ten intervening commits.
- Fresh container again (no Python dependencies pre-installed); installed
  `requirements.txt` into a scratch venv and ran both `python3 -m py_compile
  synergyai_app.py agent.py auth.py db.py theme.py` and `python3
  evals/run_evals.py --dry-run` against the real pinned packages — both
  passed clean (7 fixtures loaded), no API calls made. Verified with `pip
  list --format=freeze` that every installed package version is an exact
  match for its `requirements.txt` pin (no resolver substitutions).
- Ran a fresh AST import scan over `synergyai_app.py`, `agent.py`, and
  `theme.py` against `requirements.txt`: every third-party import resolves to
  a pinned package; the rest are local modules or stdlib — no drift.
- Grepped `synergyai_app.py`, `agent.py`, and `theme.py` for common bug
  shapes not already named in any open item (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded `API_KEY = "..."`/`SECRET =
  "..."` literals, `TODO`/`FIXME`/`XXX`/`HACK` markers): none found.
- Grepped the whole repo for stale `otp_email.py` references: none found
  outside this log's own history of making that same check.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report, unaffected by tonight's checks.
- Checked the Nightly Evals GitHub Action directly via the GitHub API: the
  most recent run is still #75 (2026-10-15, `conclusion: failure`), with
  nothing since — consistent with the `schedule` trigger remaining disabled
  per the 2026-10-15 decision. No change to the already-open item's status.
- Given ten consecutive nights of unchanged code and nine prior independent
  thorough reviews turning up nothing new, tonight's review was delegated to
  a forked sub-review (a fresh, independent end-to-end read of
  `synergyai_app.py`, `agent.py`, `theme.py`, and `requirements.txt`,
  explicitly cross-checked against every entry in the Open items list) rather
  than done as a direct read in this session, to keep the large read out of
  this session's own context — same substance as previous nights' direct
  reads, just delegated to a subagent sharing this session's context. It
  confirmed every pattern it noticed (the `previous_output` chaining gaps in
  `run_jobs`, `generate_document`'s empty-string case, the 2000-char silent
  truncations, pre-`st.rerun()` success messages, the markdown-escaping gaps,
  the SSRF/binary-fallback/decompression items, the dashboard counter
  semantics, `pm_module`'s dead dropdown) matches an entry already tracked
  above, and surfaced nothing new.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  edited by this session (note: `auth.py` was opened for the `py_compile`
  check above only — a syntax check, not a read-or-edit review of its
  contents or logic).

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-28

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py`, `agent.py`, `auth.py`, `db.py`, and
  `theme.py` are unchanged since `d32df9f` (2026-11-19); confirmed with `git
  diff d32df9f..HEAD --stat`, which shows only `MAINTENANCE_LOG.md` touched by
  the nine intervening commits.
- Fresh container again (no Python dependencies pre-installed); installed
  `requirements.txt` into a scratch venv and ran both `python3 -m py_compile
  synergyai_app.py agent.py auth.py db.py theme.py` and `python3
  evals/run_evals.py --dry-run` against the real pinned packages — both
  passed clean (7 fixtures loaded), no API calls made. Verified with `pip
  list --format=freeze` that every installed package version is an exact
  match for its `requirements.txt` pin (no resolver substitutions).
- Ran a fresh AST import scan over `synergyai_app.py`, `agent.py`, `theme.py`,
  `auth.py`, and `db.py` against `requirements.txt`: every third-party
  import resolves to a pinned package; the rest are local modules or stdlib
  — no drift.
- Grepped `synergyai_app.py`, `agent.py`, and `theme.py` for common bug
  shapes not already named in any open item (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded `API_KEY = "..."` literals,
  `TODO`/`FIXME`/`XXX`/`HACK` markers): none found.
- Grepped the whole repo for stale `otp_email.py` references: none found
  outside this log's own history of making that same check.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report, unaffected by tonight's checks.
- Checked the Nightly Evals GitHub Action directly via the GitHub API rather
  than just rereading the workflow file: the most recent run is still #75
  (2026-10-15, `conclusion: failure`), with nothing since — consistent with
  the `schedule` trigger having been removed that same day at Devarsh's
  request (per the workflow file's own comment) and with every dated entry
  since. No change to the already-open item's status.
- Given this is the ninth consecutive night with no code change, and the
  file was freshly read end-to-end just one night ago (see 2026-11-27 below),
  tonight relied on the mechanical checks above plus the standard hygiene
  greps rather than repeating a full line-by-line reread of byte-identical
  content.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  edited by this session (note: `auth.py` was opened for the `py_compile`
  check above only — a syntax check, not a read-or-edit review of its
  contents or logic).

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-27

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py`, `agent.py`, `auth.py`, `db.py`, and
  `theme.py` are unchanged since `d32df9f` (2026-11-19); no new commits had
  landed on `main` between last night's routine and tonight's (the seven
  nights in between were log-only, same as tonight's).
- Fresh container again (no Python dependencies pre-installed); installed
  `requirements.txt` into a scratch venv and ran both `python3 -m py_compile
  synergyai_app.py agent.py auth.py db.py theme.py` and `python3
  evals/run_evals.py --dry-run` against the real pinned packages — both
  passed clean (7 fixtures loaded), no API calls made. Verified with `pip
  list --format=freeze` that every installed package version is an exact
  match for its `requirements.txt` pin (no resolver substitutions).
- Ran a fresh AST import scan over `synergyai_app.py`, `agent.py`, `theme.py`,
  `auth.py`, and `db.py` against `requirements.txt`: every third-party
  import resolves to a pinned package; the rest are local modules
  (`agent`, `auth`, `db`, `theme`) or stdlib — no drift.
- Grepped `synergyai_app.py`, `agent.py`, and `theme.py` for common bug
  shapes not already named in any open item (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded `API_KEY = "..."` literals,
  `TODO`/`FIXME`/`XXX`/`HACK` markers): none found.
- Grepped the whole repo for stale `otp_email.py` references: none found
  outside this log's own history of making that same check.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report; the already-open "Nightly Evals GitHub Action has been
  failing" item is unaffected and remains unresolved.
- Unlike the last several nights, which leaned on the mechanical checks
  above and cited prior nights' line-by-line reads, tonight did a fresh,
  direct read of the entirety of `synergyai_app.py` (all ~3,050 lines) and
  all of `agent.py` and `theme.py` end to end, rather than taking the
  "unchanged since d32df9f" fact as a reason to skip reading it. Nothing
  found that isn't already named in the Open items list above — every
  pattern noticed (the `generate_glossary`/`generate_prioritization`
  previous-step chaining gap in `agent.py`'s `run_jobs`, the SSRF guard's
  structure, the markdown-escaping gaps, the stale-result-on-failure
  pattern, etc.) matches an entry already recorded there.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  edited by this session (note: `auth.py` was opened for the `py_compile`
  check above only — a syntax check, not a read-or-edit review of its
  contents or logic).

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-26

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py`, `agent.py`, `auth.py`, `db.py`, and
  `theme.py` are unchanged since `d32df9f` (2026-11-19); no new commits had
  landed on `main` between last night's routine and tonight's (the six
  nights in between were log-only, same as tonight's).
- Fresh container again (no Python dependencies pre-installed); installed
  `requirements.txt` into a scratch venv and ran both `python3 -m py_compile
  synergyai_app.py agent.py auth.py db.py theme.py` and `python3
  evals/run_evals.py --dry-run` against the real pinned packages — both
  passed clean (7 fixtures loaded), no API calls made. Verified with `pip
  list --format=freeze` that every installed package version is an exact
  match for its `requirements.txt` pin (no resolver substitutions).
- Ran a fresh AST import scan over `synergyai_app.py`, `agent.py`, `theme.py`,
  `auth.py`, and `db.py` against `requirements.txt`: every third-party
  import resolves to a pinned package; the rest are local modules
  (`agent`, `auth`, `db`, `theme`) or stdlib (`html`, `socket`, etc.) — no
  drift.
- Grepped `synergyai_app.py`, `agent.py`, and `theme.py` for common bug
  shapes not already named in any open item (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded `API_KEY = "..."` literals,
  `TODO`/`FIXME`/`XXX`/`HACK` markers): none found.
- Grepped the whole repo for stale `otp_email.py` references: none found
  outside this log's own history of making that same check.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report; the already-open "Nightly Evals GitHub Action has been
  failing" item is unaffected (workflow remains `workflow_dispatch`-only
  per the 2026-10-15 decision) and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  edited by this session (note: `auth.py` was opened for the `py_compile`
  check above only — a syntax check, not a read-or-edit review of its
  contents or logic).
- Code is unchanged and has now had seven consecutive independent reviews
  (2026-11-19 through 2026-11-25) turn up nothing beyond what's already
  tracked; tonight again leaned on the mechanical checks above (compile,
  dry-run, pin-exactness, import drift, bug-shape grep) rather than redoing
  a full line-by-line read of unchanged code.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-25

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py`, `agent.py`, `auth.py`, `db.py`, and
  `theme.py` are unchanged since `d32df9f` (2026-11-19); no new commits had
  landed on `main` between last night's routine and tonight's (the five
  nights in between were log-only, same as tonight's).
- Fresh container again (no Python dependencies pre-installed); installed
  `requirements.txt` into a scratch venv and ran both `python3 -m py_compile
  synergyai_app.py agent.py auth.py db.py theme.py` and `python3
  evals/run_evals.py --dry-run` against the real pinned packages — both
  passed clean (7 fixtures loaded), no API calls made. Verified every
  installed package version is an exact match for its `requirements.txt` pin
  (no resolver substitutions).
- Ran an AST import scan over `synergyai_app.py`, `agent.py`, `theme.py`,
  `auth.py`, and `db.py` against `requirements.txt`: every third-party
  import resolves to a pinned package or a local/stdlib module; no drift
  (double-checked `streamlit_authenticator` specifically, since it's the one
  import whose pip name differs from its import name — it correctly maps to
  the pinned `streamlit-authenticator==0.4.2`).
- Grepped `synergyai_app.py`, `agent.py`, and `theme.py` for common bug
  shapes not already named in any open item (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, hardcoded `API_KEY = "..."` literals,
  `TODO`/`FIXME`/`XXX`/`HACK` markers): none found.
- Grepped the whole repo for stale `otp_email.py` references: none found
  outside this log's own history of making that same check.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report; the already-open "Nightly Evals GitHub Action has been
  failing" item is unaffected (the workflow's `schedule` trigger remains
  disabled per the 2026-10-15 decision, `workflow_dispatch` only, so there is
  no new scheduled run to check) and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  edited by this session (note: `auth.py` was opened for the `py_compile`
  check above only — a syntax check, not a read-or-edit review of its
  contents or logic).
- Code is unchanged and has now had six consecutive independent thorough
  reads (2026-11-19 through 2026-11-24) turn up nothing beyond what's already
  tracked; tonight again leaned on the mechanical checks above (compile,
  dry-run, pin-exactness, import drift, bug-shape grep) rather than redoing a
  full line-by-line read of unchanged code.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-24

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py`, `agent.py`, `auth.py`, `db.py`, and
  `theme.py` are unchanged since `d32df9f` (2026-11-19); no new commits had
  landed on `main` between last night's routine and tonight's (the four
  nights in between were log-only, same as tonight's).
- Fresh container again (no Python dependencies pre-installed); installed
  `requirements.txt` into a scratch venv and ran both `python3 -m py_compile
  synergyai_app.py agent.py auth.py db.py theme.py` and `python3
  evals/run_evals.py --dry-run` against the real pinned packages — both
  passed clean (7 fixtures loaded), no API calls made. Additionally verified
  with `pip list --format=freeze` that every installed package version is an
  exact match for its `requirements.txt` pin (no resolver substitutions).
- Ran an AST import scan over `synergyai_app.py`, `agent.py`, and `theme.py`
  against `requirements.txt`: every third-party import resolves to a pinned
  package or the standard library; no drift.
- Grepped `synergyai_app.py` and `agent.py` for common bug shapes not already
  named in any open item (bare `except:`, `eval`/`exec`/`pickle`/`subprocess`/
  `os.system`, hardcoded `API_KEY = "..."` literals, `TODO`/`FIXME`/`XXX`/
  `HACK` markers): none found.
- Grepped the whole repo for stale `otp_email.py` references: the only hits
  are in this log's own history of making that same check.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output regression
  to act on. `evals/latest_report.md` is still the stale 2026-08-18 report;
  the already-open "Nightly Evals GitHub Action has been failing" item is
  unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  edited by this session (note: `auth.py` was opened for the `py_compile`
  check above only — a syntax check, not a read-or-edit review of its
  contents or logic).
- Given the code is unchanged and has now had five consecutive independent
  thorough reads (2026-11-19 through 2026-11-23) turn up nothing beyond
  what's already tracked, tonight again leaned on the mechanical checks
  above (compile, dry-run, import drift, pin-exactness, bug-shape grep)
  rather than redoing a full line-by-line read of unchanged code.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-23

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py`, `agent.py`, `auth.py`, `db.py`, and
  `theme.py` are unchanged since `d32df9f` (2026-11-19); no new commits had
  landed on `main` between last night's routine and tonight's (the three
  nights in between were log-only, same as tonight's).
- Installed `requirements.txt` into a fresh scratch venv (this container had
  no Python packages pre-installed) and ran both `python3 -m py_compile
  synergyai_app.py agent.py auth.py db.py theme.py` and `python3
  evals/run_evals.py --dry-run` against the real pinned packages — both
  passed clean (7 fixtures loaded), no API calls made.
- Ran an AST import scan over `synergyai_app.py`, `agent.py`, `auth.py`,
  `db.py`, and `theme.py` against `requirements.txt`: every third-party
  import resolves to a pinned package or a local module; no drift.
- Grepped `synergyai_app.py`, `agent.py`, and `theme.py` for common bug
  shapes not already named in any open item (bare `except:`, `eval`/`exec`/
  `pickle`/`subprocess`/`os.system`, `TODO`/`FIXME`/`XXX`/`HACK` markers):
  none found.
- Grepped the whole repo for stale `otp_email.py` references: none found
  outside this log's own history.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report; the already-open "Nightly Evals GitHub Action has been
  failing" item is unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  edited by this session (note: `auth.py` was opened for the `py_compile`
  check above only — a syntax check, not a read-or-edit review of its
  contents or logic).
- Given the code is unchanged and has already had four consecutive
  independent thorough reads (2026-11-19 through 2026-11-22) turn up nothing
  beyond what's already tracked, tonight's own review leaned on the
  mechanical checks above (compile, dry-run, import drift, bug-shape grep)
  rather than re-doing a full line-by-line read of unchanged code — flagging
  this explicitly so the pattern is visible rather than silently repeating a
  "read it all again" claim each night the code hasn't moved.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-22

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py`, `agent.py`, `auth.py`, `db.py`, and
  `theme.py` are unchanged since the 2026-11-19 routine's `d32df9f`; no new
  commits had landed on `main` between last night's routine and tonight's
  (last night's and the night before's own commits were log-only, same as
  tonight's).
- Read `agent.py` end to end myself (not just cross-checked against the open
  items list) and independently re-derived the already-open "previous_step
  chaining" gap (2026-11-19) from the code directly, including the detail
  that `analyze_gaps`'s success branch sets `previous_output = source_text`
  (the text fed *into* the analysis) rather than `out` (the analysis's own
  findings) — this matches the existing entry's wording exactly, so counted
  as independent confirmation, not a new finding.
- Grepped `synergyai_app.py` and `agent.py` for a handful of other common bug
  shapes not called out by name in any open item (bare `except:`, `eval`/
  `exec`/`pickle`/`subprocess`/`os.system`, hardcoded `API_KEY = "..."`
  literals, `TODO`/`FIXME`/`XXX`/`HACK` markers) — none found.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output regression
  to act on. `evals/latest_report.md` is still the stale 2026-08-18 report;
  the already-open "Nightly Evals GitHub Action has been failing" item is
  unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside the
  repo working directory) and ran both `python3 -m py_compile
  synergyai_app.py agent.py auth.py db.py theme.py` and `python3
  evals/run_evals.py --dry-run` against the real pinned packages — both
  passed clean (7 fixtures loaded), no API calls made. Ran an AST import scan
  over `synergyai_app.py` and `agent.py` against `requirements.txt`: all
  third-party imports map 1:1 to pins; no drift.
- Grepped the whole repo for stale `otp_email.py` references: the only
  occurrences anywhere are in this log's own history of making that same
  check.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  edited by this session (note: `auth.py` was opened for the `py_compile`
  check above only — a syntax check, not a read-or-edit review of its
  contents or logic).

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-21

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py`, `agent.py`, `auth.py`, `db.py`, and
  `theme.py` are unchanged since last night's `6531339`; no new commits had
  landed on `main` between last night's routine and tonight's.
- Read `agent.py` end to end for the first time this session (it was added
  2026-11-18 and reviewed by the 2026-11-19/20 routines, but not by this
  session before tonight) and cross-checked every `deps[...]` call in
  `run_jobs()` against the real generator signatures in `synergyai_app.py`
  (`generate_document`, `generate_data_dictionary`, `generate_asis_tobe`,
  `generate_stories`, `generate_test_cases`, `generate_glossary`,
  `generate_prioritization`, `analyze_gaps`) — all match, no signature drift.
  Independently confirmed the already-open "previous_step chaining" gap
  (2026-11-19) is exactly as described; found no additional, unlisted defect
  in the executor.
- Re-read the ScopeBot sidebar integration (`synergyai_app.py` ~lines
  2908-3050: pending-plan confirm/cancel, the project-mismatch discard, the
  `queue_jobs`/`ask_clarifying_question`/`update_project_field` tool-call
  handling) looking specifically for anything short of what the 2026-11-19
  and 2026-11-20 entries already found or confirmed. Nothing new — the
  project-mismatch fix and the status-value validation on
  `update_project_field` are both still correct and self-contained.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output regression
  to act on. `evals/latest_report.md` is still the stale 2026-08-18 report;
  the already-open "Nightly Evals GitHub Action has been failing" item is
  unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside the
  repo working directory) and ran both `python3 -m py_compile
  synergyai_app.py agent.py auth.py db.py theme.py` and `python3
  evals/run_evals.py --dry-run` against the real pinned packages — both
  passed clean (7 fixtures loaded), no API calls made. Re-ran an AST import
  scan over `synergyai_app.py` and `agent.py` against `requirements.txt`:
  all third-party imports map 1:1 to pins; no drift.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  edited by this session (note: `auth.py` was opened for the py_compile check
  above only — a syntax check, not a read-or-edit review of its contents or
  logic).

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-20

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` and `agent.py` are unchanged since
  last night's `d32df9f`; no new commits landed on `main` between last
  night's routine and tonight's.
- Read last night's project-mismatch fix (`d32df9f`) end to end: records the
  project a ScopeBot plan was proposed for and discards it with a chat notice
  if the sidebar's project selector has since changed. Confirmed it's
  correct and self-contained, no follow-on issue found.
- Re-read `agent.py` (`run_jobs`, `validate_jobs`, the tool schemas) looking
  for anything short of the already-open "previous_step chaining" item
  (2026-11-19) — found nothing new.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report; the already-open "Nightly Evals GitHub Action has been
  failing" item is unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside the
  repo working directory) and ran both `python3 -m py_compile
  synergyai_app.py agent.py` and `python3 evals/run_evals.py --dry-run`
  against the real pinned packages — both passed clean (7 fixtures loaded),
  no API calls made. Re-ran an AST import scan over `synergyai_app.py` and
  `agent.py` against `requirements.txt`: all third-party imports map 1:1 to
  pins; no drift.
- Grepped the repo for stale `otp_email.py` references: none found outside
  this log.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  edited by this session.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-19

**Committed**

- `d32df9f` Discard ScopeBot's pending job queue if the project changes
  before confirmation

**Worth knowing**

- Pulled last night's large interactive-session commit (`f6b1219`, ScopeBot
  tool-calling + "Draft from documents") for the first time tonight; it
  hadn't been reviewed by this routine before. `auth.py` was also touched
  in that session's second entry (`f080a95`) — confirmed via `git show
  --stat` that tonight's own diff touches neither `auth.py` nor `db.py`;
  those commits were made by the interactive session, not this routine, and
  are out of scope here regardless of who made them.
- Found and fixed one concrete, reproducible bug in the new ScopeBot
  confirm/cancel flow: `st.session_state["pending_jobs"]` (`synergyai_app.py`
  ~line 2919) held a proposed job queue with no record of which project it
  was proposed for, and the sidebar's "Select Project" dropdown (~line 2881)
  is independent of that chat flow — bound to its own `key="current_project"`
  so it reruns the script the instant it changes, before the user ever
  touches the pending plan. Proposing a plan for Project A, switching to
  Project B in the sidebar, then clicking "Run these steps" ran the queue
  against Project B's documents and overwrote Project B's own state with
  results planned from reading Project A's content — confirmed by reading
  the control flow, not reproduced against a live model (no API key here),
  but the project mismatch itself needed no model call to verify. Fixed by
  recording the project name alongside the queued jobs when they're proposed
  and discarding the pending plan (with a chat notice, not a silent drop) if
  the current project no longer matches when the confirmation block renders.
  Small, self-contained, fails closed (discards rather than guesses), and
  doesn't touch the planning/execution logic itself.
- Found a second, more involved defect in `agent.py`'s job executor — three
  of six job types don't correctly feed their output into a following
  "previous step" job, confirmed by a direct repro with fakes (see the new
  Open Items entry above for the full writeup). Left open rather than fixed:
  closing it properly means choosing what text represents a glossary's or a
  prioritization's "output" for chaining purposes, which is a design call,
  not a mechanical patch — and it sits inside logic the authoring session
  already flagged as needing a tuning pass once checked against a live
  model, so a blind patch risks working against whatever that pass changes.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report; the already-open "Nightly Evals GitHub Action has been
  failing" item is unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside the
  repo working directory) and ran both `python3 -m py_compile
  synergyai_app.py agent.py` and `python3 evals/run_evals.py --dry-run`
  against the real pinned packages — both passed clean (7 fixtures loaded),
  no API calls made. Re-ran an AST import scan over both `synergyai_app.py`
  and `agent.py` against `requirements.txt`: all third-party imports map 1:1
  to pins (`agent` is a new local module tonight and imports nothing
  third-party itself, matching its own docstring's claim); no drift.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited by this session.

---

## 2026-11-18 (third entry — interactive session, ScopeBot can now act)

**Committed**

- `df37eb6` Let ScopeBot queue and run jobs; draft project description from documents

**Worth knowing**

- Closes the oldest open item, "ScopeBot cannot act on requests" (raised
  2026-08-27), which had been waiting 83 days on a scope decision. ScopeBot
  now has three tools: `queue_jobs` (plan an ordered run across Elicitation,
  Documentation Generator, Story/Test Case creation, Glossary and
  Prioritization), `ask_clarifying_question`, and `update_project_field`.
- The planner and executor live in a new `agent.py` that imports nothing from
  `synergyai_app` and knows nothing about Streamlit — the app passes its
  generator functions in as a `deps` dict. That is what makes the queue
  logic unit-testable with fakes and no API key, which matters here because
  there is no key on the development machine.
- Multi-step chaining is the point of the design: a job with
  `input_source="previous_step"` consumes the prior job's output, so "update
  the BRD from the new requirements, then write stories for that" runs as one
  connected queue rather than two jobs that both read the original repository
  text. Verified by assertion, not by eye — the test checks the stories
  generator actually received the BRD's output string.
- Plans are shown for confirmation before running, because every generator
  overwrites that module's previous result. A queue stops at the first failed
  step rather than running later steps against missing input.
- **Not verified: the live model round trip.** See the replacement open item
  above. All 24 tests use injected fakes; what the model actually plans for a
  given phrasing is still unobserved.

## 2026-11-18 (second entry — interactive session, not the nightly routine)

**Committed**

- `f080a95` Fix first-user signup dead end; correct stale risk-score copy

**Worth knowing**

- Found by opening the live deployed app and walking it, then reproducing
  against a clean local database. The signup dead end is the more serious
  of the two: `st.tabs` renders every tab in one script run, in declaration
  order, so the Log In tab read the database *before* the Sign Up tab wrote
  to it. The first user to register was told "No accounts exist yet" on one
  tab while the adjacent tab said "Account created" — only a manual refresh
  cleared it. Because Streamlit Cloud wipes the ephemeral SQLite file on
  every redeploy and this routine commits most nights, there is almost
  always a first user hitting exactly this. Fixed by rerunning after
  account creation, with the success message carried across in session
  state.
- **Closed the open item** "auth.py's CAPABILITIES list references a removed
  'risk score' field" (raised 2026-08-28), removed from the list above. It
  sat ~82 days purely because `auth.py` is off-limits to the nightly
  routine, so it could only ever be fixed by hand — worth noting as a
  structural gap rather than an oversight: items scoped to the permanently
  off-limits files accumulate until someone looks at them deliberately.

## 2026-11-18

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has been unchanged since
  `d2356ef` (2026-11-11) for seven consecutive nights now. Delegated an
  independent end-to-end read-through (all ~2803 lines) to a fresh
  background-context fork, primed with the complete, verbatim Open Items
  list and instructed not to re-raise anything already tracked there, not
  to open `auth.py`/`db.py`, and to only propose a fix if it was small,
  mechanical, and carried no UX/product judgment call. It made no edits;
  every rough edge it noticed (the 2,000-char silent truncation defaults,
  the four `to_csv` CSV-injection sites, raw-exception-text sites
  including `call_structured_multimodal`'s `st.warning`, missing success
  confirmations on Glossary/Prioritization/Workshop Prep/RTM, the three
  uncapped `text_input` fields, case-sensitive dedup at both the
  new-project-form and `add_doc_to_repo` layers, unsaved `data_editor`
  edits across the Story/Test Case/Glossary/RTM tables, the `pm_module`
  dead dropdown, and `st.chat_input`'s missing `max_chars`) already
  matched an existing Open Items entry at the same mechanism/call site.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk`
  over `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map 1:1 to pins; `auth`/`theme` are local
  modules, the rest is stdlib. No drift. The fork independently confirmed
  the same via its own AST scan.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report; the already-open "Nightly Evals GitHub Action has
  been failing" item is unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside
  the repo working directory) and ran both `python3 -m py_compile
  synergyai_app.py` and `python3 evals/run_evals.py --dry-run` against the
  real pinned packages myself — both passed clean (7 fixtures loaded), no
  API calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited by this session; the review fork was explicitly instructed
  not to open `auth.py`/`db.py` and confirmed it didn't.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-17

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has been unchanged since
  `d2356ef` (2026-11-11) for six consecutive nights now. Delegated an
  independent end-to-end read-through (all 2803 lines) to a fresh
  background-context fork, primed with the complete, verbatim Open Items
  list and instructed not to re-raise anything already tracked there, not
  to open `auth.py`/`db.py`, and to only propose a fix if it was small,
  mechanical, and carried no UX/product judgment call. It made no edits;
  every real gap it noticed while reading (CSV formula injection at the
  four `to_csv` sites, dashboard counter semantics, the new-project-form
  case-sensitive dedup + `clear_on_submit` description loss, the three
  uncapped `text_input` fields, stale-result-after-failure rendering,
  missing success confirmations on several panels, unsaved `data_editor`
  edits on the Glossary/RTM tables, the PDF decompression-bomb gap, the
  `pm_module` dead dropdown, the docx/pptx header-footer-master-layout
  gaps, and the `.txt`/`.csv` binary-content fallback) already matched an
  existing Open Items entry at the same mechanism/call site.
- One borderline, low-confidence observation surfaced, deliberately not
  added as a new Open Items entry: `st.chat_input(...)` (~line 2783) is
  the only free-text input in the file with no `max_chars`, unlike every
  `text_area`/`text_input`. Picking a cap isn't mechanical here, though —
  it's really the same question as the already-open "individual chat
  messages are silently truncated for the API with no on-screen trace"
  item (2026-09-10): capping input at `MAX_CHARS` (15,000) wouldn't
  prevent that silent truncation (which kicks in at 6,000 chars), and
  capping at exactly `MAX_CHAT_MESSAGE_CHARS` would itself be part of
  that item's eventual decision. Noting here so whoever resolves the
  2026-09-10 item knows to consider the input widget's cap too, rather
  than opening a separate entry for the same underlying tradeoff.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report; the already-open "Nightly Evals GitHub Action has
  been failing" item is unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside
  the repo working directory) and ran both `python3 -m py_compile
  synergyai_app.py` and `python3 evals/run_evals.py --dry-run` against the
  real pinned packages — both passed clean (7 fixtures loaded), no API
  calls made. Independently re-verified `requirements.txt` against every
  third-party import in `synergyai_app.py` via a direct AST scan: all ten
  third-party imports (`PIL`, `anthropic`, `bs4`, `docx`, `openpyxl`,
  `pandas`, `pptx`, `pypdf`, `requests`, `streamlit`) map 1:1 to pins;
  `auth`/`theme` are local modules, the rest is stdlib. No drift.
  `streamlit-authenticator` is pinned but not directly imported in
  `synergyai_app.py` (pulled in lazily inside `auth.py`, out of scope
  for this routine) — expected, not drift.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or edited by this session.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-16

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has been unchanged since
  `d2356ef` (2026-11-11) for five consecutive nights now. Delegated an
  independent end-to-end read-through (all 2803 lines) to a fresh
  background-context fork, primed with the complete, verbatim Open Items
  list and instructed not to re-raise anything already tracked there, not
  to open `auth.py`/`db.py`, and to only make a fix if it was small,
  mechanical, and carried no UX/product judgment call. It made no edits:
  every candidate it considered (CSV formula injection at the four
  `to_csv` sites, filename/change-request markdown escaping,
  case-sensitive dedup at both layers, unsaved `data_editor` edits across
  four tables, discarded pre-`st.rerun()` success messages, the
  2,000-char silent truncation defaults, the `pm_module` dead dropdown,
  the PDF decompression-bomb gap, the SSRF guard's two unblocked ranges,
  additive dashboard counters, stale-result-after-failure rendering,
  missing `max_chars` on three `text_input` fields, the docx/pptx
  header-footer-master-layout gaps, the docx image-order and
  vertical-merge gaps, and `generate_document()`'s empty-string
  ambiguity) already matched an existing Open Items entry at the same
  mechanism/call site. No new candidate surfaced this time either.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map 1:1 to pins; `auth`/`theme` are local
  modules, the rest is stdlib. No drift. The fork independently confirmed
  the same via its own AST scan.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report; the already-open "Nightly Evals GitHub Action has
  been failing" item is unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside
  the repo working directory) and ran both `python3 -m py_compile
  synergyai_app.py` and `python3 evals/run_evals.py --dry-run` against the
  real pinned packages — both passed clean (7 fixtures loaded), no API
  calls made. The review fork ran the identical checks independently in
  the same scratch venv with the same clean result.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or edited by this session. The review fork read `AUTH_ENABLED`/
  `check_access()` in `synergyai_app.py` as part of its full read-through
  (not `auth.py`/`db.py` themselves) but made no edits anywhere near them.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-15

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has been unchanged since
  `d2356ef` (2026-11-11) for four consecutive nights now. Delegated an
  independent end-to-end read-through (all 2803 lines) to a fresh
  background-context fork, primed with the complete, verbatim Open Items
  list and instructed not to re-raise anything already tracked there, not
  to open `auth.py`/`db.py`, and to only propose a fix if it was small,
  mechanical, and carried no UX/product judgment call. It made no edits:
  every candidate it considered (CSV formula injection at the four
  `to_csv` sites, filename/change-request markdown escaping,
  case-sensitive dedup at both layers, unsaved `data_editor` edits across
  four tables, discarded pre-`st.rerun()` success messages, the
  2,000-char silent truncation defaults, the `pm_module` dead dropdown,
  the PDF decompression-bomb gap, the SSRF guard's two unblocked ranges,
  additive dashboard counters, stale-result-after-failure rendering,
  missing `max_chars` on three `text_input` fields, the docx/pptx
  header-footer-master-layout gaps, the docx image-order and
  vertical-merge gaps, and `generate_document()`'s empty-string
  ambiguity) already matched an existing Open Items entry at the same
  mechanism/call site.
- The fork also considered and deliberately did not add one borderline
  case: `chat_with_bot`'s `failed = not reply` check in the `__main__`
  block treats a legitimately empty AI string the same as a real API
  failure — same ambiguity class as the already-tracked `generate_*`
  empty-result items, but `call_chat` makes no tool calls and a genuinely
  empty text response is vanishingly unlikely here, so it was judged too
  low-confidence/low-value to log as a new item.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk`
  over `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map 1:1 to pins; `auth`/`theme` are local
  modules, the rest is stdlib. No drift. The fork independently
  confirmed the same via its own AST scan.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report; confirmed `.github/workflows/nightly_evals.yml`'s
  `schedule` trigger remains disabled (`workflow_dispatch` only, per the
  2026-10-15 decision, read directly from the workflow file tonight). The
  already-open "Nightly Evals GitHub Action has been failing" item is
  unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside
  the repo working directory, deleted after use) and ran both `python3 -m
  py_compile synergyai_app.py` and `python3 evals/run_evals.py --dry-run`
  against the real pinned packages myself — both passed clean (7 fixtures
  loaded), no API calls made. The fork ran the identical checks
  independently in its own scratch venv with the same clean result.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight; the review fork was explicitly instructed not to
  open `auth.py`/`db.py` and confirmed it didn't.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-14

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has been unchanged since
  `d2356ef` (2026-11-11) for three consecutive nights now. Delegated an
  independent end-to-end read-through to a fresh background-context
  fork, primed with the complete, verbatim Open Items list and
  instructed not to re-raise anything already tracked there, not to
  open `auth.py`/`db.py`, and to only flag something as "safe to fix
  tonight" if it was small, mechanical, and carried no UX/product
  judgment call. It found nothing safe to fix directly — every
  candidate it considered (CSV formula injection at the four `to_csv`
  sites, filename/text markdown-escaping, case-sensitive dedup at two
  layers, unsaved `data_editor` edits on four tables, discarded
  pre-`st.rerun()` success messages, the `pm_module` dead dropdown,
  2,000-char silent truncation defaults, the PDF decompression-bomb
  gap, the SSRF guard's two unblocked ranges, additive dashboard
  counters, stale-result-after-failure rendering) already matches an
  existing Open Items entry at the same mechanism/call site.
- It did surface one moderate-confidence candidate, added to Open Items
  above: `generate_document()` (line 1480) likely a missing seventh call
  site of the already-open "six `generate_*` functions give no UI
  feedback on a valid empty result" item (2026-08-30) — verified directly
  against the code (lines 1480, 2402-2407) before adding, not taken on
  the fork's word alone.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan
  (`ast.walk` over `Import`/`ImportFrom` nodes): all ten third-party
  imports (`PIL`, `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`,
  `pptx`, `pypdf`, `requests`, `streamlit`) map 1:1 to pins; `auth`/
  `theme` are local modules, the rest is stdlib. No drift.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report; the already-open "Nightly Evals GitHub Action has
  been failing" item is unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside
  the repo working directory, deleted after use) and ran both
  `python3 -m py_compile synergyai_app.py` and `python3
  evals/run_evals.py --dry-run` against the real pinned packages myself
  — both passed clean (7 fixtures loaded), no API calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or edited tonight; the review fork was explicitly instructed
  not to open `auth.py`/`db.py` and confirmed it didn't.

One new item added to the Open items list tonight (the likely seventh
`generate_document()` call site above); nothing else surfaced that wasn't
already tracked.

---

## 2026-11-13

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has changed only once since the
  `dc2b2a5` (2026-11-06) baseline: `d2356ef` (2026-11-11, `add_doc_to_repo`
  reorder-on-replace fix) — unchanged for two nights running now.
  Delegated an independent end-to-end read-through to a fresh
  background-context fork, primed with the complete, verbatim Open Items
  list and instructed not to re-raise anything already tracked there, not
  to open `auth.py`/`db.py`, and to only flag something as "safe to fix
  tonight" if it was small, mechanical, and carried no UX/product judgment
  call. It found nothing new — every candidate it considered (the
  `pm_module` dead dropdown, case-sensitive name dedup, the 2,000-char
  silent truncation defaults, stale-result-after-failure rendering, CSV
  formula injection, discarded pre-`st.rerun()` success messages, unsaved
  `data_editor` edits) already matches an existing Open Items entry at the
  same mechanism and call sites. It also specifically checked PPTX
  image-description numbering against slide content and judged it uniform
  existing behavior, not a new defect.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via an AST scan: all ten (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map 1:1 to pins; `streamlit-authenticator` is
  pinned but used only in `auth.py` (not opened), which is expected, not
  drift. No drift.
- `evals/LEARNED.md` still has no entries — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the stale
  2026-08-18 report; the Nightly Evals GitHub Action's `schedule` trigger
  remains disabled per the 2026-10-15 decision. The already-open "Nightly
  Evals GitHub Action has been failing" item is unaffected and remains
  unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv outside the
  repo working directory (deleted after use) and ran both `python3 -m
  py_compile synergyai_app.py` and `python3 evals/run_evals.py --dry-run`
  against the real pinned packages — both passed clean (7 fixtures
  loaded), no API calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or edited tonight; the review fork was explicitly instructed not to open
  `auth.py`/`db.py` and confirmed it didn't.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-12

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has changed only once since the
  `dc2b2a5` (2026-11-06) baseline: last night's `d2356ef`
  (`add_doc_to_repo` reorder-on-replace fix). Delegated a full independent
  read-through of the current 2803-line file to a fresh background-context
  fork, primed with the complete, verbatim Open Items list and instructed
  not to re-raise anything already tracked there. It read the file
  end-to-end (config/schemas, file parsing/extraction, API helpers, export
  builders, all six BA tabs, the PM/PgM placeholders, main nav/chat) and
  found nothing new — every candidate it flagged for itself (CSV formula
  injection at the four `to_csv` sites, filename markdown-escaping,
  discarded pre-`st.rerun()` success messages, additive dashboard counters,
  case-sensitive dedup, unsaved `data_editor` edits, `pm_module`'s dead
  dropdown) already matches an existing entry at the same call sites.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk`
  over `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map to a pin and vice versa. `auth`/`theme` are
  local modules; the rest is stdlib. No drift.
- Grepped the whole repo for `otp_email`: the only occurrences are inside
  `MAINTENANCE_LOG.md`'s own historical log text — no stale reference in
  any code file.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report; confirmed `.github/workflows/nightly_evals.yml`'s
  `schedule` trigger remains disabled (`workflow_dispatch` only, per the
  2026-10-15 decision, read directly from the workflow file tonight). The
  already-open "Nightly Evals GitHub Action has been failing" item is
  unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside
  the repo working directory, deleted after use) and ran both `python3 -m
  py_compile synergyai_app.py` and `python3 evals/run_evals.py --dry-run`
  against the real pinned packages myself — both passed clean (7 fixtures
  loaded), no API calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py`; the review fork was explicitly instructed not to
  open `auth.py`/`db.py` and confirmed it didn't. No edits were made to
  either file or to `AUTH_ENABLED`/`check_access()`.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-11

**Committed**

- `d2356ef` — Fix `add_doc_to_repo` silently reordering the document
  repository on replace.

**Worth knowing**

- `synergyai_app.py` had been stable since commit `dc2b2a5` (2026-11-06)
  for 19 consecutive nights of review finding nothing new. Tonight's
  independent read-through (delegated to a fresh background-context fork,
  primed with the full verbatim Open Items list as in prior nights)
  surfaced one genuinely new, narrowly-scoped bug: `add_doc_to_repo`
  (~line 548) removed the existing entry and appended the replacement at
  the end whenever a document was re-uploaded or re-fetched under the same
  name, instead of updating it in place. Concretely: a repo with A, B, C
  added in that order becomes B, C, A after re-uploading A — visible in
  the Document Repository list itself, and silently changes the order
  documents are concatenated into AI prompts wherever a panel's
  doc-selection multiselect defaults to the full repo in list order (e.g.
  Business Glossary's "Build glossary from:", ~line 2060-2072). Verified
  the bug directly by reading the function and tracing that downstream
  default before fixing it, and verified the fix with an isolated
  behavioral test (add A/B/C, re-add A with new text, confirm order stays
  [A, B, C] and A's text updates) — not just a compile check. Judged safe
  to fix directly rather than flag: replacing in place has no UX or
  product ambiguity (a genuinely new name still appends as before; only
  the same-name "update" path changed), unlike the already-open
  case-sensitive-dedup items, which are a different question (whether two
  *different*-cased names should collide at all).
- The review fork also re-checked a wide range of other candidate areas
  (`.pptx` image-extraction ordering, PDF decrypt-flag truthiness, NaN
  handling in `data_editor` exports, the SSRF guard, chat history
  windowing/role-alternation, the zip-bomb guard, RTM fuzzy-matching,
  `fetch_url_text` redirect handling, csv/txt encoding fallbacks, button
  copy) and found nothing else new — each either behaved correctly or
  matched an already-tracked Open Items entry.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): all ten third-party imports map to a pin
  and vice versa; `auth`/`theme` are local modules, the rest is stdlib. No
  drift.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report; `.github/workflows/nightly_evals.yml`'s `schedule`
  trigger remains disabled (`workflow_dispatch` only, per the 2026-10-15
  decision, confirmed by reading the workflow file directly tonight). The
  already-open "Nightly Evals GitHub Action has been failing" item is
  unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside
  the repo working directory, deleted after use) and ran both `python3 -m
  py_compile synergyai_app.py` and `python3 evals/run_evals.py --dry-run`
  against the real pinned packages myself, both before and after the fix
  — all passed clean (7 fixtures loaded), no API calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py`; the review fork was explicitly instructed not to
  open `auth.py`/`db.py` and confirmed it didn't. No edits were made to
  either file or to `AUTH_ENABLED`/`check_access()`.

No new items added to the Open items list tonight — the one new finding
was fixed directly rather than left open.

---

## 2026-11-10

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `dc2b2a5` (2026-11-06, the Excel formula-injection fix) — nineteenth
  consecutive night with the file stable (following the count established in
  the 2026-11-07/08/09 entries). Delegated a full independent line-by-line
  read-through (2801 lines, three passes) to a fresh background-context
  fork, primed with the complete, verbatim Open Items list and instructed to
  be skeptical of its own findings. It specifically re-checked
  `section_header()`'s `unsafe_allow_html=True` call sites (all project-name
  interpolations go through `html.escape()`; everything else is a static
  string — no new XSS-style gap) along with the full standing set (stale-
  result rendering, missing success banners, the six empty-result
  `generate_*` functions, the two 2,000-char doc-prefill truncations, PDF
  image decompression, docx/pptx header/footer/master blindness, the SSRF
  guard's two IPv4-range gaps, CSV/xlsx export injection, uncapped
  `st.text_input` fields, case-sensitive name dedup, unsaved `data_editor`
  edits, and `pm_module`'s dead dropdown). Everything it found already
  matched an existing tracked entry at the same call sites; no new safe-to-
  fix or needs-a-decision candidate surfaced, and no edits were made.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map to a pin and vice versa, and confirmed
  `streamlit-authenticator` is imported only by `auth.py` (one grep match,
  not opened further). `auth`/`theme` are local modules; the rest is
  stdlib. No drift.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report; confirmed `.github/workflows/nightly_evals.yml`'s
  `schedule` trigger remains disabled (`workflow_dispatch` only, per the
  2026-10-15 decision). The already-open "Nightly Evals GitHub Action has
  been failing" item is unaffected and remains unresolved.
- Grepped the whole repo for `otp_email`: the only occurrence anywhere is
  inside `MAINTENANCE_LOG.md`'s own historical log text — no stale reference
  in any code file.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside the
  repo working directory, deleted after use) and ran both `python3 -m
  py_compile synergyai_app.py` and `python3 evals/run_evals.py --dry-run`
  against the real pinned packages myself — both passed clean (7 fixtures
  loaded), no API calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py` and the one grep match confirming `auth.py` imports
  `streamlit_authenticator`; the review fork was explicitly instructed not
  to open `auth.py`/`db.py` and confirmed it didn't. No edits were made to
  either file or to `AUTH_ENABLED`/`check_access()`.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-09

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `dc2b2a5` (2026-11-06, the Excel formula-injection fix) — eighteenth
  consecutive night with the file stable. Delegated a full independent
  line-by-line read-through (all 2801 lines) to a fresh background-context
  fork, primed with the complete, verbatim Open Items list and instructed to
  be skeptical of its own findings and to flag anything genuinely new vs.
  anything needing a human decision. It found nothing new: xlsx's lack of a
  separate sheet/row-count cap was considered and ruled already covered by
  the existing `_assert_safe_archive`/`MAX_UPLOAD_BYTES` guards (xlsx is
  zip-backed); AI-generated text rendered via `st.markdown`/`st.write`
  (summaries, decisions, workshop objectives) was considered and correctly
  distinguished from the already-open items about *user-typed* text/
  filenames being accidentally markdown-interpreted (AI output is meant to
  carry markdown formatting, so this isn't the same bug); every other
  concrete thing it checked (docx/pptx/PDF extraction, `fetch_url_text`,
  `_assert_public_url`, chat trimming, dashboard counters, stale-result
  rendering, uncapped text inputs, case-sensitive name dedup, unsaved
  `data_editor` edits, CSV/formula injection, success-before-rerun, Workshop
  Prep's boolean "drafted" metric and `.md` export) already matched an
  existing tracked entry. No new safe-to-fix or needs-a-decision candidate
  surfaced, and no edits were made.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map to a pin and vice versa; `auth`/`theme` are
  local modules, the rest is stdlib. No drift.
- Grepped the whole repo for `otp_email`: the only occurrence anywhere is
  inside `MAINTENANCE_LOG.md`'s own historical log text (this and prior
  nights' entries) — no stale reference in any code file.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report, and `.github/workflows/nightly_evals.yml`'s `schedule`
  trigger remains disabled (`workflow_dispatch` only, per the 2026-10-15
  decision, confirmed by reading the workflow file directly tonight). The
  already-open "Nightly Evals GitHub Action has been failing" item is
  unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside the
  repo working directory, deleted after use) and ran both `python3 -m
  py_compile synergyai_app.py` and `python3 evals/run_evals.py --dry-run`
  against the real pinned packages myself — both passed clean (7 fixtures
  loaded), no API calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py`; the review fork was explicitly instructed not to open
  `auth.py`/`db.py` and confirmed it didn't. No edits were made to either
  file or to `AUTH_ENABLED`/`check_access()`.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-08

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `dc2b2a5` (2026-11-06, the Excel formula-injection fix) — seventeenth
  consecutive night with the file stable. Delegated a full independent
  line-by-line read-through (2801 lines, five sequential chunks covering
  every line, plus a second targeted pass re-checking specific functions —
  `fetch_url_text`'s redirect loop, `build_rtm_rows`, `_assert_safe_archive`,
  the dashboard counters, the Documentation Generator/Story Creator pre-fill
  logic, chat history handling — against the Open Items list, plus a
  repo-wide grep for TODO/FIXME/HACK markers) to a fresh background-context
  agent, primed with the complete, verbatim Open Items list and instructed
  to be skeptical of its own findings. It found nothing new: every concrete
  thing it noticed (the 2,000-char doc-prefill truncation, unsaved Glossary/
  RTM `data_editor` edits, Workshop Prep's boolean "drafted" metric checked
  specifically against the counter-semantics item and ruled not a match,
  Workshop Prep's `.md` export markdown interpolation, the `.docx`
  hyperlink-extraction gap it confirmed was already fixed by commit
  `8325cf1` and is not a regression) already matched an existing entry or
  wasn't a real gap. It also considered whether `.pptx` table-cell merging
  has the same duplicate-text bug as the tracked `.docx` merge-dedup items,
  but couldn't verify it against a real adversarial `.pptx` sample and
  correctly declined to report it as confirmed rather than guess. No new
  safe-to-fix or needs-a-decision candidate surfaced, and no edits were
  made.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk`
  over `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map to a pin and vice versa; `auth`/`theme` are
  local modules, the rest is stdlib. No drift.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report, and `.github/workflows/nightly_evals.yml`'s `schedule`
  trigger remains disabled (`workflow_dispatch` only, per the 2026-10-15
  decision). The already-open "Nightly Evals GitHub Action has been
  failing" item is unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside the
  repo working directory) and ran both `python3 -m py_compile
  synergyai_app.py` and `python3 evals/run_evals.py --dry-run` against the
  real pinned packages myself — both passed clean (7 fixtures loaded), no
  API calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py`; the review agent was explicitly instructed not to
  open `auth.py`/`db.py` and confirmed it didn't. No edits were made to
  either file or to `AUTH_ENABLED`/`check_access()`.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-07

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `dc2b2a5` (2026-11-06, the Excel formula-injection fix) — this is the
  sixteenth consecutive night with the file stable. Delegated a full
  independent line-by-line read-through (all 2801 lines, four full passes)
  to a fresh background-context agent, primed with the complete Open Items
  list (through the 2026-11-06 CSV-injection entry) and instructed to be
  skeptical of its own findings. It found nothing new: every concrete gap it
  noticed while reading (stale-result rendering, missing success banners,
  markdown-interpolated text, uncapped text inputs, case-sensitive name
  dedup, unsaved data_editor edits, Workshop Prep's `.md` export, the
  2,000-char silent truncation, the RTM overwrite, CSV formula injection,
  the SSRF guard's two range gaps, PDF image decompression, docx/pptx
  header/footer/master blindness, docx rels-order) already matched an entry
  already tracked above. It also specifically checked whether a genuinely
  empty (not erroring) API chat reply gets mismarked as a failure in
  `_recent_chat_messages`/`chat_with_bot` (`failed = not reply` treats `""`
  the same as `None`) — real in principle but an exceedingly rare edge case
  with no clean fix available (an empty-but-successful reply isn't
  meaningfully different from a failure to the user), so not flagged as a
  new item. No new safe-to-fix or needs-a-decision candidate surfaced, and
  no edits were made.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map to a pin and vice versa; also confirmed
  `streamlit-authenticator` (listed but not imported by `synergyai_app.py`
  itself) is genuinely used, by `auth.py` (not opened beyond that grep
  match). `auth`/`theme` are local modules; the rest is stdlib. No drift.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report, and `evals/runs.jsonl` is still empty; confirmed
  `.github/workflows/nightly_evals.yml`'s `schedule` trigger remains
  disabled (`workflow_dispatch` only, per the 2026-10-15 decision). The
  already-open "Nightly Evals GitHub Action has been failing" item is
  unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside the
  repo working directory) and ran both `python3 -m py_compile
  synergyai_app.py` and `python3 evals/run_evals.py --dry-run` against the
  real pinned packages myself — both passed clean (7 fixtures loaded), no
  API calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py` and the one grep match confirming `auth.py` imports
  `streamlit_authenticator`; the review agent was explicitly instructed not
  to open `auth.py`/`db.py` and confirmed it didn't. No edits were made to
  either file or to `AUTH_ENABLED`/`check_access()`.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-06

**Committed**

- `dc2b2a5` Prevent CSV/formula injection in Excel exports (xlsx)

**Worth knowing**

- `synergyai_app.py` had not changed since commit `1838435` (2026-10-22) —
  15 consecutive clean nights. Delegated a full independent line-by-line
  read-through (2790 lines, all four chunks) to a fresh background-context
  agent, primed with the complete Open Items list and instructed to be
  skeptical of its own findings. It found one genuinely new, concrete
  issue: `build_xlsx_from_df` and `build_visio_dataviz_xlsx` (the two
  functions that build every `.xlsx` export — Glossary, Action Items,
  Prioritization, Data Dictionary, As-Is/To-Be, Stories, Test Cases, RTM,
  and the Visio flowchart file) write every cell through openpyxl's
  `ws.append`, which stores any string starting with `=` as a live
  formula rather than text. Verified directly (not taken on the agent's
  word): wrote `'=HYPERLINK("http://x","click")'` and `'= see section 4'`
  through the app's actual `_blank_or_value()` path with the pinned
  openpyxl==3.1.5, confirmed both landed with `cell.data_type == "f"` in
  the saved file (a real formula Excel will execute on open, not just
  oddly-formatted text), and confirmed the source can plausibly be AI
  output grounded in a fetched third-party webpage (Source URL) or BA-
  typed `st.data_editor` text — concrete, not hypothetical, for a tool
  moving toward SOC2-relevant use. Fixed by adding `_force_literal_text()`
  (flips any cell openpyxl classified as a formula back to type `"s"`)
  and calling it right after each function's row-write loop, before any
  column-width/number-format pass runs. Verified the fix directly: the
  same two strings round-trip through save+reload as literal text with
  the exact same visible value, and ordinary values (numbers, `-5%`,
  `@mentions`, blanks) are untouched. The corresponding CSV-export gap
  (4 call sites) is real but has no equivalent safe mechanical fix —
  logged as a new open item above rather than guessed at.
- The agent's review also considered and ruled out: a zip entry-count
  bomb (already covered by the existing size-based archive guard and the
  20MB upload cap), `.pptx` hyperlink handling (not analogous to the open
  `.docx` hyperlink gap — pptx hyperlinks are a plain run property), IPv6
  NAT64/6to4 addresses against the open SSRF-guard item (tested directly
  on Python 3.11.18: both are already blocked by `is_reserved`/
  `is_private`, so the open item's IPv6 gap, if any, is narrower than
  those two ranges), long webpage titles as document names, and markdown
  rendering of ScopeBot chat input (normal chat behavior, not a bug). All
  either matched an already-tracked item or weren't real gaps.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk`
  over `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map to a pin and vice versa; `auth`/`theme` are
  local modules; the rest is stdlib. No drift.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed
  AI-output regression to act on. `evals/latest_report.md` is still the
  same stale 2026-08-18 report, and `evals/runs.jsonl` is still empty;
  confirmed `.github/workflows/nightly_evals.yml`'s `schedule` trigger
  remains disabled (`workflow_dispatch` only, per the 2026-10-15
  decision). The already-open "Nightly Evals GitHub Action has been
  failing" item is unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (session
  scratchpad, not the repo working directory) and ran both
  `python3 -m py_compile synergyai_app.py` and
  `python3 evals/run_evals.py --dry-run` myself, both before and after
  the fix — both passed clean both times (7 fixtures loaded), no API
  calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py`; the review agent was explicitly instructed not to
  open `auth.py`/`db.py` and confirmed it didn't. No edits were made to
  either file or to `AUTH_ENABLED`/`check_access()`.

---

## 2026-11-05

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `1838435` (2026-10-22) — this is the fifteenth consecutive night reviewing
  the same unmodified file. Delegated a full independent line-by-line
  read-through (2790 lines, all chunks) to a fresh background-context agent,
  primed with the complete Open Items list and instructed to be skeptical of
  its own findings rather than flag something as "safe to fix" just because
  it looked small at first glance. It found nothing new: every candidate it
  checked closely before ruling out (a zip entry-*count* bomb distinct from
  the existing declared-uncompressed-*size* check in `_assert_safe_archive`
  — real in principle but bounded by the existing 20MB upload cap to at most
  a few hundred thousand entries, so not flagged as a new distinct gap;
  `.pptx` hyperlink handling, confirmed not analogous to the already-open
  `.docx` hyperlink-extraction gap since pptx hyperlinks are a plain run
  property already visible via `.runs`; and re-confirming the "Build/Refresh
  RTM" button has no failure path to go stale, since it's a pure local
  function with no AI call) either matched an already-tracked item or had no
  tradeoff-free fix available. No new safe-to-fix or needs-a-decision
  candidate surfaced, and no edits were made.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map to a pin and vice versa; `auth`/`theme` are
  local modules; the rest is stdlib. No drift.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report, and `evals/runs.jsonl` is still empty; confirmed
  `.github/workflows/nightly_evals.yml`'s `schedule` trigger remains disabled
  (`workflow_dispatch` only, per the 2026-10-15 decision). The already-open
  "Nightly Evals GitHub Action has been failing" item is unaffected and
  remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (session
  scratchpad, not the repo working directory) and ran both
  `python3 -m py_compile synergyai_app.py` and
  `python3 evals/run_evals.py --dry-run` against the real pinned packages
  myself — both passed clean (7 fixtures loaded), no API calls made.
- Grepped the repo for stale `otp_email.py` references: none found outside
  this log's own historical notes about its 2026-08-17 deletion.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py`; the review agent was explicitly instructed not to open
  `auth.py`/`db.py` and confirmed it didn't. No edits were made to either
  file or to `AUTH_ENABLED`/`check_access()`.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-04

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `1838435` (2026-10-22) — this is the fourteenth consecutive night reviewing
  the same unmodified file. Delegated a full independent line-by-line
  read-through (2790 lines, all four chunks) to a fresh background-context
  agent, primed with the complete Open Items list and instructed to be
  skeptical of its own findings rather than flag something as "safe to fix"
  just because it looked small at first glance. It found nothing new: every
  candidate it checked closely before ruling out (e.g. Workshop Prep's
  downloadable `.md` export embedding raw `focus_area`/notes text into
  markdown — judged the same risk class as the already-open 2026-09-12/
  2026-10-04 markdown-escaping items, not a distinct input channel; and why
  PDF embedded-image decompression is a real gap but docx/pptx aren't
  equally exposed, since `python-docx`/`python-pptx` return still-compressed
  blob bytes while `pypdf` inflates `img.data` itself) either matched an
  already-tracked item or had no tradeoff-free fix available. No new
  safe-to-fix or needs-a-decision candidate surfaced, and no edits were made.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map to a pin and vice versa; `auth`/`theme` are
  local modules; the rest is stdlib. No drift.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report; confirmed `.github/workflows/nightly_evals.yml`'s
  `schedule` trigger remains disabled (`workflow_dispatch` only, per the
  2026-10-15 decision). The already-open "Nightly Evals GitHub Action has
  been failing" item is unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (session
  scratchpad, not the repo working directory) and ran both
  `python3 -m py_compile synergyai_app.py` and
  `python3 evals/run_evals.py --dry-run` against the real pinned packages
  myself — both passed clean (7 fixtures loaded), no API calls made.
- Grepped the repo for stale `otp_email.py` references: none found outside
  this log's own historical notes about its 2026-08-17 deletion.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py`; the review agent was explicitly instructed not to open
  `auth.py`/`db.py` and confirmed it didn't. No edits were made to either
  file or to `AUTH_ENABLED`/`check_access()`.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-03

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `1838435` (2026-10-22) — this is the thirteenth consecutive night reviewing
  the same unmodified file. Delegated a full independent line-by-line
  read-through (2790 lines, all three chunks) to a fresh background-context
  agent, primed with the complete 43-item Open items list and instructed to be
  skeptical of its own findings rather than flag something as "safe to fix"
  just because it looked small at first glance. It found nothing new: every
  pattern it checked closely before ruling out (e.g. docx bold/strike/italic
  nesting order, Workshop Prep's "Drafted" metric being a 0/1 flag rather than
  a counter, long webpage titles becoming repo document names) either matched
  an already-tracked item or had no tradeoff-free fix available. No new
  safe-to-fix or needs-a-decision candidate surfaced, and no edits were made.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map to a pin and vice versa; `streamlit-authenticator`
  is used only in `auth.py` (confirmed via grep, not opened); `auth`/`theme`
  are local modules; the rest is stdlib. No drift.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report; confirmed `.github/workflows/nightly_evals.yml`'s
  `schedule` trigger remains disabled (`workflow_dispatch` only, per the
  2026-10-15 decision). The already-open "Nightly Evals GitHub Action has
  been failing" item is unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (session
  scratchpad, not the repo working directory) and ran both
  `python3 -m py_compile synergyai_app.py` and
  `python3 evals/run_evals.py --dry-run` against the real pinned packages
  myself — both passed clean (7 fixtures loaded), no API calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py`; the review agent was explicitly instructed not to open
  `auth.py`/`db.py` and confirmed it didn't. No edits were made to either
  file or to `AUTH_ENABLED`/`check_access()`.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-02

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `1838435` (2026-10-22) — this is the twelfth consecutive night reviewing the
  same unmodified file. Delegated a full independent line-by-line
  read-through (2790 lines, all three chunks) to a fresh background-context
  agent, primed with the complete 43-item Open items list and instructed to
  reconsider from scratch rather than defer to prior nights' judgment, and to
  be skeptical of its own findings rather than flag something as "safe to
  fix" just because it looked small at first glance. It read the file end to
  end and found nothing new: every notable pattern it spotted (including a
  few candidates it specifically checked closely before ruling out, e.g.
  whether `extract_pptx_with_formatting` was missing its own
  has-images/has-body-text warning — it isn't, since the generic
  end-of-function check in `extract_text_from_upload` already covers it)
  matched an already-tracked item. No new safe-to-fix or needs-a-decision
  candidate surfaced, and no edits were made.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map to a pin and vice versa; `auth`/`theme` are
  local modules; the rest is stdlib. No drift.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report; confirmed by reading `.github/workflows/nightly_evals.yml`
  directly that its `schedule` trigger remains disabled (removed 2026-10-15
  at Devarsh's request), `workflow_dispatch` only, so there is no new run to
  check. The already-open "Nightly Evals GitHub Action has been failing every
  night since 2026-08-19" item is unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (session
  scratchpad, not the repo working directory) and ran both
  `python3 -m py_compile synergyai_app.py` and
  `python3 evals/run_evals.py --dry-run` against the real pinned packages
  myself — both passed clean (7 fixtures loaded), no API calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py`; the review agent was explicitly instructed not to open
  `auth.py`/`db.py` and confirmed it didn't. No edits were made to either
  file or to `AUTH_ENABLED`/`check_access()`.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-11-01

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `1838435` (2026-10-22), so this is the eleventh consecutive night reviewing
  the same unmodified file. Delegated a full independent line-by-line
  read-through (2790 lines, all four chunks) to a fresh background-context
  fork, primed with the complete Open items list and instructed to
  reconsider from scratch rather than defer to prior nights' judgment, and
  to be skeptical of its own findings rather than flag something as
  "safe to fix" just because it looked small at first glance. It read the
  file end to end and found nothing new: every notable pattern it spotted
  matched an already-tracked item. No new safe-to-fix or needs-a-decision
  candidate surfaced.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` (via the fork's grep/AST check): all ten
  third-party imports (`PIL`, `anthropic`, `bs4`, `docx`, `openpyxl`,
  `pandas`, `pptx`, `pypdf`, `requests`, `streamlit`) map to a pin and vice
  versa; `streamlit-authenticator` is pinned but only pulled in lazily by
  `auth.py`, not drift. No drift found.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report; confirmed by reading `.github/workflows/nightly_evals.yml`
  directly that its `schedule` trigger remains disabled (removed 2026-10-15
  at Devarsh's request, `workflow_dispatch` only), so there is no new run to
  check. The already-open "Nightly Evals GitHub Action has been failing
  every night since 2026-08-19" item is unaffected and remains unresolved.
- Grepped the repo for stale `otp_email.py` references: none found outside
  this log's own historical notes about its 2026-08-17 deletion.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (session
  scratchpad, not the repo working directory) and ran both
  `python3 -m py_compile synergyai_app.py` and
  `python3 evals/run_evals.py --dry-run` against the real pinned packages
  myself — both passed clean (7 fixtures loaded), no API calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py`; the review fork was explicitly instructed not to open
  `auth.py`/`db.py` and confirmed it didn't. No edits were made to either
  file or to `AUTH_ENABLED`/`check_access()`.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-10-31

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has been unchanged since commit
  `1838435` (2026-10-22) — this is the tenth consecutive night reviewing the
  same file. Delegated a full independent line-by-line read-through (2790
  lines, all four chunks) to a fresh background-context fork, primed with the
  complete Open items list and instructed to reconsider from scratch rather
  than defer to prior nights' judgment. It read the file end to end and found
  nothing new: every notable pattern it spotted (RTM overwrite, dashboard
  counter semantics, `st.rerun()` discarding success messages, `data_editor`
  edits not written back, missing success confirmations, case-sensitive
  dedup, the three uncapped `st.text_input` fields, markdown-echoed free text
  and filenames, the dead PM dropdown, the unused "Client" field, silent-empty
  `generate_*` results, and the stale-result-after-failure pattern) matched an
  already-tracked item. No new safe-to-fix or needs-a-decision candidate
  surfaced.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map to a pin and vice versa; `auth`/`theme` are
  local modules; the rest (`os`, `io`, `re`, `html`, `base64`, `socket`,
  `ipaddress`, `zipfile`, `urllib`, `datetime`) is stdlib. No drift.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report; confirmed by reading `.github/workflows/nightly_evals.yml`
  directly that its `schedule` trigger remains disabled (removed 2026-10-15
  at Devarsh's request, `workflow_dispatch` only), so there is no new run to
  check. The already-open "Nightly Evals GitHub Action has been failing every
  night since 2026-08-19" item is unaffected and remains unresolved.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (outside the
  repo working directory) and ran both `python3 -m py_compile
  synergyai_app.py` and `python3 evals/run_evals.py --dry-run` against the
  real pinned packages myself — both passed clean (7 fixtures loaded), no API
  calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py`; the review fork was explicitly instructed not to open
  `auth.py`/`db.py` and confirmed it didn't. No edits were made to either
  file or to `AUTH_ENABLED`/`check_access()`.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-10-30

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has been unchanged since commit
  `1838435` (2026-10-22) — this is the ninth consecutive night reviewing the
  same file. Delegated a full independent line-by-line read-through (2790
  lines, full file) to a fresh background-context fork, primed with the
  complete Open items list and instructed to reconsider from scratch rather
  than defer to prior nights' judgment, and to flag anything new as either
  "safe to fix now" or "needs a decision." It read the file end to end and
  found nothing new: every notable pattern it spotted matched an
  already-tracked item. No new safe-to-fix or needs-a-decision candidate
  surfaced.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): all ten third-party imports (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) map to a pin and vice versa; `auth`/`theme` are
  local modules; the rest (`os`, `io`, `re`, `html`, `base64`, `socket`,
  `ipaddress`, `zipfile`, `urllib`, `datetime`) is stdlib. No drift.
- Read `evals/LEARNED.md`: still "No entries yet" — no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report; the Nightly Evals Action's `schedule` trigger remains
  disabled per the already-open "Nightly Evals GitHub Action has been
  failing every night" item, so there is no new run to check. Nothing new to
  action.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (session
  scratchpad, not the repo working directory) and ran both
  `python3 -m py_compile synergyai_app.py` and
  `python3 evals/run_evals.py --dry-run` against the real pinned packages
  myself — both passed clean (7 fixtures loaded), no API calls made.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  analyzed tonight beyond the one-line definitions already visible in
  `synergyai_app.py`; the review fork was explicitly instructed not to open
  `auth.py`/`db.py` and confirmed it didn't. No edits were made to either
  file or to `AUTH_ENABLED`/`check_access()`.

No new items added to the Open items list tonight — nothing surfaced that
wasn't already tracked above.

---

## 2026-10-29

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `1838435` (2026-10-22), so this is the eighth consecutive night reviewing
  the same unmodified file. Rather than reviewing it solely myself, delegated
  a full independent read-through to a fresh background agent, primed with
  the complete Open items list and explicitly instructed to reconsider each
  item from scratch rather than defer to prior nights' judgment, to look for
  anything genuinely new, and not to re-raise anything already tracked. It
  read all 2790 lines directly in six sequential chunks, additionally pulled
  the actual `python-pptx==1.0.2` wheel to verify a hypothesis about
  horizontally-merged PPTX table cells (confirmed non-issue: PowerPoint's
  OOXML model only stores text once, on the merge-origin cell, unlike the
  already-tracked `.docx` table-dedup gap), and reconsidered two backlog
  items that looked like possible one-line fixes on the surface:
  - "Three `st.text_input` fields have no `max_chars`" — confirmed this
    still needs a per-field judgment call (a project/client name wants a
    short cap, a URL wants a much longer one; neither should just reuse
    `MAX_CHARS=15000`), so left open as-is.
  - "New project names deduplicated case-sensitively" — confirmed the
    project-name site alone is a genuine one-line fix, but it's explicitly
    twinned in the backlog with the document-repository-filename dedup
    (which is not a one-line fix, touching several lookup sites). Fixing
    only the easy half tonight would leave the app inconsistent — one dedup
    path case-insensitive, the mechanically identical one elsewhere still
    case-sensitive — so both stay grouped and deferred together rather than
    cherry-picked.
  No new finding and no backlog item was judged safe to act on unilaterally.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): every import (`PIL`, `anthropic`, `bs4`,
  `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`, `requests`, `streamlit`)
  maps to a pin and vice versa; `auth`/`theme` are local modules, the rest
  (`os`, `io`, `re`, `html`, `base64`, `socket`, `ipaddress`, `zipfile`,
  `urllib`, `datetime`) are stdlib. No drift.
- Grepped the repo for stale `otp_email.py` references: none found outside
  this log's own historical notes about its 2026-08-17 deletion.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report; the Nightly Evals Action's
  `schedule` trigger remains disabled (removed 2026-10-15 at Devarsh's
  request, `workflow_dispatch` only, confirmed by reading the workflow file
  directly tonight), so there is no new run to check. The already-open
  "Nightly Evals GitHub Action has been failing every night since
  2026-08-19" item is unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the one-line `AUTH_ENABLED = True` /
  `check_access()` definitions already visible in `synergyai_app.py`; the
  review agent was explicitly instructed not to open `auth.py`/`db.py` and
  confirmed it didn't. No edits were made to either file or to
  `AUTH_ENABLED`/`check_access()`.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (session
  scratchpad, not the repo working directory) and ran both
  `python3 -m py_compile synergyai_app.py` and
  `python3 evals/run_evals.py --dry-run` against the real pinned packages
  myself — both passed clean, no API calls made (7 fixtures loaded).

---

## 2026-10-28

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `1838435` (2026-10-22), so this is the seventh consecutive night reviewing
  the same unmodified file. Read all 2790 lines myself directly, sequentially
  in four chunks (1-700, 701-1400, 1401-2100, 2101-2790), cross-checking every
  function and render block against the full Open items list — found no
  safe-fix candidate and no new open-item candidate. Everything notable
  matched an already-tracked item (RTM overwrite, dashboard counter
  semantics across stories/documents/test cases/glossary/workshop-prep,
  markdown-echoed free text and filenames, the three uncapped
  `st.text_input` fields, the `generate_*`/RTM silent-empty-result and
  no-success-confirmation gaps, the stale-result-after-failure pattern,
  `data_editor` edits not written back for Stories/Test Cases/Glossary/RTM,
  `st.rerun()` discarding success messages, case-sensitive dedup for both
  project names and repository filenames, the SSRF guard's two confirmed
  unblocked IPv4 ranges, the PM module's dead "Select Project to View"
  dropdown, and the already-open item on `.docx`/`.pptx` header/footer/
  master/layout content never being read). Specifically re-traced
  `fetch_url_text`'s redirect for/else loop and title fallback (confirmed
  the 2026-10-20 fix is intact — both no-title paths and the HTML `<title>`
  fallback use `current`, not `url`), the zip-bomb archive guard, RTM
  fuzzy-matching, and the chat-history merge/windowing in
  `_recent_chat_messages` — all consistent with already-documented behavior.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): every import (`PIL`, `anthropic`, `bs4`,
  `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`, `requests`, `streamlit`)
  maps to a pin and vice versa; `streamlit-authenticator` is pinned but not
  directly imported (pulled in lazily by `auth.py`) — not drift. `auth`/
  `theme` are local modules, the rest (`os`, `io`, `re`, `html`, `base64`,
  `socket`, `ipaddress`, `zipfile`, `urllib`, `datetime`) are stdlib. No
  drift.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report; confirmed by reading
  `.github/workflows/nightly_evals.yml` directly that its `schedule`
  trigger remains disabled (removed 2026-10-15 at Devarsh's request,
  `workflow_dispatch` only), so there is no new run to check. The
  already-open "Nightly Evals GitHub Action has been failing every night
  since 2026-08-19" item is unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the one-line `AUTH_ENABLED = True` /
  `check_access()` definitions already visible in `synergyai_app.py`; no
  edits were made to either file or to `AUTH_ENABLED`/`check_access()`.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (session
  scratchpad, not the repo working directory) and ran both
  `python3 -m py_compile synergyai_app.py` and
  `python3 evals/run_evals.py --dry-run` against the real pinned packages
  — both passed clean, no API calls made.

---

## 2026-10-27

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `1838435` (2026-10-22), so this is the sixth consecutive night reviewing
  the same unmodified file. Read all 2790 lines myself directly, sequentially
  in four chunks (1-700, 701-1400, 1401-2100, 2101-2790), cross-checking every
  function and render block against the full Open items list — found no
  safe-fix candidate and no new open-item candidate. Everything notable
  matched an already-tracked item (RTM overwrite, dashboard counter
  semantics across stories/documents/test cases/glossary/workshop-prep,
  markdown-echoed free text and filenames, the three uncapped
  `st.text_input` fields, the `generate_*`/RTM silent-empty-result and
  no-success-confirmation gaps, the stale-result-after-failure pattern,
  `data_editor` edits not written back for Stories/Test Cases/Glossary/RTM,
  `st.rerun()` discarding success messages, case-sensitive dedup for both
  project names and repository filenames, the SSRF guard's two confirmed
  unblocked IPv4 ranges, the PM module's dead "Select Project to View"
  dropdown, and the already-open item on `.docx`/`.pptx` header/footer/
  master/layout content never being read). Specifically re-traced
  `fetch_url_text`'s
  redirect for/else loop, the zip-bomb archive guard, RTM fuzzy-matching,
  and the chat-history merge/windowing in `_recent_chat_messages` — all
  consistent with already-documented behavior.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): every import (`PIL`, `anthropic`, `bs4`,
  `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`, `requests`, `streamlit`)
  maps to a pin and vice versa; `streamlit-authenticator` is pinned but not
  directly imported (pulled in lazily by `auth.py`) — not drift. `auth`/
  `theme` are local modules, the rest (`os`, `io`, `re`, `html`, `base64`,
  `socket`, `ipaddress`, `zipfile`, `urllib`, `datetime`) are stdlib. No
  drift.
- Grepped the repo for stale `otp_email.py` references: none found outside
  this log's own historical notes about its 2026-08-17 deletion.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report; the Nightly Evals Action's
  `schedule` trigger remains disabled (removed 2026-10-15 at Devarsh's
  request, `workflow_dispatch` only, confirmed by reading the workflow file
  directly tonight), so there is no new run to check. The already-open
  "Nightly Evals GitHub Action has been failing every night since
  2026-08-19" item is unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the one-line `AUTH_ENABLED = True` /
  `check_access()` definitions already visible in `synergyai_app.py`; no
  edits were made to either file or to `AUTH_ENABLED`/`check_access()`.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (session
  scratchpad, not the repo working directory) and ran both
  `python3 -m py_compile synergyai_app.py` and
  `python3 evals/run_evals.py --dry-run` against the real pinned packages
  — both passed clean, no API calls made.

---

## 2026-10-26

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `1838435` (2026-10-22), so this is the fifth consecutive night reviewing
  the same unmodified file. Read all 2790 lines myself directly,
  sequentially in four chunks (1-700, 701-1400, 1401-2100, 2101-2790),
  cross-checking every function and render block against the full Open
  items list — rather than delegating to a background agent — and found
  no safe-fix candidate and no new open-item candidate. Everything notable
  matched an already-tracked item (RTM overwrite, dashboard counter
  semantics across stories/documents/test cases/glossary/workshop-prep,
  markdown-echoed free text and filenames, the three uncapped
  `st.text_input` fields, the `generate_*`/RTM silent-empty-result and
  no-success-confirmation gaps, the stale-result-after-failure pattern,
  `data_editor` edits not written back for Stories/Test Cases/Glossary/RTM,
  `st.rerun()` discarding success messages, case-sensitive dedup for both
  project names and repository filenames, the SSRF guard's two confirmed
  unblocked IPv4 ranges, and the PM module's dead "Select Project to View"
  dropdown). Also specifically checked the chat failure-reply path
  (~line 2776-2790, `is_error` handling) and the Workshop Prep dashboard
  metric (~line 1832, shows 0/1 presence rather than a count) — both
  consistent with already-documented behavior, not new findings.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): every import (`PIL`, `anthropic`, `bs4`,
  `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`, `requests`, `streamlit`)
  maps to a pin and vice versa; `streamlit-authenticator` is pinned but not
  directly imported (pulled in lazily by `auth.py`) — not drift. `auth`/
  `theme` are local modules, the rest (`os`, `io`, `re`, `html`, `base64`,
  `socket`, `ipaddress`, `zipfile`, `urllib`, `datetime`) are stdlib. No
  drift.
- Grepped the repo for stale `otp_email.py` references: none found outside
  this log's own historical notes about its 2026-08-17 deletion.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report; the Nightly Evals Action's
  `schedule` trigger remains disabled (removed 2026-10-15 at Devarsh's
  request, `workflow_dispatch` only), so there is no new run to check. The
  already-open "Nightly Evals GitHub Action has been failing every night
  since 2026-08-19" item is unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the one-line `AUTH_ENABLED = True` /
  `check_access()` definitions already visible in `synergyai_app.py`; no
  edits were made to either file or to `AUTH_ENABLED`/`check_access()`.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (session
  scratchpad, not the repo working directory) and ran both
  `python3 -m py_compile synergyai_app.py` and
  `python3 evals/run_evals.py --dry-run` against the real pinned packages
  — both passed clean, no API calls made.

---

## 2026-10-25

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` has not changed since commit
  `1838435` (2026-10-22), so this is the fourth consecutive night reviewing
  the same unmodified file. Read all 2790 lines myself directly, sequentially
  in six chunks (1-500, 501-1000, 1001-1500, 1501-2000, 2001-2500, 2501-2790),
  cross-checking every function and render block against the full Open items
  list — rather than delegating to a background agent as the last three
  nights did — and found no safe-fix candidate and no new open-item
  candidate. Everything notable matched an already-tracked item (RTM
  overwrite, dashboard counter semantics, markdown-echoed free text and
  filenames, the three uncapped `st.text_input` fields, the `generate_*`/RTM
  silent-empty-result and no-success-confirmation gaps, the stale-result-
  after-failure pattern across all 9 now-tracked panels, `data_editor` edits
  not written back for Stories/Test Cases/Glossary/RTM, `st.rerun()`
  discarding success messages, case-sensitive dedup for both project names
  and repository filenames, the SSRF guard's two confirmed unblocked IPv4
  ranges, and the PM module's dead "Select Project to View" dropdown).
  Traced through `fetch_url_text`'s redirect loop, the zip-bomb archive
  guard, RTM fuzzy-matching (`_label_overlap`/`build_rtm_rows`),
  `_blank_or_value`'s NaN/list/dict handling, chat-history windowing and
  merging (`_recent_chat_messages`), and the docx/pptx/PDF extraction and
  image-description paths (including the 2026-10-22 comment/annotation-
  masking fix) and found all of it correct on inspection, no regressions.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via a direct AST scan (`ast.walk` over
  `Import`/`ImportFrom` nodes): every import (`PIL`, `anthropic`, `bs4`,
  `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`, `requests`, `streamlit`)
  maps to a pin and vice versa; `streamlit-authenticator` is pinned but not
  directly imported (pulled in lazily by `auth.py`, per the file's own
  top-of-file comment) — not drift. `auth`/`theme` are local modules, the
  rest (`os`, `io`, `re`, `html`, `base64`, `socket`, `ipaddress`,
  `zipfile`, `urllib`, `datetime`) are stdlib. No drift.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report; the Nightly Evals Action's
  `schedule` trigger remains disabled (removed 2026-10-15 at Devarsh's
  request, `workflow_dispatch` only), so there is no new run to check. The
  already-open "Nightly Evals GitHub Action has been failing every night
  since 2026-08-19" item is unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the one-line `AUTH_ENABLED = True` /
  `check_access()` definitions already visible in the lines of
  `synergyai_app.py` read above; no edits were made to either file or to
  `AUTH_ENABLED`/`check_access()`.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (session
  scratchpad, not the repo working directory) and ran both
  `python3 -m py_compile synergyai_app.py` and
  `python3 evals/run_evals.py --dry-run` against the real pinned packages
  — both passed clean, no API calls made.

---

## 2026-10-24

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. Delegated tonight's full-file review to a background
  agent, primed with the complete Open items list (as it stood before
  tonight, 60+ items) and instructed not to re-raise any of them, not to
  open `auth.py`/`db.py`, and not to make any edits itself (findings-only,
  so I could decide and apply fixes myself). It read all 2790 lines of
  `synergyai_app.py` fresh across six sequential passes (1-500, 501-1000,
  1001-1500, 1501-2000, 2001-2500, 2501-2790) and returned no safe-fix
  candidate and no new open-item candidate — everything notable it saw
  matched an already-tracked item (RTM overwrite, dashboard counter
  semantics, markdown-echoed text, uncapped `st.text_input` fields,
  `generate_*` silent-empty-result gaps, stale-result-after-failure
  pattern, `data_editor` edits not written back, `st.rerun()` discarding
  success messages, case-sensitive dedup, SSRF guard gaps, the PM module's
  dead dropdown). It also traced through the redirect for/else loop in
  `fetch_url_text`, the zip-bomb guard ordering, RTM fuzzy-matching,
  `_blank_or_value`'s edge-case handling, chat-history windowing, and the
  docx/pptx/PDF image-extraction paths (including the 2026-10-22
  comment/annotation-masking fix) and ruled all of it correct on
  inspection, with no regressions.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (the review
  agent did the same pass separately): every import (`PIL`, `anthropic`,
  `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`, `requests`,
  `streamlit`) maps to a pin and vice versa; `auth`/`theme` are local
  modules, the rest (`os`, `io`, `re`, `html`, `base64`, `socket`,
  `ipaddress`, `zipfile`, `urllib`, `datetime`) are stdlib. No drift.
- Grepped the repo for stale `otp_email.py` references per the standing
  task instructions: none found outside this log's own historical notes
  about its 2026-08-17 deletion.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report; the Nightly Evals Action's
  `schedule` trigger remains disabled (`workflow_dispatch` only), so
  there is no new run to check. The already-open "Nightly Evals GitHub
  Action has been failing every night since 2026-08-19" item is
  unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight beyond the review agent's required read-through of
  `synergyai_app.py` itself (it was instructed not to open `auth.py`/
  `db.py` and confirmed it didn't); no edits were made to either file or
  to `AUTH_ENABLED`/`check_access()`.
- Ran `python3 -m py_compile synergyai_app.py` myself as a sanity check
  even though no code change was made tonight — passed clean. The review
  agent separately ran `python3 evals/run_evals.py --dry-run` against a
  scratch venv built from `requirements.txt` (no deps pre-installed in
  this container) — also passed clean, no API calls made.

---

## 2026-10-23

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. Delegated tonight's full-file review to a
  background agent, primed with the complete Open items list (as it
  stood before tonight) and instructed not to re-raise any of them and
  not to open `auth.py`/`db.py`. It read all 2790 lines of
  `synergyai_app.py` fresh across six sequential passes (1-500, 500-1000,
  1000-1500, 1500-2000, 2000-2500, 2500-2790) and returned no safe-fix
  candidate and no new open-item candidate — everything notable it saw
  matched an already-tracked item (RTM-overwrite, dashboard counter
  semantics, markdown-echoed text, the three uncapped `st.text_input`
  fields, the six silent-empty-result `generate_*`/RTM sites, the
  stale-result-after-failure pattern, `data_editor` edits not written
  back, `st.rerun()` discarding success messages, case-sensitive dedup).
  It also explicitly re-verified the three most recent production fixes
  (2026-10-19 pptx picture-placeholder fix, 2026-10-20 redirect-title
  fix, 2026-10-22 comment/annotation-masking fix) are intact and
  un-regressed, and checked several other code paths (archive/SSRF
  guards, chat-history windowing, RTM fuzzy matching, `_blank_or_value`,
  the project-removal loop, MoSCoW sort mapping) that it ruled out as
  correct on inspection.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan: every
  import (`PIL`, `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`,
  `pptx`, `pypdf`, `requests`, `streamlit`) maps to a pin and vice versa;
  `auth`/`theme` are local modules, the rest (`os`, `io`, `re`, `html`,
  `base64`, `socket`, `ipaddress`, `zipfile`, `urllib`, `datetime`) are
  stdlib. No drift.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report; the Nightly Evals Action's
  `schedule` trigger remains disabled (removed 2026-10-15 at Devarsh's
  request, `workflow_dispatch` only), so there is no new run to check.
  The already-open "Nightly Evals GitHub Action has been failing every
  night since 2026-08-19" item is unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or analyzed tonight; the review agent was instructed not to
  open `auth.py`/`db.py` either and confirmed it didn't.
- Ran `python3 -m py_compile synergyai_app.py` as a sanity check even
  though no code change was made tonight — passed clean. No eval
  dry-run needed since `synergyai_app.py` was not modified.

---

## 2026-10-22

**Committed**

- `1838435` Fix no-extractable-text warning being masked by comment/
  annotation-only content.

**Worth knowing**

- `extract_pdf_with_annotations()` (~line 894) and
  `extract_docx_with_formatting()` (~line 784) each append reviewer
  comments/annotations into the same text variable (`text`/`body_text`)
  they later return, and the "no extractable text found" warning checked
  that final, enriched variable. So a scanned/image-only PDF, or an empty
  `.docx`, carrying even one sticky-note comment (e.g. "please review
  section 3") never triggered the warning — the comment text alone made
  `.strip()` truthy, even though the document's actual page/body content
  was empty. Fixed by capturing a `has_body_text` flag right after the
  page/paragraph text is assembled (before comments are appended) and a
  `has_images` flag only set when `describe_images_with_vision()` actually
  returned descriptions, then checking `not (has_body_text or has_images)`
  instead of the final enriched text. Images still legitimately count as
  content (a scanned PDF whose pages get AI-described isn't "empty"), only
  comments/annotations no longer mask emptiness. `extract_text_from_upload`'s
  generic empty-check (~line 1147) now skips `"docx"` the same way it
  already skipped `"pdf"`, since both functions now own their own check
  internally; `.pptx` is unaffected (no comment-extraction path there, so
  its existing check was already correct) and still goes through the
  generic path.
- Verified directly, not taken on a review agent's word: read both
  functions and the generic check end to end before writing the fix; built
  three throwaway fixtures in the scratchpad (a PDF with one sticky-note
  annotation and no page text, a `.docx` with one Word comment and only a
  whitespace run, and a normal PDF with real text plus an annotation) and
  ran the actual functions against each, with `st.warning` wired to print
  via `evals/streamlit_shim.py`. Before the fix: the annotation-only PDF
  and comment-only `.docx` both produced no warning (bug reproduced).
  After the fix: both correctly warn, and the normal PDF with real text
  plus an annotation still produces no warning (no regression on the
  ordinary case). Confirmed the pre-fix behavior by `git stash`/`stash pop`
  around the same test script rather than trusting memory of the diff.
- Delegated tonight's full-file review to a background agent, primed with
  the complete 43-item Open items list (as it stood before tonight) and
  instructed not to re-raise any of them and not to open `auth.py`/`db.py`.
  It read all 2771 lines fresh across six sequential passes and returned
  one new finding (the fix above, reported as a "safe fix candidate") and
  no new open-item candidates — it explicitly said it looked for more
  (CSV/XLSX edge cases, dashboard metric semantics, redirect/SSRF loop
  logic, chat merge logic, RTM fuzzy-matching, data_editor/session-state
  interactions, file-extension parsing) and either found them already
  covered by an existing open item or the existing handling correct.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (the review
  agent also did this pass separately, including the reverse direction —
  every pin is actually used): every import (`PIL`, `anthropic`, `bs4`,
  `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`, `requests`, `streamlit`)
  maps to a pin and vice versa; `streamlit-authenticator` is pinned but
  not directly imported in `synergyai_app.py`, which matches the file's
  own top-of-file comment that `auth.py` pulls it in lazily — not drift.
  `auth`/`theme` are local modules, the rest (`os`, `io`, `re`, `html`,
  `base64`, `socket`, `ipaddress`, `zipfile`, `urllib`, `datetime`) are
  stdlib. No drift.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report; the Nightly Evals Action's
  `schedule` trigger remains disabled (removed 2026-10-15 at Devarsh's
  request, `workflow_dispatch` only), so there is no new run to check.
  The already-open "Nightly Evals GitHub Action has been failing every
  night since 2026-08-19" item is unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight; the review agent was instructed not to open
  `auth.py`/`db.py` either and confirmed it didn't.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.17, session scratchpad, not the repo working directory) to run
  `py_compile` and `evals/run_evals.py --dry-run` against the real pinned
  packages, both before and after the fix — both passed clean.

---

## 2026-10-21

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. Delegated tonight's full-file review to a
  background agent, primed with the complete Open items list (as it
  stood before tonight — 55+ items) and instructed not to re-raise any
  of them and not to open `auth.py`/`db.py`. It read all 2771 lines of
  `synergyai_app.py` fresh across five sequential passes (lines 1-500,
  500-1000, 1000-1500, 1500-2000, 2000-2500, 2500-2771), checked every
  AI-call function, every file-parsing/extraction path, every tab's
  render block, and the main navigation block, and came back with no
  new safe-to-fix bug and no new open-items candidate. It re-verified
  the two most recent production fixes are intact and un-regressed: the
  pptx `isinstance(shape, PptxPicture)` check (~line 975) and
  `fetch_url_text`'s three no-title fallbacks returning `current`
  instead of `url` (~lines 1249, 1251, 1264). A handful of things it
  looked at during the read and explicitly ruled out as not bugs: the
  `for`/`else` loop in `fetch_url_text`, `_blank_or_value`'s handling of
  `0`/`False` story fields together with openpyxl's type handling, the
  PDF-encrypted-with-empty-password path, and the zip-bomb guard's
  ordering — all read as correct on close inspection.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (the review
  agent also did this pass separately): every import (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) maps to a pin and vice versa; `auth`/`theme`
  are local modules, the rest (`os`, `io`, `re`, `html`, `base64`,
  `socket`, `ipaddress`, `zipfile`, `urllib`, `datetime`) are stdlib. No
  drift.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report; the Nightly Evals Action's
  `schedule` trigger remains disabled (removed 2026-10-15 at Devarsh's
  request, `workflow_dispatch` only), so there is no new run to check.
  The already-open "Nightly Evals GitHub Action has been failing every
  night since 2026-08-19" item is unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or analyzed tonight; the review agent was instructed not to
  open `auth.py`/`db.py` either and confirmed it didn't.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11, session scratchpad, not the repo working directory) to run
  `py_compile` and `evals/run_evals.py --dry-run` against the real
  pinned packages, not just a syntax check — both passed clean on the
  unmodified code.

---

## 2026-10-20

**Committed**

- `2d61abf` Fix fetch_url_text's no-title fallback using pre-redirect URL
  instead of final URL.

**Worth knowing**

- `fetch_url_text()` (~line 1186) follows redirects by hand into a loop
  variable `current`, reassigned to each hop's destination, and fetches/
  SSRF-checks against `current` throughout. But all three no-title
  fallback paths (text/plain decode at ~1249, its UTF-8 retry at ~1251,
  and the HTML `<title>` fallback at ~1264) returned the original `url`
  parameter instead of `current`. A Source URL that redirects (e.g. a
  301 to a page with no `<title>` tag) got its document-repository entry
  labeled `[URL] <the address the BA typed>` instead of the page the
  content actually came from — a traceability/cosmetic mislabel, not a
  content or security bug (the fetched *content* was always correct;
  `_assert_public_url`'s SSRF check already runs against `current` on
  every hop, untouched by this fix). Single caller (~line 1983), a plain
  two-value unpack, so no other code path is affected by swapping the
  fallback value.
- Delegated tonight's full-file review to a background agent, primed
  with the complete 43-item Open items list and instructed not to
  re-raise any of them and not to open `auth.py`/`db.py`. It read all
  2771 lines fresh in sequential passes and returned one new finding
  (the fix above) plus one explicitly ruled-out candidate (a stale
  `st.multiselect` selection after a repository document is removed —
  reproduced with `streamlit.testing.v1.AppTest` and confirmed Streamlit
  drops the stale selection cleanly on the next rerun, no crash). I
  independently re-verified the title-fallback finding myself before
  acting: read the exact code at lines 1186-1267 directly, then wrote my
  own standalone repro (monkeypatching `requests.get` to simulate a
  redirect to a page with no title, bypassing `_assert_public_url` since
  there's no DNS in this sandbox) and confirmed the bug before the fix
  and the correct behavior after, independent of the agent's own test
  scripts.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via a direct AST scan: every import
  (`PIL`, `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`,
  `pypdf`, `requests`, `streamlit`) maps to a pin and vice versa;
  `auth`/`theme` are local modules, the rest are stdlib. No drift.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report; the Nightly Evals Action's
  `schedule` trigger remains disabled (removed 2026-10-15 at Devarsh's
  request, `workflow_dispatch` only), so there is no new run to check.
  The already-open "Nightly Evals GitHub Action has been failing every
  night since 2026-08-19" item is unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or analyzed tonight; the review agent was instructed not to
  open `auth.py`/`db.py` either and confirmed it didn't.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv in the
  session scratchpad (not the repo working directory) to run
  `py_compile` and `evals/run_evals.py --dry-run` against the real
  pinned packages, both before and after the fix — both passed clean.

---

## 2026-10-19

**Committed**

- `74c7ddc` Fix .pptx embedded images in picture placeholders never
  reaching vision description.

**Worth knowing**

- `extract_pptx_with_formatting()` matched `shape.shape_type == 13`
  (`MSO_SHAPE_TYPE.PICTURE`) to find embedded images, but python-pptx
  gives a picture inserted into a slide's picture/content placeholder
  (the common "click icon to add picture" layout slot) `shape_type` 14
  (`PLACEHOLDER`) instead, so it fell through and was silently skipped —
  no error, no warning, just absent from what the vision model ever saw.
  `PlaceholderPicture` is a genuine subclass of `Picture` in python-pptx,
  so swapping the check to `isinstance(shape, Picture)` catches both
  kinds while still excluding movie/media shapes (which don't descend
  from `Picture`). Verified, not just read: built two throwaway `.pptx`
  fixtures in the scratchpad (one free-floating picture only; one
  placeholder picture + one free-floating picture) and ran the actual
  function against both, stubbing out the vision call to count how many
  images reached it. Before the fix: 0/1 and 1/2. After: 1/1 and 2/2.
  This is a different gap from the already-open "docx/pptx header/
  footer/master/layout content never read" item — these pictures are on
  the slide body itself, in the area the extractor already walks; they
  just weren't being recognized as pictures.
- Delegated tonight's full-file review to a background agent, primed
  with the complete 48-item Open items list and instructed not to
  re-raise any of them and not to open `auth.py`/`db.py`. It returned
  two new findings (the pptx fix above, and the `st.rerun()`-discards-
  success-messages item newly added above). I independently re-verified
  both myself before acting: re-read the exact code at ~line 974 and ran
  my own before/after test against the agent's fixtures for the pptx
  fix (reproducing its reported counts exactly), and separately
  confirmed the `st.rerun()` call sites and the three line ranges named
  in the new open item by reading them directly. No other new findings
  — everything else it looked at matched an already-tracked item.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via a direct AST scan: every import
  (`PIL`, `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`,
  `pypdf`, `requests`, `streamlit`) maps to a pin and vice versa;
  `auth`/`theme` are local modules, the rest are stdlib. No drift.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report; the Nightly Evals Action's
  `schedule` trigger remains disabled (removed 2026-10-15 at Devarsh's
  request, `workflow_dispatch` only), so there is no new run to check.
  The already-open "Nightly Evals GitHub Action has been failing every
  night since 2026-08-19" item is unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or analyzed tonight; the review agent was instructed not to
  open `auth.py`/`db.py` either and confirmed it didn't.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.17) in the session scratchpad (not the repo working directory) to
  run `py_compile` and `evals/run_evals.py --dry-run` against the real
  pinned packages, both before and after the fix — both passed clean.

---

## 2026-10-18

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` still unchanged since `c908620`
  (2026-10-11) and had six consecutive clean/near-clean reviews since
  then (10-12, 10-13, 10-15, 10-16, 10-17 clean; 10-14 found the
  `max_chars` item). Tonight's seventh review, by a background agent
  given a full fresh end-to-end read of all 2770 lines (five sequential
  passes) with instructions not to re-raise any of the 42 already-open
  items and not to open `auth.py`/`db.py`, came back with no new
  fix-now bug and two new decision-needed extensions of existing open
  items (above — both independently re-verified directly against the
  code myself, not taken on the agent's word, by reading lines
  2045-2070 and 2555-2595 before logging).
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via AST scan (the review agent
  also did this pass separately): every import (`PIL`, `anthropic`,
  `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`, `requests`,
  `streamlit`) maps to a pin and vice versa; `auth`/`theme` are local
  modules, the rest are stdlib. No drift.
- Read `evals/LEARNED.md`: still no entries. `evals/latest_report.md` is
  still the same stale 2026-08-18 report — the Nightly Evals Action's
  `schedule` trigger remains disabled (removed 2026-10-15 at Devarsh's
  request, `workflow_dispatch` only), so there is no new run to check.
  The already-open "Nightly Evals GitHub Action has been failing every
  night since 2026-08-19" item is unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight; the review agent was instructed not to open
  `auth.py`/`db.py` either and confirmed it didn't.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.17) in the session scratchpad (not the repo working directory) to
  run `py_compile` and `evals/run_evals.py --dry-run` against the real
  pinned packages, not just a syntax check — both passed clean on the
  unmodified code.

---

## 2026-10-17

**Committed**

Nothing committed tonight.

**Worth knowing**

- No code change made. `synergyai_app.py` still unchanged since `c908620`
  (2026-10-11) — tonight's review (a background agent given the full
  current open-items list and instructed not to re-raise any of them or
  open `auth.py`/`db.py`) read all ~2770 lines fresh across four passes
  and came back clean: no new safe-to-fix bug. It did surface one
  low-confidence candidate, deliberately not promoted to the open-items
  list: `chat_with_bot()` (~line 1776) and the chat UI keep a single
  global chat history shared across all projects rather than scoped per
  project, so a user who switches projects mid-conversation keeps prior
  turns about the old project in context alongside a `context_note` that
  now describes the new one. Not logged as a tracked item because the
  agent itself wasn't confident this is unwanted — ScopeBot's own system
  prompt frames it as a general-purpose BA/PM assistant, not strictly
  project-scoped, so this may be intentional rather than a gap. Noting it
  here in case the pattern recurs on a future pass and turns out to be
  real.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via a direct AST scan: every import
  (`PIL`, `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`,
  `pypdf`, `requests`, `streamlit`) maps to a pin and vice versa;
  `auth`/`theme` are local modules, the rest are stdlib. No drift.
- Read `evals/LEARNED.md`: still no entries. `evals/latest_report.md` is
  still the same stale 2026-08-18 report — the Nightly Evals Action's
  `schedule` trigger remains disabled (removed 2026-10-15 at Devarsh's
  request, `workflow_dispatch` only), so there is no new run to check.
  The already-open "Nightly Evals GitHub Action has been failing every
  night since 2026-08-19" item is unaffected and remains unresolved.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight; the review agent was instructed not to open
  `auth.py`/`db.py` either and confirmed it didn't.
- Installed `requirements.txt` into a scratch venv (Python 3.11.17, this
  environment's fresh container had no pre-installed deps) to run
  `py_compile` and `evals/run_evals.py --dry-run` against the real pinned
  packages, not just a syntax check — both passed clean on the unmodified
  code.

---

## 2026-10-16

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` hasn't changed since `c908620`
  (2026-10-11) and had five consecutive clean/near-clean reviews since then
  (10-12, 10-13, 10-15 clean; 10-14 found the still-open `max_chars` item
  above) — tonight's sixth review, by a background agent given a full fresh
  read of all 2770 lines and primed with the current 42-item Open items
  list with instructions not to re-raise any of them and not to open
  `auth.py`/`db.py`, came back clean: no new fix-now bug and no new
  decision-needed item. It explicitly re-traced several of the standing
  items (stale editors not written back, truncated-context slots,
  unescaped filenames/titles, SSRF guard gaps, PDF/docx/pptx extraction
  limits, the dead "client" field, the `clear_on_submit` form issue) and
  confirmed each still maps onto an existing tracked item rather than
  reporting it as new. It also re-confirmed the 2026-10-11
  `_blank_or_value` fix for 0/False story fields is still intact
  (`generate_test_cases`, ~line 1541-1570).
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` myself via a direct AST scan (not just the
  review agent's pass): every import (`PIL`, `anthropic`, `bs4`, `docx`,
  `openpyxl`, `pandas`, `pptx`, `pypdf`, `requests`, `streamlit`) maps to a
  pin and vice versa; `auth`/`theme` are local modules, the rest (`os`,
  `io`, `re`, `html`, `base64`, `socket`, `ipaddress`, `zipfile`,
  `urllib`, `datetime`) are stdlib. No drift.
- Did not check the Nightly Evals GitHub Action tonight: its `schedule`
  trigger was removed on 2026-10-15 at Devarsh's explicit request
  (`workflow_dispatch` only now), so there is no new automatic run to
  check against last night's. The already-open "Nightly Evals GitHub
  Action has been failing every night since 2026-08-19" item above is
  unaffected by this and remains unresolved.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report, for the same reason as every
  prior night covered by this item (no eval run has actually scored a
  fixture since then, and the Action's "Commit results" step is skipped
  whenever the harness step fails — now additionally moot while the
  schedule is disabled).
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight, per standing instructions; the review agent was
  explicitly instructed not to open `auth.py`/`db.py` either and confirmed
  it didn't.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.17) in the session scratchpad (not the repo working directory) to
  run `py_compile` and `evals/run_evals.py --dry-run` against the real
  pinned packages — both passed clean on the unmodified code.

---

## 2026-10-15 (later same day — Devarsh's own request, not the nightly routine)

**Committed**

- Removed the `schedule` trigger from `.github/workflows/nightly_evals.yml`
  at Devarsh's explicit request ("stop nightly jobs"), per that day's
  nightly entry below. `workflow_dispatch` was kept so the job can still be
  run manually from the Actions tab. The already-open "Nightly Evals
  GitHub Action has been failing every night since 2026-08-19" item above
  is still valid and unresolved — this just stops it from running
  automatically while that's true; it has not been removed from the Open
  items list.
- Devarsh also asked to stop the Claude Code "SynergyAI Nightly Maintenance"
  routine itself (the thing that runs this file's own nightly entries).
  That is an account-level routine, not something exposed to this session
  as a tool — it was not disabled by this commit. Devarsh needs to disable
  or delete it himself at its routine settings page
  (https://claude.ai/code/routines/trig_01H2YoqPK99K3Sic5ejeqDQk). If he
  does, tonight's dated entry below may end up being this file's last
  automated one for a while — noted here so that's not confusing to a
  future reader.

---

## 2026-10-15

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` hasn't changed since `c908620`
  (2026-10-11) and had three consecutive reviews since then (10-12 and
  10-13 clean, 10-14 found the `max_chars` item above) — tonight's fifth
  review, by a background agent given a full fresh read of all 2770 lines
  and primed with the current 42-item Open items list with instructions
  not to re-raise any of them and not to open `auth.py`/`db.py`, came back
  clean: no new fix-now bug and no new decision-needed item. It explicitly
  checked and ruled out several plausible-looking leads (the
  `fetch_url_text` redirect-count boundary, BOM-detection ordering for
  UTF-16/UTF-32, `MAX_IMAGES_PER_DOC` enforcement across all three
  extractors, RTM fuzzy-match bounds, pptx shape-type constants, and the
  sidebar project-switch state-ordering) and confirmed each is either
  already correct or already covered by a tracked item, rather than
  reporting them as new.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` directly (grepped every `import`/`from`
  line, matched each against a pin: `PIL`→Pillow, `bs4`→beautifulsoup4,
  `docx`→python-docx, `openpyxl`→openpyxl, `pptx`→python-pptx,
  `anthropic`→anthropic, `pandas`→pandas, `pypdf`→pypdf,
  `requests`→requests, `streamlit`→streamlit). No drift.
- Checked the Nightly Evals GitHub Action directly (run #74, on `27983c9`,
  last night's log commit): still `failure`, same symptom class as every
  run since 2026-08-19 per the standing open item above. No new evidence
  gathered tonight — per that item's own reasoning, no new guess is
  warranted without new evidence.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report, for the same reason as every
  prior night (the Action's "Commit results" step is skipped whenever the
  harness step fails).
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight, per standing instructions; the review agent was
  explicitly instructed not to open `auth.py`/`db.py` either and confirmed
  it didn't.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11) in the session scratchpad (not the repo working directory) to run
  `py_compile` and `evals/run_evals.py --dry-run` against the real pinned
  packages — both passed clean on the unmodified code.

---

## 2026-10-14

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. Delegated a full fresh end-to-end read of
  `synergyai_app.py` (all 2770 lines) and `requirements.txt` to a background
  review agent, primed with the current 41-item Open items list and
  explicitly instructed not to re-raise any of them, not to open
  `auth.py`/`db.py`, and not to touch `AUTH_ENABLED`/`check_access()`. It
  found one new item (above — the `max_chars` gap on three `st.text_input`
  fields), independently re-verified directly against the actual code
  tonight before logging (read lines 1855-1879 and 1965-1974 myself to
  confirm all three sites and cross-checked every `max_chars=` occurrence in
  the file via grep). No FIX-NOW bug found — `synergyai_app.py` hasn't
  changed since `c908620` (2026-10-11) and had three consecutive clean
  reviews since then; tonight's fourth review surfaced only a
  decision-needed consistency gap, nothing requiring an automated fix.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via a direct AST-level scan (the review
  agent's pass, cross-checked against the actual file's import lines and
  `requirements.txt` pins): every import (`requests`, `beautifulsoup4`,
  `streamlit`, `pandas`, `anthropic`, `pypdf`, `python-docx`, `python-pptx`,
  `Pillow`, `openpyxl`) maps to a pin and vice versa; `streamlit-authenticator`
  is pinned but used only inside `auth.py` (not read tonight), not drift.
  No drift.
- Checked the Nightly Evals GitHub Action directly (run #73, on `b720086`,
  last night's log commit): still `failure`, same symptom class as every
  run since 2026-08-19 per the standing open item above. No new evidence
  gathered tonight — per that item's own reasoning, no new guess is
  warranted without new evidence.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report, for the same reason as every
  prior night (the Action's "Commit results" step is skipped whenever the
  harness step fails).
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight, per standing instructions; the review agent was
  explicitly instructed not to open `auth.py`/`db.py` either and confirmed
  it didn't.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.17) in the session scratchpad (not the repo working directory) to
  run `py_compile` and `evals/run_evals.py --dry-run` against the real
  pinned packages — both passed clean on the unmodified code.

---

## 2026-10-13

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. Read `synergyai_app.py` end to end myself tonight
  (not delegated to a subagent), cross-referencing every finding against
  the 40-item Open items list above before considering it, plus
  `requirements.txt`. `synergyai_app.py` hasn't changed since `c908620`
  (2026-10-11) and had two consecutive clean reviews since then — tonight's
  third review, also clean, found nothing new.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via a direct AST scan: every import (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) maps to a pin and vice versa; `auth`/`theme` are
  local modules. No drift.
- Checked the Nightly Evals GitHub Action directly (run #72, on `764481a`,
  last night's log commit): still `failure`, same symptom class as every
  run since 2026-08-19 per the standing open item above. No new evidence
  gathered tonight — per that item's own reasoning, no new guess is
  warranted without new evidence.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report, for the same reason as every
  prior night (the Action's "Commit results" step is skipped whenever the
  harness step fails).
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight, per standing instructions. Re-confirmed via grep
  that no stale reference to the deleted `otp_email.py` exists anywhere
  outside this log's own history.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11) in `/tmp` (not the repo working directory) to run `py_compile` and
  `evals/run_evals.py --dry-run` against the real pinned packages — both
  passed clean on the unmodified code.

---

## 2026-10-12

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. Read `synergyai_app.py` end to end myself tonight
  (not delegated to a subagent), cross-referencing every finding against
  the 39-item Open items list above before considering it, plus
  `theme.py` (small, imported by the main app, not security-critical) and
  `requirements.txt`. Nothing new surfaced beyond what's already tracked —
  `synergyai_app.py` hasn't changed since last night's `c908620` fix, so a
  clean read was the likely outcome.
- Re-verified `requirements.txt` against every third-party import in
  `synergyai_app.py` directly (grepped every `import`/`from` line, matched
  each against a pin): no drift.
- Checked the Nightly Evals GitHub Action directly (run #71, on `30a6e58`,
  last night's log commit): still `failure`, same symptom class as every
  run since 2026-08-19. No new evidence gathered tonight — per the
  standing open item's own reasoning, no new guess is warranted without
  new evidence.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report, for the same reason as every
  prior night (the Action's "Commit results" step is skipped whenever the
  harness step fails).
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed tonight, per standing instructions. Confirmed (again) via
  grep that no stale reference to the deleted `otp_email.py` exists
  anywhere outside this log's own history.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11, in `/tmp`, not the repo working directory) to run `py_compile` and
  `evals/run_evals.py --dry-run` against the real pinned packages — both
  passed clean on the unmodified code.

---

## 2026-10-11

**Committed**

- `c908620` Fix generate_test_cases silently dropping a story field whose value is 0 or False

**Worth knowing**

- **Fixed — `generate_test_cases` (~line 1541-1554) wrapped `_blank_or_value(...)`
  in `... or ''`, reintroducing exactly the NaN-vs-real-value bug
  `_blank_or_value` exists to prevent.** `_blank_or_value` already returns `""`
  for a blank/NaN cell and the real value otherwise (its documented purpose,
  per the comment directly above this call site). But `_blank_or_value(0) or
  ''` evaluates to `''` because `0` is falsy in Python, not just NaN/None —
  same for `False`. A BA who edits a story's "Requirement" cell (via the
  Story table's `st.data_editor`) to a bare `0` would have that cell silently
  erased from the prompt sent to the AI when generating test cases, with no
  indication anything was dropped; `False` would hit the same path. Fix:
  dropped the redundant `or ''` on all three fields (requirement, user_story,
  acceptance_criteria) — f-string interpolation already stringifies
  `_blank_or_value`'s return value correctly (`0` → `"0"`, `""`/`None`/NaN →
  `""`), so no other change was needed. Verified directly: read
  `_blank_or_value`'s definition (line 1287) to confirm it returns the literal
  int/bool unchanged for non-NaN scalars; grepped for every other
  `_blank_or_value(...)` call site (lines 1312, 1331, 1384-1388) and confirmed
  this `... or ''` wrapper pattern was unique to this one call site, so the
  fix is narrowly scoped; sanity-checked the exact f-string output for
  `0`, `False`, `""`, `None`, and `nan` inputs in an isolated interpreter
  before and after the change. Found by a background review agent given a
  full fresh read of all 2770 lines, primed with the current 39-item Open
  items list and instructed not to re-raise any of them; the same agent also
  investigated whether python-pptx's table-cell merging duplicates text the
  way python-docx's does (which would have been a new `.pptx` instance of the
  already-open docx-vertical-merge item) by actually running python-pptx
  merge code and inspecting object identity — confirmed pptx returns distinct
  `_Cell` objects with empty `.text` for spanned cells, unlike docx, so this
  is **not** a bug and wasn't logged.
- `synergyai_app.py` had not changed since `cc08fc1` (2026-10-05) and had six
  consecutive clean/near-clean full-file reviews since then — tonight's
  seventh review is the first in that streak to surface an actual fix-now
  bug rather than a decision-needed item or nothing.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via a direct AST scan (own pass, not
  delegated — parsed the file's import statements and diffed against the
  stdlib and the requirements pins). No drift: every import (`PIL`,
  `anthropic`, `bs4`, `docx`, `openpyxl`, `pandas`, `pptx`, `pypdf`,
  `requests`, `streamlit`) maps to a pin and vice versa.
- Checked the Nightly Evals GitHub Action directly (run #70, on `323db2f`,
  last night's log commit): still `failure` — same job shape as every run
  since 2026-08-19 (`Run eval harness` step fails, `Commit results` step
  skipped as a result). Did not re-pull the full job log text tonight since
  the symptom class and root-cause reasoning are already established by
  prior nights' investigations and the standing open item explicitly says no
  new guess is warranted without new evidence.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report, for the same reason as every prior
  night (the Action's "Commit results" step is skipped whenever the harness
  step fails).
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened or
  analyzed, per standing instructions; the review agent was explicitly
  instructed not to open `auth.py`/`db.py` either and confirmed it didn't.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.17) in the session scratchpad (not the repo working directory) to run
  `py_compile` and `evals/run_evals.py --dry-run` against the real pinned
  packages — both passed clean both before and after tonight's fix.

---

## 2026-10-10

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` and `requirements.txt` have not
  changed since `cc08fc1` (2026-10-05) and had five consecutive full
  line-by-line reviews since then (10-05 fix night, 10-06 through 10-09
  clean) with nothing new found beyond what's tracked — tonight's sixth
  review, by a background agent given a full fresh read of all 2,770 lines
  in ~400-line chunks, explicitly primed with the current 38-item Open
  items list and instructed not to re-raise any of them, came back with
  **zero** new fix-now or decision-needed candidates. It chased two
  promising-looking leads (docx/pptx single-embedded-image decompression
  headroom inside the already-bounded ~200MB archive guard; IPv6
  special-purpose ranges in `_assert_public_url`'s SSRF guard, extending
  the open 2026-10-01 IPv4 finding) and, on verification, found both were
  already covered: the first is the identical residual risk the team
  explicitly accepted on 2026-09-03 (`f45beb0`) and re-confirmed
  2026-09-23/24; the second tested every IANA IPv6 special-purpose range
  against the guard on Python 3.11.17 and found a handful of carve-outs
  within `2001::/23` (PCP anycast, AMT, AS112-v6, ORCHIDv2, Drone Remote
  ID) pass unblocked, but none are bound to any known cloud-internal/
  metadata service — genuinely public protocol space, not a metadata-
  endpoint-class gap like the tracked IPv4 100.64.0.0/10 case — so not
  logged as a new item.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` directly tonight
  (own pass, not delegated): every import maps to a pin and vice versa,
  no drift.
- Checked the Nightly Evals GitHub Action directly (run #69, on
  `36a0231`, last night's log commit): still `failure`, identical
  `[st.error] AI request failed: Connection error.` symptom on all 7
  fixtures (confirmed via the actual job log, not just the run
  conclusion), same as every run since 2026-08-19. No new evidence
  gathered tonight — per the standing open item's own reasoning, no new
  guess is warranted without new evidence.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report, for the same reason as every
  prior night (the Action's "Commit results" step is skipped whenever the
  harness step fails).
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed, per standing instructions; the review agent was explicitly
  instructed not to open `auth.py`/`db.py` either and confirmed it
  didn't.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.17) in the session scratchpad (not the repo working directory) to
  run `py_compile` and `evals/run_evals.py --dry-run` against the real
  pinned packages — both passed clean on the unmodified code.

---

## 2026-10-09

**Committed**

Nothing committed tonight besides this log entry.

**Worth knowing**

- No code change made. `synergyai_app.py` and `requirements.txt` have not
  changed since `cc08fc1` (2026-10-05) and had four consecutive full
  line-by-line reviews since then (10-05 fix night, 10-06/10-07/10-08
  clean-ish) with nothing new found beyond what's tracked — tonight's
  fifth review, by a background agent given a full fresh read primed with
  the current 38-item Open items list and explicit instructions not to
  re-raise any of them, came back with zero fix-now candidates and one
  genuinely new item (above), independently re-verified line-by-line
  against the actual code tonight before logging (confirmed
  `iter_inner_content()` is main-body-only, confirmed `doc.part.rels` and
  `prs.slides` are each extractor's only iteration point via direct
  reading, not grep alone).
- Also surfaced by the same review, considered, and deliberately left
  untracked (not even as a new open item): (1) `fetch_url_text`'s
  redirect loop (~line 1195, `for _ in range(MAX_FETCH_REDIRECTS + 1)`)
  allows one extra hop beyond the stated 5-redirect limit — a genuine
  off-by-one, confirmed by reading the code, but it makes the guard
  *more* permissive by exactly one hop with no security or correctness
  consequence, so logging it as a tracked item would be gold-plating; (2)
  the PDF-decryption truthiness check (`reader.decrypt("")`, ~line 896)
  was re-confirmed correct as-is against pypdf's actual `PasswordType`
  enum semantics, not a bug; (3) `add_doc_to_repo` moving an overwritten
  document to the end of the list (~line 547-557) is a cosmetic ordering
  change on re-upload, not incorrect behavior. None of these meet the bar
  for the Open items list.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` via a fresh
  AST-level scan (own pass, not delegated, run directly tonight). No
  drift — every import maps to a pin and vice versa; `theme` is a local
  module, not a third-party dependency.
- Checked the Nightly Evals GitHub Action directly (run #68, on
  `753a4e8`, last night's log commit): still `failure`, same symptom
  class as every run since 2026-08-19 per the standing open item above.
  No new evidence gathered tonight — per that item's own reasoning, no
  new guess is warranted without new evidence, so the job log wasn't
  re-pulled beyond confirming the run's conclusion.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report, for the same reason as every
  prior night (the Action's "Commit results" step is skipped whenever the
  harness step fails).
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed, per standing instructions; the review agent was explicitly
  instructed not to open `auth.py`/`db.py` either and confirmed it
  didn't.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11, matching CI) in the session scratchpad (not the repo working
  directory) to run `py_compile` and `evals/run_evals.py --dry-run`
  against the real pinned packages — both passed clean on the unmodified
  code.

---

## 2026-10-08

**Committed**

Nothing committed tonight.

**Worth knowing**

- No code change made. `synergyai_app.py` and `requirements.txt` have not
  changed since `cc08fc1` (2026-10-05) and had three consecutive full
  fresh line-by-line reviews since then (10-05, 10-06, 10-07) with
  nothing new found beyond what's already tracked — so a clean-to-near-
  clean pass was expected tonight, and that's what happened.
- One new open item raised (see above): the new-project form's
  `clear_on_submit=True` silently discarding the Description field on a
  validation failure. Found by a background review agent given a full
  fresh read of all 2771 lines of `synergyai_app.py`, explicitly primed
  with the current 38-item Open items list to avoid re-deriving/
  re-reporting known items; independently re-verified directly against
  the actual form code (lines 1875-1891) before logging, not taken on the
  agent's word alone.
- The same review agent's one "fix-now" candidate — wrapping
  `build_docx_table_from_df`'s `title` parameter (line 1322) in
  `_strip_illegal_xml_chars()`, matching its sibling
  `build_docx_from_markdown` — was **not applied**. This is the identical
  gap already checked and ruled out on 2026-10-06 and reaffirmed
  2026-10-07: all 4 call sites (lines 2066, 2413, 2436, 2589) pass only
  hardcoded literal strings, never AI or user content, so it's not
  reachable with real content today. The agent itself flagged this and
  classified it as zero-impact/consistency-only; applying it anyway would
  be gold-plating a theoretical gap the routine has already twice decided
  isn't a real bug. Not re-logged as a new open item since it was never
  an open item to begin with — it was explicitly dismissed as not a bug.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` via a fresh
  AST-level scan (own pass, not delegated): every import maps to a pin
  and vice versa, no drift. `theme` (imported by both `synergyai_app.py`
  and `auth.py`) is a local module, not a third-party dependency.
- Confirmed no stale references to the deleted `otp_email.py` anywhere in
  the repo outside this log's own historical entries.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report, for the same reason as every
  prior night (the Nightly Evals Action's "Commit results" step is
  skipped whenever the harness step fails, and it has failed every night
  since 2026-08-19 per the standing open item above).
- Checked the Nightly Evals GitHub Action directly (run #67, on `2c2a4ed`,
  last night's log commit): still `failure`, same symptom class as every
  run since 2026-08-19 per the standing open item. No new evidence
  gathered tonight — per that item's own reasoning, no new guess is
  warranted without new evidence, so the job log wasn't re-pulled again
  tonight beyond confirming the run's conclusion.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or analyzed, per standing instructions; the review agent was explicitly
  instructed not to open them either and confirmed it didn't.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11, matching CI) in the session scratchpad (not the repo working
  directory) to run `py_compile` and `evals/run_evals.py --dry-run`
  against the real pinned packages — both passed clean on the unmodified
  code.

---

## 2026-10-07

**Committed**

Nothing committed tonight.

**Worth knowing**

- No code change made. A background review agent gave `synergyai_app.py`
  and `requirements.txt` a full, fresh line-by-line read, primed with the
  current 37-item Open items list (but not the full dated history further
  down this file). It surfaced two candidates it framed as "fix-now":
  adding `max_chars` to the "Client / Stakeholder" (line 1859) and "New
  Project Name" (line 1876) text inputs. On cross-checking against this
  file's own history (read directly tonight, not delegated), this is
  **not new** — it is the identical finding already explicitly reviewed
  and deliberately declined twice before (2026-09-29 and 2026-10-02
  entries below, re-affirmed again 2026-10-05), same two fields plus
  "Public webpage URL", same reasoning: neither field is sent to the AI
  unbounded, and no concrete failure mode exists beyond "unbounded in
  principle." Re-applying that same already-decided reasoning a fourth
  time rather than overriding three consecutive nights of considered
  judgment on the strength of a sub-agent that lacked that history —
  verified the line numbers and field behavior directly against today's
  code before declining, rather than taking either the agent's framing
  or the prior reasoning on faith.
- Three new open items raised (see above): two more call sites (Workshop
  Prep, Prioritization) of the already-open stale-result-on-failure
  item; several `generate_*` panels missing a success banner on a
  successful non-empty result; and the "Client / Stakeholder" field
  being captured but never read anywhere. All verified directly against
  the current code (not just trusted from the review agent) before being
  logged.
- Also checked and ruled out by the same review agent, independently
  re-confirmed tonight: `build_xlsx_from_df`'s `sheet_name` and
  `build_docx_table_from_df`'s `title` parameters are always hardcoded
  literal strings at every call site (not AI/user content), so the
  missing `_strip_illegal_xml_chars` sanitization on those two params —
  present on the sibling `build_docx_from_markdown`'s title — is not
  reachable with real content today. Same conclusion the 2026-10-06
  review independently reached for a related pair of params; not
  re-flagged.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py` via a direct grep-level pass (own pass,
  cross-checked against the review agent's independent scan, not solely
  delegated). No drift — every third-party import has a matching pin
  and vice versa; `streamlit-authenticator` is pinned with no import in
  `synergyai_app.py` itself, expected since it backs the off-limits
  `auth.py`.
- Checked the Nightly Evals GitHub Action directly (run #66, on
  `d51ea62`, last night's log commit): still `failure`, identical
  `[st.error] AI request failed: Connection error.` symptom on all 7
  fixtures (confirmed via the actual job log, not just the run
  conclusion), same as every run since 2026-08-19. No new evidence
  gathered tonight — per the standing item's own reasoning, no new guess
  is warranted without new evidence.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report, for the same reason as above.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or analyzed, per standing instructions; the review agent was
  explicitly instructed not to open them either and confirmed it didn't.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11, matching CI) in the session scratchpad (not the repo working
  directory) to run `py_compile` and `evals/run_evals.py --dry-run`
  against the real pinned packages — both passed clean on the unmodified
  code.

---

## 2026-10-06

**Committed**

Nothing committed tonight.

**Worth knowing**

- No code change made. A background review agent gave `synergyai_app.py`
  and `requirements.txt` a full, fresh line-by-line read (primed with the
  current 34-item Open items list and the 2026-10-01 through 2026-10-05
  fix history to avoid re-deriving/re-reporting known items). It reported
  **zero fix-now candidates** — every lead it chased either duplicated an
  already-open item or, on independent verification against the actual
  call sites (e.g. `build_docx_table_from_df`'s/`build_xlsx_from_df`'s
  `title`/`sheet_name` params not being run through
  `_strip_illegal_xml_chars`), turned out not to be reachable with real
  content today (all call sites pass hardcoded literal strings, never AI
  or user content), so reporting them would have been gold-plating a
  theoretical gap rather than fixing a real bug. Given how many prior
  nights have already run the same kind of full-file pass, a clean pass
  is treated as a plausible genuine result, not a sign of under-searching.
- Three new open items raised (see above): CSV uploads sharing the
  already-tracked `.txt` binary-content gap at a separate call site; an
  uncaptioned 500-char truncation of the project description sent as
  ScopeBot's background chat context; and a dead "Select Project to
  View" dropdown in the still-unbuilt PM placeholder module. All three
  are judgment calls or affect an already-flagged class of issue, not
  one-line mechanical fixes.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` (own pass, cross-
  checked against the review agent's independent scan). No drift — every
  pin has a matching import and vice versa.
- Checked the Nightly Evals GitHub Action directly (run #65, on
  `e17afd1`, last night's log commit): still `failure`, identical
  `[st.error] AI request failed: Connection error.` symptom on all 7
  fixtures (confirmed via the actual job log, not just the run
  conclusion), same as every run since 2026-08-19. No new evidence
  gathered tonight — per the standing item's own reasoning, no new guess
  is warranted without new evidence.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report, for the same reason as above
  (the Action's "Commit results" step is skipped whenever the harness
  step fails).
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or analyzed in depth, per standing instructions; the review
  agent only grepped the two files for their third-party imports.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11, matching CI) in the session scratchpad (not the repo working
  directory) to run `py_compile` and `evals/run_evals.py --dry-run`
  against the real pinned packages — both passed clean on the unmodified
  code.

---

## 2026-10-05

**Committed**

- `cc08fc1` Fix build_visio_dataviz_xlsx crashing on illegal XML control chars

**Worth knowing**

- **Fixed — `build_visio_dataviz_xlsx()` (~line 1369-1400) never sanitized
  cell values, unlike its two sibling export builders, and would crash the
  whole Streamlit run with `openpyxl.utils.exceptions.IllegalCharacterError`
  the moment a control character reached it.** `build_xlsx_from_df`
  (~line 1303-1317) and `build_docx_table_from_df` (~line 1320-1334) both
  route every cell through `_blank_or_value()` → `_strip_illegal_xml_chars()`
  before writing it — the fix already applied repo-wide on 2026-09-29 for
  exactly this character class (`\x00-\x08`, `\x0B-\x0C`, `\x0E-\x1F`).
  `build_visio_dataviz_xlsx`, added separately, wrote `r.get("process_step",
  "")` and `r.get("shape_type", "Process")` straight into `ws.append([...])`
  with no sanitization at any of its four non-literal fields. It's called
  inline as a `st.download_button` argument (~line 2441, "Download Visio
  Process Map (.xlsx)") with no try/except, using `saved["rows"]` — the raw
  output of `generate_asis_tobe()` (~line 1492), stored unmodified and read
  back at the download-button call site. `_strip_illegal_xml_chars`'s own
  docstring already names "a stray pypdf extraction artifact, or AI output
  echoing source text verbatim" as a real source for exactly this character
  class, so a BA generating an As-Is/To-Be document from a PDF-derived
  source, then clicking the Visio download button, could hit this crash
  under ordinary use. Fixed by wrapping all four fields in `_blank_or_value()`,
  the identical mechanical pattern used two functions above it — no new
  logic invented, no change to the function's output shape. Verified beyond
  compile/dry-run: reproduced the original `IllegalCharacterError` standalone
  against the pre-fix code with a synthetic row containing a stray `\x0b`
  character, confirmed the fix produces a valid workbook with the control
  character stripped, and confirmed a normal (no-control-character) row
  produces byte-for-byte identical output before and after the fix.
- Found by a background review agent given a full, fresh line-by-line read
  of all 2,770 lines of `synergyai_app.py`, explicitly primed with the
  current 31-item Open items list and the full fixed-history to avoid
  re-deriving/re-reporting known items, and instructed to verify any lead
  against the actual pinned library source rather than guess (it downloaded
  and read openpyxl 3.1.5's own `IllegalCharacterError`-raising regex to
  confirm the character class matched before reporting). Independently
  re-verified tonight before fixing: read the function and its call site
  directly, confirmed `rows` traces to `generate_asis_tobe`'s raw AI output
  with no sanitization in between, and reproduced + fixed + regression-
  checked as described above.
- No new open item raised tonight — the one new finding was fully fixable,
  not decision-needed. The review agent's other lead (three text inputs —
  "Client / Stakeholder" line 1859, "New Project Name" line 1876, "Public
  webpage URL" line 1970 — still lacking `max_chars`) is **not new**: it's
  the identical gap already explicitly reviewed and deliberately left
  untracked twice before (2026-09-29 and 2026-10-02 entries below, same
  three fields, same reasoning — not sent to the AI unbounded, no concrete
  failure mode beyond "unbounded in principle"). Re-applying that
  already-decided reasoning rather than re-raising it or re-litigating it.
- Also checked and ruled out by the same review agent, worth recording so
  it isn't re-chased: a hypothesis that removing a document from the repo
  while it's still selected in one of the four per-project `st.multiselect`
  document pickers would crash with `StreamlitAPIException` on the next
  rerun (a persisted widget value referencing a now-missing option). Not a
  bug — Streamlit 1.62.0's actual source
  (`options_selector_utils.validate_and_sync_multiselect_value_with_options`)
  silently filters stale values rather than raising.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` via a fresh
  AST-level scan (own pass, not delegated). No drift.
- Confirmed no stale references to the deleted `otp_email.py` anywhere in
  the repo outside this log's own historical entries.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly (run #64, on `b1384ac`,
  last night's log commit): still `failure`, identical `[st.error] AI
  request failed: Connection error.` symptom, same as every run since
  2026-08-19. No new evidence gathered tonight — per the standing item's
  own reasoning, no new guess is warranted without new evidence.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11, matching CI) in the session scratchpad (not the repo working
  directory) to run `py_compile`, `--dry-run`, and the standalone
  functional verification above against the real packages, both before
  and after the fix.

---

## 2026-10-04

**Committed**

- `5461b1b` Apply FORMATTING_GUIDANCE to generate_test_cases, matching all
  other generators

**Worth knowing**

- **Fixed — `generate_test_cases()`'s system prompt (~line 1558-1564) was
  the one `generate_*`/`analyze_*`/`process_*` function out of 11 whose
  system prompt didn't append the shared `FORMATTING_GUIDANCE` string
  (confirmed by grep: all other 10 call sites end `) + FORMATTING_GUIDANCE`;
  this one ended with a bare `)`).** `FORMATTING_GUIDANCE` (defined ~line
  1405) tells the model that source content carried over from Word
  documents may use `**bold**` to mark a critical/non-negotiable
  requirement and `~~strikethrough~~` to mark content that was removed or
  deprecated (treat as historical, not current). `generate_test_cases`
  builds its prompt entirely from already-generated story text
  (`generate_stories`'s output, which *does* get the guidance and itself
  operates on raw source text that can carry these markers forward), so a
  story echoing a struck-through (deprecated) requirement or a bolded
  (non-negotiable) one reached the test-case model with no instruction on
  what those markers mean — risking a test case asserting behavior for
  something marked removed, or missing the extra scrutiny the rest of the
  pipeline gives a non-negotiable requirement. Purely additive, mechanically
  identical to the pattern at the other 10 sites — no wording of its own
  invented, no change to control flow or the function's output schema.
  Verified beyond compile/dry-run: confirmed via `grep` that exactly 11
  call sites now end in `) + FORMATTING_GUIDANCE` (was 10), diffed the
  change to confirm it touches only `generate_test_cases`'s system-prompt
  string and nothing else in the other 10 call sites.
- One new open item raised (see above): user-controlled filenames/fetched
  page titles reaching markdown-rendering widgets unescaped at ~11 call
  sites distinct from the already-open user-typed-free-text item.
- Also considered and deliberately left unflagged as a new open item: the
  same review pass surfaced a low-confidence, unverified aside —
  `extract_docx_with_formatting()`'s embedded-image collection (~line
  862-863) reads only `doc.part.rels.values()`, the main document part's
  relationships; if a header/footer part keeps its own separate `.rels`
  (plausible but not empirically verified tonight), an image embedded
  only in a header/footer would never be collected at all, not just
  mis-ordered (distinct from the already-open rels-order item). Not
  raised as a tracked item since reachability wasn't confirmed and
  headers/footers rarely carry requirements content in this app's actual
  use case — noting it here in case it's worth a quick empirical check
  sometime, same precedent as prior nights declining to track
  low-signal/unconfirmed findings.
- Both the fix and both new findings above came from a background review
  agent given a full, fresh line-by-line read of all 2,770 lines of
  `synergyai_app.py` plus `requirements.txt`, explicitly primed with the
  current (33-item) Open items list and the full fixed-history to avoid
  re-deriving/re-reporting known items. Its fix-now candidate and both
  findings were independently re-verified against the actual code tonight
  (not just trusted) before acting, as detailed above.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` via a fresh
  AST-level scan (own pass, not delegated). No drift.
- Confirmed no stale references to the deleted `otp_email.py` anywhere in
  the repo outside this log's own historical entries.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly (run #63, on
  `f17524c`, last night's log commit): still `failure`, identical
  `[st.error] AI request failed: Connection error.` symptom on all 7
  fixtures (confirmed via the job log, not just the run conclusion), same
  as every run since 2026-08-19. No new evidence gathered tonight — per
  the standing item's own reasoning, no new guess is warranted without
  new evidence.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11, matching CI) in the session scratchpad (not the repo working
  directory) to run `py_compile` and `evals/run_evals.py --dry-run`
  against the real pinned packages — both passed clean after the fix.

---

## 2026-10-03

**Committed**

- `207d505` Fix ScopeBot chat history breaking permanently after one failed
  API call

**Worth knowing**

- **Fixed — `_recent_chat_messages()` (~line 1738-1759) dropped `is_error`
  assistant placeholders but only trimmed from the *front* of the result,
  so a failed turn anywhere in the middle of the window left two
  consecutive `user`-role messages once filtered** (e.g. `user1,
  assistant1-error, user2` → `user1, user2`). The Anthropic Messages API
  requires strict user/assistant alternation and rejects that with a 400;
  `call_chat`'s generic `except Exception` (~line 632) turns that straight
  into another `is_error` reply, so the orphaned pair never clears —
  meaning a single transient failure (network blip, rate limit, brief
  API hiccup) could permanently break every subsequent ScopeBot turn in
  that session until the bad pair aged out of the 20-message window. Not
  a product/UX call, just a broken invariant in a self-contained ~20-line
  helper. Fixed by merging adjacent same-role messages (concatenating
  content) instead of just filtering, so alternation holds throughout the
  whole window, not only at its start, and no user content is lost in the
  process. Verified standalone (beyond `py_compile`/dry-run) against a
  real venv with the pinned dependencies: reproduced the original bug
  (two consecutive `user` messages) against the pre-fix code with a
  synthetic failure-in-the-middle history, confirmed the fix produces
  strictly alternating roles for that case, a failure-at-the-very-start
  case, and a double-failure case (with all three users' content verified
  present in the merged result, nothing silently dropped), and confirmed
  a normal no-failure history is byte-for-byte unchanged by the fix (the
  common case must stay untouched).
- Found by a background review agent given a full, fresh line-by-line
  read of all 2,756 lines of `synergyai_app.py`, explicitly primed with
  the current 29-item Open items list and the full fixed-history to avoid
  re-deriving/re-reporting known items. This was its one high-confidence
  new finding; independently re-verified against the actual code (not
  just trusted) before fixing, as above.
- One new open item raised (see above): `fetch_url_text`'s content-type
  reject-list doesn't cover `application/json`/structured-text types, so
  a URL returning JSON silently produces garbled "extracted text" via the
  HTML fallback path rather than erroring — same review agent's lead,
  independently confirmed by reading the actual reject-list and fallback
  branch. Judged a scope call (what to reject, how broadly) rather than a
  one-line patch, so left open.
- Also considered and deliberately left unflagged as a new open item: the
  same review agent noted `_iter_pptx_shapes()`'s group-shape recursion
  cap (`_depth > 10`, ~line 944-953) silently drops content below that
  depth with no UI warning — same *class* of silent-truncation gap as
  several already-tracked items, but the function's own docstring already
  documents this as a deliberate guard against a pathologically nested
  file, and ten levels of shape grouping has no plausible real-world BA
  workflow behind it (unlike, say, the already-tracked 2,000-char
  carryover truncation, which real documents routinely exceed). Same
  precedent as the 2026-09-29/2026-10-02 entries declining to track
  similarly low-signal, no-concrete-failure-mode findings.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` via a fresh
  AST-level scan (own pass, not delegated). No drift.
- Confirmed no stale references to the deleted `otp_email.py` anywhere in
  the repo outside this log's own historical entries.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly (run #62, on `d664d01`,
  last night's log commit): still `failure`, identical `[st.error] AI
  request failed: Connection error.` symptom on all 7 fixtures (confirmed
  via the job log, not just the run conclusion), same as every run since
  2026-08-19. No new evidence gathered tonight — per the standing item's
  own reasoning, no new guess is warranted without new evidence.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11, matching CI) in the session scratchpad (not the repo working
  directory) to run `py_compile`, `--dry-run`, and the standalone
  functional verification above against the real packages, both before
  and after the fix.

---

## 2026-10-02

**Committed**

Nothing committed tonight (aside from this log entry).

**Worth knowing**

- `synergyai_app.py` had not changed since last night's `36a9197` — gave it
  another independent full line-by-line read anyway (delegated, primed with
  the current 29-item Open items list and full fixed-history) rather than
  skip a second night in a row. It surfaced one candidate: the `Client /
  Stakeholder` (~line 1845) and `New Project Name` (~line 1862) text inputs
  still have no `max_chars`, the same gap last night's fix left in two
  sibling fields in the same section. This is not new, though — the
  2026-09-29 entry already considered exactly this class of field (Project
  Name/Client/Stakeholder/Description) and deliberately declined to even
  open it as a tracked item, reasoning these aren't sent to the AI unbounded
  the way the tracked fields are and no concrete failure mode surfaced
  beyond "unbounded in principle." Re-applying that same already-decided
  reasoning tonight rather than re-litigating it. The same review pass also
  flagged the "Public webpage URL" field (~line 1955, feeds
  `_assert_public_url`/`fetch_url_text`) as uncapped; the identical
  reasoning applies there too (not an AI-prompt field, no concrete failure
  mode beyond "unbounded in principle"), so it's also left alone rather than
  added as a new open item.
- No other new findings from that review; everything else it noticed
  (case-sensitive name/filename dedup, dashboard counter semantics,
  filenames missing the project name, stale pre-edit table data reaching the
  RTM/Change Impact Analyzer, the SSRF guard's CGNAT/6to4 gaps) restates an
  item already on the Open items list above.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` via a fresh
  AST-level scan (own pass, not delegated). No drift.
- Confirmed no stale references to the deleted `otp_email.py` anywhere in
  the repo outside this log's own historical entries.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly (run #61, on `18a4ffe`,
  last night's log commit): still `failure`, identical `[st.error] AI
  request failed: Connection error.` symptom on all 7 fixtures (confirmed
  via the job log, not just the run conclusion), same as every run since
  2026-08-19. No new evidence gathered tonight — per the standing item's
  own reasoning, no new guess is warranted without new evidence.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.15, matching CI) to run `py_compile` and `--dry-run` against the
  real packages — both passed clean on the unmodified code.

---

## 2026-10-01

**Committed**

- `7155f93` Include filename in upload error/warning messages
- `36a9197` Cap free-text AI-input widgets at MAX_CHARS with a live
  counter

**Worth knowing**

- **Fixed — `extract_text_from_upload()`'s five `st.error`/`st.warning`
  call sites (too-large, archive-corruption, unsupported type, generic
  read failure, no-extractable-text) never named the file they were
  about, even though both call sites that invoke it
  (`accept_multiple_files=True` at the repository uploader and the
  Elicitation tab's uploader) accept several files at once.** With
  multiple files selected, a user had no way to tell which one a given
  message was about. Purely additive — each message now prefixes the
  filename already bound as `name` at the top of the function; no
  change to control flow, to what counts as an error, or to the
  underlying raw-exception-text question (that's the already-open,
  separate item above). Verified standalone against the real app code
  (not just compile/dry-run) using `evals/streamlit_shim.py` and fake
  uploaded-file objects exercising all four branches (too-large,
  corrupt-archive, unsupported-extension, empty-file-warning) — each
  message now correctly includes the filename.
- **Fixed — eight free-text `st.text_area`/`st.text_input` widgets
  (project description, new-project description, workshop focus area,
  elicitation notes, doc generator context + instructions, story
  creator notes, change request text) had no `max_chars`, even though
  every one is silently truncated to `MAX_CHARS` (15,000) downstream the
  moment it's used.** For six of the eight fields this is an exact
  match to an existing, independent `truncate()` call on that same
  field (verified by reading each `generate_*`/`analyze_*` function's
  body, not assumed from the widget alone); for the two Doc
  Generator/Story Creator context fields, the field is combined with
  selected repository documents before the combined text is truncated,
  so the new widget-level cap is a sensible ceiling at the same
  existing number rather than an exact reproduction of the combined
  limit. No new number was chosen — `MAX_CHARS` already exists and is
  already the effective ceiling; this only surfaces it at input time
  (Streamlit shows a live character counter) instead of a silent cut
  discovered after submitting. Verified via source inspection that all
  eight call sites now pass `max_chars=MAX_CHARS`, and confirmed
  `st.text_area`/`st.text_input` accept that parameter on the pinned
  `streamlit==1.62.0` via `inspect.signature`.
- Two new open items raised (see above): (1) **confirmed** (not
  speculative — directly tested against the pinned Python 3.11.15) gap
  in the SSRF guard's special-purpose-range coverage, including the
  well-known Alibaba Cloud metadata-endpoint address; flagged as higher
  priority than most open items given the concrete cloud-metadata angle,
  but deliberately not patched tonight — security-critical guard logic,
  treated with the same conservative bar as `auth.py`/`db.py` in spirit
  even though it's technically in-scope; (2) no cap on a single
  multi-file upload batch's count/total size, distinct from the
  already-open per-project repository-size item.
- Both fixes and both new open items came from a background review
  agent given a full, fresh line-by-line read of all 2,754 lines of
  `synergyai_app.py` plus `requirements.txt`, explicitly primed with the
  current (26-item) Open items list and the full "already fixed"
  history to avoid re-deriving/re-reporting known items. Its SSRF-guard
  lead was reported as "could not confirm from this read alone, needs
  testing against the pinned Python version" — independently verified
  tonight (not just trusted) by directly testing specific IANA
  special-purpose ranges against `ipaddress`'s properties on this
  environment's actual pinned Python 3.11.15, which is what turned a
  "maybe" into a confirmed, concrete finding. Its two fix-now candidates
  were similarly independently re-verified against the actual
  `generate_*`/`analyze_*` function bodies and the actual
  `extract_text_from_upload` call sites (not just trusted at face
  value) before being implemented.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` via a fresh
  AST-level scan (own pass, not delegated). No drift.
- Confirmed no stale references to the deleted `otp_email.py` anywhere in
  the repo outside this log's own historical entries.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly (run #60, on
  `486566d`, last night's log commit): still `failure`, identical
  `[st.error] AI request failed: Connection error.` symptom on all 7
  fixtures (confirmed via the job log, not just the run conclusion), same
  as every run since 2026-08-19. No new evidence gathered tonight — per
  the standing item's own reasoning, no new guess is warranted without
  new evidence.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or touched, per standing instructions. The SSRF-guard finding
  above is in `synergyai_app.py`, not `auth.py`/`db.py`.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.15, matching CI) to run `py_compile`, `--dry-run`, and both
  standalone functional verifications above against the real packages,
  before and after each of the two commits individually (each commit
  was validated in isolation, not just the combined diff).

---

## 2026-09-30

**Committed**

- `6f1be68` Fix CSV/XLSX upload extraction rendering blank cells as
  literal "NaN"

**Worth knowing**

- **Fixed — `extract_text_from_upload()`'s CSV branch (~line 1110-1111)
  and XLSX branch (~line 1116-1118) both called
  `pandas.DataFrame.to_string(index=False)` with no `na_rep`, and
  `to_string()` defaults `na_rep` to the literal string `"NaN"`.** Any
  blank/missing cell in an uploaded `.csv` or `.xlsx` file (common —
  incomplete exports, optional columns, sparse spreadsheets) was rendered
  as the text "NaN" in the extracted document text, which is stored in
  the project's document repository (and counted in `char_count`) and
  fed verbatim into every downstream AI call (gap analysis, story
  generation, doc drafting, glossary, prioritization, change impact) via
  `truncate()`. Both the AI and any BA reading generated output would see
  fabricated "NaN" tokens scattered through what should be blank fields —
  reads as corrupted data, not absence of data. Distinct from the
  already-fixed `_blank_or_value`/export-builder NaN handling (that
  covers AI-generated tables round-tripped through the Streamlit editor
  before *export*); this is a different code path entirely, on the
  *ingestion* side (upload → extracted text), untouched by that earlier
  fix. The sibling `to_csv()` calls used for downloads (e.g. `action_df
  .to_csv(...)`) are unaffected — `to_csv()`'s default `na_rep` is `""`,
  not `"NaN"` — so only these two `to_string()` call sites needed the
  fix. Purely mechanical: no UX/product judgment, blank cells now simply
  stay blank. Verified standalone (outside `py_compile`/dry-run) with a
  synthetic DataFrame containing blank cells in multiple positions —
  confirmed "NaN" appeared in the extracted text before the fix and does
  not after, and that real numeric/string values are byte-for-byte
  unaffected as a regression check. `py_compile` and
  `evals/run_evals.py --dry-run` both passed clean before and after.
- Found by a background review agent given a full, fresh line-by-line
  read of all 2,754 lines of `synergyai_app.py` (six sequential passes,
  cross-checked against the current Open items list and recent fixes to
  avoid re-deriving/re-reporting known items) plus `requirements.txt`.
  The fix above was the only new, independently-safe finding; everything
  else it traced (all AI-call helpers and `generate_*`/`analyze_*`/
  `process_*` functions, every file-parsing path, every export builder,
  the RTM builder, chat-history trimming, dashboard metrics, project/
  document CRUD, the full UI flow including the auth gate) matched an
  already-open item or was too speculative to state as a concrete,
  reachable bug (e.g. hypothetical IPv6 zone-ID edge cases in the SSRF
  guard).
- No new open item raised tonight — the one finding above was fully
  fixable, not decision-needed.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` via a fresh
  AST-level scan (own pass, not delegated). No drift.
- Confirmed no stale references to the deleted `otp_email.py` anywhere in
  the repo outside this log's own historical entries.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly (run #59, on
  `0ad14ab`, last night's log commit): still `failure`, identical
  `[st.error] AI request failed: Connection error.` symptom on all 7
  fixtures, same as every run since 2026-08-19. No new evidence gathered
  tonight — per the standing item's own reasoning, no new guess is
  warranted without new evidence.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11, matching CI) to run `py_compile`, `--dry-run`, and the standalone
  functional verification above against the real packages, both before
  and after the fix. (Self-correction: the first venv was accidentally
  created inside the repo working directory rather than the session
  scratchpad, tripping the pre-finish untracked-files check; removed it
  before committing and used the scratchpad for the rest of the session.
  Nothing from it was ever staged or committed.)

---

## 2026-09-29

**Committed**

- `40cb345` Sanitize control characters before writing Excel/Word exports

**Worth knowing**

- **Fixed — `build_xlsx_from_df`, `build_docx_table_from_df`, and
  `build_docx_from_markdown` had no defense against XML/Excel-illegal
  control characters (`\x00-\x08`, `\x0B-\x0C`, `\x0E-\x1F`) reaching a
  cell or paragraph value.** openpyxl raises `IllegalCharacterError` and
  python-docx/lxml raises `ValueError: All strings must be XML
  compatible...` for this exact character class. These builders are
  evaluated eagerly as inline `st.download_button(...)` arguments on every
  rerun where a result panel is showing, with zero try/except at any of
  the ~14 call sites — so a single stray control character anywhere in an
  editable table (stories, test cases, glossary, RTM, prioritization, data
  dictionary, As-Is/To-Be) or in a generated document draft crashed that
  tab's render outright. Reachable in practice, not just hypothetically: a
  BA routinely copy/pastes text from PDFs into these editable tables (a
  common source of stray form-feed/vertical-tab characters), and
  malformed PDFs occasionally yield stray control characters via
  `pypdf.extract_text()` that the AI can echo verbatim into a generated
  field. Fixed by adding `_strip_illegal_xml_chars()` and routing every
  cell/header/heading/paragraph value in the three builders through it (via
  `_blank_or_value` for row values, and directly at the header/title/line
  sites that bypass it) — pure defensive sanitization, no product/UX
  judgment involved, same class as the existing `.txt`/`.csv`
  encoding-fallback guards elsewhere in the file. Verified beyond
  compile/dry-run: reproduced the original crash standalone (both
  `IllegalCharacterError` and the docx `ValueError`) against a
  `\x0b`/`\x0c`-containing DataFrame and a control-character-containing
  markdown draft before the fix, confirmed all three builders now
  succeed and produce valid output after it, and confirmed normal
  values (plain strings, `None`, numbers) are byte-for-byte unaffected as
  a regression check. `py_compile` and `evals/run_evals.py --dry-run`
  both passed clean before and after.
- New open item raised (see above): generating a different Document Type
  in the Documentation Generator tab silently discards the previous
  draft (single shared slot across all 5 types), while the "Documents
  Drafted" counter keeps incrementing as if each generation were
  additive — found by the same review pass that found the fix above;
  needs a product decision on per-type storage vs. an overwrite warning,
  not a mechanical fix.
- Also considered and deliberately left unflagged as a new open item: no
  length cap on the Project Name / Client / Stakeholder / Description
  free-text fields (~lines 1829-1845), unlike every AI-input field in the
  file (all routed through `truncate()`/`MAX_CHARS`). Judged genuinely
  low-priority polish rather than a decision-worthy gap — these fields
  aren't sent to the AI unbounded in the same high-volume way the tracked
  fields are, and no concrete failure mode surfaced beyond "unbounded in
  principle" — so noting it here rather than padding the Open items list
  with something this minor.
- Delegated a full, fresh line-by-line read of all 2,738 lines of
  `synergyai_app.py`, explicitly primed with the current Open items list
  (all 26 entries) and the "already fixed" history to avoid re-deriving/
  re-reporting known items. The fix and the one new open item above are
  what survived; everything else it found either matched an already-open
  item or was independently checked and confirmed correct (BOM-detection
  ordering, the `fetch_url_text` redirect-count loop, empty-password PDF
  decryption handling, `.docx` horizontal-merge dedup).
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` via a fresh
  AST-level scan (own pass, not just trusting the delegated review). No
  drift.
- Confirmed no stale references to the deleted `otp_email.py` anywhere in
  the repo outside this log's own historical entries.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly (run #58, on
  `3eff651`, last night's log commit): still `failure`, identical
  symptom to every run since 2026-08-19 (harness step fails; "Commit
  results" and "Check quality gate" steps skipped). No new evidence
  gathered tonight — per the standing item's own reasoning, no new guess
  is warranted without new evidence.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.15, matching CI) to run `py_compile`, `--dry-run`, and the
  standalone functional verification above against the real packages,
  both before and after the fix — all passed clean.

---

## 2026-09-28

**Committed**

- `aab0ea9` Remove unused NAVY import from theme in synergyai_app.py

**Worth knowing**

- **Fixed — `NAVY` was imported from `theme` (~line 86) but never
  referenced anywhere in the file; only `NAVY_SOFT` (used at ~lines 144,
  147) is actually needed.** Same dead-import class as the `BORDER` import
  removed 2026-09-17, just a different name that slipped back in since.
  `NAVY` itself is untouched in `theme.py` and still available to
  `auth.py`'s login page, which was not opened. Verified via AST-walk plus
  a word-boundary grep that `NAVY` appears exactly once in the file (the
  import line itself) after the edit, and that every other name in the
  same import tuple is still genuinely used; `py_compile` and
  `evals/run_evals.py --dry-run` both passed clean before and after.
- Two new open items raised (see above): (1) a failed AI regeneration in
  ~7 panels redisplays the previous successful result right under the
  error banner with no staleness indicator — a user could read the old
  "✅ generated" card as evidence the failed attempt actually worked; (2)
  document-repository filename dedup is case-sensitive, the same tradeoff
  as the already-open project-name dedup item but at a different call
  site — flagged to be decided together rather than raised as a wholly
  separate item.
- Delegated a full, fresh line-by-line read of all ~2,739 lines of
  `synergyai_app.py`, explicitly primed with the current Open items list
  and the "already fixed" history to avoid re-deriving/re-reporting known
  items. The fix and two new open items above are what survived; a minor
  DRY nit (BOM/charset-decoding logic duplicated between the `.txt` and
  `.csv` branches of `extract_text_from_upload`) was also noted but judged
  low-priority polish, not a bug, and left untouched rather than risking a
  speculative refactor across two working code paths. Every other
  candidate it chased (stale multiselect state, RTM/Change Impact reading
  un-written-back editor state, the 2,000-char carryover truncation, SSRF/
  decompression-bomb guards) mapped onto an already-tracked item or a
  documented, intentional limitation.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` via a fresh
  AST-level scan (and a grep-only check of `auth.py`'s/`db.py`'s import
  lines — their logic was not opened). No drift.
- Confirmed no stale references to the deleted `otp_email.py` anywhere in
  the repo outside this log's own historical entries.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly (run #57, on `a4072d6`,
  last night's log commit): still `failure`, identical
  `[st.error] AI request failed: Connection error.` symptom on every
  fixture, same as every run since 2026-08-19. No new evidence gathered
  tonight — per the standing item's own reasoning, no new guess is
  warranted without new evidence.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.15, matching CI) to run `py_compile` and `--dry-run` against the
  real packages, both before and after the fix — all passed clean.

---

## 2026-09-27

**Committed**

- `beff96b` Show a "+N more" indicator when ScopeBot's project context
  truncates the document list

**Worth knowing**

- **Fixed — `chat_with_bot()` (~line 1746-1756) silently capped the
  document list sent to ScopeBot's system context at 10 names
  (`proj["documents"][:10]`) with no trace anything was dropped, unlike
  every other truncation point in the file (the `truncate()`/`MAX_CHARS`
  path always shows an `st.caption`).** A project with more than 10
  repository documents had ScopeBot silently unaware of the rest, with no
  way for a BA to know its answers about "what's in the repository" were
  based on a partial list. Not a design decision: purely additive text (a
  `" (+N more)"` suffix) appended only when the list is actually
  truncated; a project with 10 or fewer documents is byte-for-byte
  unaffected. Verified standalone (outside `py_compile`/dry-run) with 13
  synthetic documents (confirmed the suffix appears with the correct
  count) and 5 (confirmed no suffix, output unchanged) before committing.
- New open item raised (see above): `.docx` embedded-image extraction
  order isn't guaranteed to match reading order, unlike the PPTX/PDF
  extractors, which could misattribute a vision description to the wrong
  image. Flagged by the same review pass that found the fix above;
  plausible but needs verification against a real adversarially-ordered
  file before any fix, so left open rather than guessed at.
- Delegated a full, fresh line-by-line read of all ~2,738 lines of
  `synergyai_app.py`, explicitly primed with the current Open items list
  and the "already fixed" history to avoid re-deriving/re-reporting known
  items. The fix and new open item above are what survived; every other
  candidate it chased (redirect/timeout handling, archive-bomb guards,
  chat trimming, RTM fuzzy matching, encoding fallbacks, filename/
  case-sensitivity issues, markdown-echo of user text) mapped onto an
  already-tracked item or the already-fixed list.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` via a fresh
  AST-level scan. No drift.
- Confirmed no stale references to the deleted `otp_email.py` anywhere in
  the repo outside this log's own historical entries.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly (run #56, on
  `2454129`, last night's log commit): still `failure`, same standing
  symptom as every run since 2026-08-19 (harness step fails, "Commit
  results" and "Check quality gate" steps skipped). No new evidence
  gathered tonight — per the standing item's own reasoning, no new guess
  is warranted without new evidence.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.15, matching CI) to run `py_compile` and `--dry-run` against the
  real packages, both before and after the fix — all passed clean.

---

## 2026-09-26

**Committed**

Nothing committed tonight (aside from this log entry).

**Worth knowing**

- `synergyai_app.py` had not changed since `72fa0c8` (2026-09-23) — the
  last two nights already covered it with fresh full read-throughs and
  found nothing new. Rather than skip a third pass, delegated another
  independent full line-by-line read (all 2,735 lines) explicitly primed
  with the current Open items list and the "already fixed" history, to
  avoid re-deriving/re-reporting known items. It found nothing new and
  independently safe. Notable near-misses it ruled out rather than
  re-raised: the Business Glossary's `st.data_editor` (~line 2022) has the
  identical edits-never-written-back gap as the already-open Story/Test
  Case editors item (a third table hitting the same architecture gap, not
  a distinct new item); `.docx`/`.pptx` embedded images are decompressed
  before the size check the same way PDF images are (already covered by
  the open PDF-image item, same class); and it positively verified
  python-pptx does *not* duplicate merged-cell text the way python-docx
  does, so the already-fixed `.docx` merge-dedup logic correctly has no
  `.pptx` equivalent needed.
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` via a fresh
  AST-level scan. No drift.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly (run #55, on `e15f89d`,
  last night's log commit): still `failure`, same standing symptom as
  every run since 2026-08-19. No new evidence gathered tonight — per the
  standing item's own reasoning, no new guess is warranted without new
  evidence.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11, matching CI) to run `py_compile` and `--dry-run` against the real
  packages — both passed clean.

---

## 2026-09-25

**Committed**

- `8f58e00` Cap Streamlit server upload size to match app's own
  MAX_UPLOAD_BYTES

**Worth knowing**

- **Fixed — `.streamlit/config.toml` had no `[server]` section, so
  Streamlit's platform-level upload ceiling stayed at its default 200MB,
  far above the 20MB `MAX_UPLOAD_BYTES` the app already enforces in
  `extract_text_from_upload()` (~line 1067).** The app's own check only
  runs after Streamlit has fully accepted and buffered an upload, so with
  `accept_multiple_files=True` on the repository uploader (~line 1871) a
  user could select several files up to 200MB each, all buffered into
  server memory before the app's 20MB check ever ran on any of them. Not
  a design decision: the app had already picked the number (20MB); this
  just wires that same number into the one config knob (`maxUploadSize =
  20`) that actually gates uploads before app code runs — no new number
  chosen, no tradeoff weighed. Verified the file still parses as valid
  TOML (`tomllib.load`) with `server.maxUploadSize == 20` after the edit.
  `.streamlit/config.toml` is outside `synergyai_app.py`/`auth.py`/
  `db.py`, so this doesn't touch anything on the off-limits list.
- Delegated a full, fresh line-by-line read of all ~2,736 lines of
  `synergyai_app.py` plus `requirements.txt`, explicitly given the
  current Open items list to avoid re-raising anything already tracked.
  The upload-size-cap gap above was the only new, independently-safe
  finding; everything else matched an already-open item (e.g. CSV
  upload's cp1252 fallback is the same pattern as the already-open
  `.txt` item) or was checked and found not to be a real issue (e.g. the
  devcontainer's disabled CORS/XSRF is an intentional Codespaces-proxy
  workaround, not a bug; a one-off-by-one in `MAX_FETCH_REDIRECTS` and a
  PIL CMYK/Adobe-JPEG conversion quirk were both judgment-laden, not
  mechanical, so left unfixed).
- Independently re-verified `requirements.txt` against every third-party
  import in `synergyai_app.py`, `auth.py`, and `db.py` via a fresh
  AST-level scan (not just trusting last night's note). No drift found.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — no
  confirmed AI-output regression to act on. `evals/latest_report.md` is
  still the same stale 2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly (run #54, on
  `f8f892a`, last night's log commit): still `failure`, same standing
  symptom as every run since 2026-08-19. No new evidence gathered
  tonight — per the standing item's own reasoning, no new guess is
  warranted without new evidence.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  opened or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.15, matching CI) to run `py_compile` and `--dry-run` against the
  real packages, both before and after the fix — all passed clean.

---

## 2026-09-24

**Committed**

Nothing committed tonight (aside from this log entry).

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end (all 2735
  lines) plus `requirements.txt` and the top-of-file imports of `auth.py`/
  `db.py` only (nothing else in those two files, per standing
  instructions), explicitly excluding every item already on the Open items
  list above and everything already fixed in prior dated entries. No new,
  independently-safe finding survived review.
- Two leads the agent chased and disproved, recorded here so a future night
  doesn't re-investigate the same dead ends: (1) whether
  `_recent_chat_messages` (~line 1722-1743) dropping `is_error`-flagged
  assistant turns before sending chat history to the API could leave two
  consecutive `user` messages in a row and violate the Anthropic Messages
  API's role-alternation requirement, permanently degrading ScopeBot after
  one transient failure — checked against current Anthropic API
  documentation: consecutive same-role messages are explicitly allowed and
  get merged into a single turn server-side, not a bug; (2) whether
  removing a repository document (~line 1921-1923) could leave a stale
  filename in one of the four repo-document multiselect widgets'
  session-state-persisted selection (~lines 1996, 2160, 2294, 2427) after
  `options` shrinks, crashing the widget with a `StreamlitAPIException` —
  verified empirically with `streamlit.testing.v1.AppTest` against the
  pinned `streamlit==1.62.0`: Streamlit silently drops the stale value from
  the returned selection instead of raising, not a bug.
- Confirmed `requirements.txt` still matches every third-party import in
  `synergyai_app.py`, `auth.py`, and `db.py` (parsed each file's AST
  directly). No drift.
- Confirmed no stale references to the deleted `otp_email.py` anywhere in
  the repo outside this log's own historical entries.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — the
  Nightly Evals Action still hasn't scored a fixture since 2026-08-18 (see
  the standing open item above), so there's no confirmed AI-output
  regression to act on. `evals/latest_report.md` is still the same stale
  2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly (run #53, on `62d4a62`,
  last night's log commit): still `failure`, identical
  `[st.error] AI request failed: Connection error.` symptom on all 7
  fixtures, same as every run since 2026-08-19. No new evidence gathered
  tonight — per the standing item's own reasoning, a third guess isn't
  warranted without new evidence, and none turned up.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched beyond confirming import lines, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (matching
  CI's Python 3.11) to run `py_compile` and `--dry-run` against the real
  packages — both passed clean on the unmodified file.

---

## 2026-09-23

**Committed**

- `72fa0c8` Fix PDF annotation author fallback to trigger on empty, not just
  missing, `/T`

**Worth knowing**

- **Fixed — `extract_pdf_with_annotations()` (~line 915) used
  `obj.get('/T', 'Unknown reviewer')`, which only substitutes the fallback
  when the PDF annotation's `/T` (author) key is absent entirely.** Some
  annotation tools write a present-but-empty `/T ()` field, which this
  pattern doesn't catch, rendering the line as `- : <comment text>` with no
  author label. The equivalent Word-comment path six lines away (~line 857)
  already uses `c.author or 'Unknown reviewer'` specifically to cover the
  falsy/empty-string case too — this brings the PDF path in line with the
  already-agreed-upon behavior right next to it. Not a design decision:
  same one-line `x.get(k) or default` idiom already used elsewhere in the
  file, applied to a spot that was missed. Verified standalone (outside
  `py_compile`/dry-run) with a synthetic dict exercising empty string,
  missing key, and a normal value, confirming all three now resolve to the
  expected label; `py_compile` and `evals/run_evals.py --dry-run` both
  passed clean before and after.
- Delegated a full, fresh line-by-line read of all ~2,735 lines of
  `synergyai_app.py` plus `requirements.txt` (cross-checked against the
  current Open Items list to avoid re-raising anything already tracked);
  the fix above was the only new, independently-safe finding. Everything
  else checked — AI-call helpers, all `generate_*`/`analyze_*` functions,
  `.docx`/`.pptx`/`.pdf`/`.txt`/`.csv`/`.xlsx` parsing, the archive/
  decompression-bomb guard, `fetch_url_text`'s SSRF guard, chat-history
  windowing, project-state management, every `st.data_editor` table and
  its downstream use — matched an already-open item or wasn't a real gap
  on closer inspection.
- Confirmed `requirements.txt` still matches every third-party import in
  `synergyai_app.py`, `auth.py`, and `db.py` (parsed each file's AST
  directly rather than eyeballing import lines). No drift found.
- Confirmed no stale references to the deleted `otp_email.py` anywhere in
  the repo outside this log's own historical entries.
- Read `evals/LEARNED.md`: still no entries (empty since inception) — the
  Nightly Evals Action still hasn't scored a fixture since 2026-08-18 (see
  standing open item below), so there's no confirmed AI-output regression
  to act on. `evals/latest_report.md` is still the same stale 2026-08-18
  report.
- Checked the Nightly Evals GitHub Action directly (run #52, on `acc9e35`,
  last night's log commit): still `failure`, same standing symptom as
  every run since 2026-08-19. No new evidence gathered tonight — per the
  standing item's own reasoning, a third guess isn't warranted without new
  evidence, and none turned up.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv (Python
  3.11.15, matching CI) to run `py_compile`, `--dry-run`, and the
  standalone functional verification above against the real packages.

---

## 2026-09-22

**Committed**

Nothing committed tonight (aside from this log entry).

**Worth knowing**

- Read `synergyai_app.py` (all 2,735 lines) end to end against the current
  Open items list above, plus `requirements.txt`, looking for actual bugs,
  missing error handling, small copy/UX polish, or requirements-vs-imports
  drift. Nothing new and independently safe turned up: every gap found
  during the read either matched an item already open above (e.g. the
  2,000-char silent truncation in Documentation Generator/Story Creator,
  the dashboard counter semantics, the markdown-injection-via-user-text
  spots) or wasn't a real issue on closer inspection (e.g. the per-category
  question loop in Workshop Prep is O(n·m) but n and m are both small
  AI-returned lists, not a real cost). Rather than pad the diff, made no
  code change tonight — see the routine's own standing instruction that a
  quiet night's log entry is the deliverable, not a liability.
- Specifically checked for XSS-style injection via unescaped project names
  in `unsafe_allow_html=True` blocks (`section_header`, masthead, sidebar
  markup): the only two call sites that interpolate the user-editable
  project name (`cp`) already run it through `html.escape()` (lines ~1762,
  ~1822); every other `unsafe_allow_html` block uses only static text. No
  gap found there.
- Confirmed `requirements.txt` still matches every third-party import in
  `synergyai_app.py`, `auth.py`, and `db.py` (installed a fresh scratch
  venv from `requirements.txt` and cross-checked against each file's
  `import`/`from` lines directly — no drift in either direction).
- Read `evals/LEARNED.md`: still no entries (empty since inception) — the
  Nightly Evals Action has never actually scored a fixture since
  2026-08-18 (see the standing open item below), so there's no confirmed
  AI-output regression to act on. `evals/latest_report.md` is still the
  same stale 2026-08-18 report.
- Checked the Nightly Evals GitHub Action directly (run #51, on `78bebb5`,
  last night's log commit): still `failure`, same standing symptom as
  every run since 2026-08-19 (run #50, #49, ... unchanged). No new evidence
  gathered tonight — still needs Devarsh to check connectivity from an
  actual GitHub Actions runner to `api.anthropic.com`, per the existing
  open item.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv to run
  `python3 -m py_compile synergyai_app.py` and
  `python3 evals/run_evals.py --dry-run` — both passed clean.

---

## 2026-09-21

**Committed**

- `d906944` Truncate secondary free-text AI inputs (notes/suggestion/focus
  fields) missed by the existing MAX_CHARS guard

**Worth knowing**

- **Fixed — five AI-call functions truncated their primary context field
  but sent a secondary free-text field to the API completely unbounded.**
  `analyze_gaps`'s `notes` (~line 1401, from the Gap Detector's "Additional
  Notes / Context" `st.text_area`, ~line 2162), `generate_document` /
  `generate_data_dictionary` / `generate_asis_tobe`'s `user_suggestion`
  (~lines 1427/1446/1466, from the Documentation Generator's "Provide
  specific instructions or focus areas" `st.text_area`, ~line 2294), and
  `generate_workshop_prep`'s `project_description` / `focus_area` (~line
  1582, from `proj["description"]`'s `st.text_area` at ~line 1816 and the
  Workshop Prep `st.text_input` at ~line 2088) all had no `truncate()`
  guard, unlike every sibling primary-context field in the same functions
  and unlike `change_request_text` (fixed 2026-09-10, same bug class).
  None of these fields have a `max_chars` on their widget, so a BA pasting
  a very large block into any of them sent it to the API completely
  unbounded. Not a design decision: the fix is the identical
  `truncate()`/`MAX_CHARS`/`st.caption` idiom already used everywhere else
  in the file, just applied to five sites that were missed — no new
  threshold or wording judgment call involved.
  Verified beyond compile/dry-run: loaded the real module through the
  evals `streamlit_shim` (not isolated logic), monkeypatched
  `call_structured`/`call_text` to capture the actual outbound prompt, and
  confirmed a 300,000-character input to each of the five fields now
  produces a prompt bounded to ~`MAX_CHARS` plus fixed template text
  (previously it would have been sent in full); also confirmed a normal
  short input passes through completely unmodified (no spurious
  truncation or caption) as a regression check.
  One self-inflicted slip caught and fixed before committing: the first
  attempt at the `generate_data_dictionary` edit dropped a space between
  two sentences in that function's system prompt ("data dictionary.Identify"
  instead of "data dictionary. Identify") — an artifact of the edit tool's
  string match, not a deliberate change. Caught by reviewing `git diff`
  before running any checks; fixed immediately, confirmed clean in the
  final diff and the functional verification above.
- Checked the Nightly Evals GitHub Action directly (run #50, on `a3c2d72`,
  last night's log commit): still `failure`, same standing symptom as
  every run since 2026-08-19. No new evidence gathered tonight beyond
  confirming the status is unchanged — the 2026-09-20 entry already did
  the deep root-cause work, and this entry's own reasoning (no new guess
  without new evidence) still applies. `evals/latest_report.md` is still
  the stale 2026-08-18 report; `evals/LEARNED.md` still has no entries —
  nothing to act on or close.
- Confirmed `requirements.txt` still matches every third-party import in
  `synergyai_app.py` (unchanged from prior nights' checks; also
  independently re-verified by grepping the file's own top-level imports).
  Confirmed no stale references to the deleted `otp_email.py` anywhere in
  actual code (only in this log's own historical entries, as expected).
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv to run
  `py_compile`, `--dry-run`, and the standalone functional verification
  described above against the real packages.

---

## 2026-09-20

**Committed**

- `ae11bf5` Guard Meeting Action Items and Workshop Agenda tables against
  missing AI-JSON fields

**Worth knowing**

- **Fixed — Meeting Action Items (`action_df`, ~line 2059) and Workshop
  Prep's Agenda table (`agenda_df`, ~line 2105) were two of the three
  "remaining tables" named in the 2026-08-29 open item about
  `pd.DataFrame(...).rename(...)` blocks trusting the AI's JSON to contain
  every declared field.** Both renamed AI-returned keys to Title Case but,
  unlike every other generated table in the file (glossary, prioritization,
  data dictionary, as-is/to-be, test cases, RTM — six sites, all already
  using `.reindex(columns=[...], fill_value="")`), never reindexed
  afterward. If the AI ever omits a field across every item, these two
  would have silently dropped or misordered a column instead of showing a
  blank cell like every other table does. Verified standalone against the
  exact code pattern with a synthetic item missing a key in one row: the
  reindex guarantees the column exists (so a field the model omits across
  every item can't crash a downstream reference to it), matching the exact
  behavior of the already-fixed glossary table on the same input shape —
  including its one known cosmetic limitation, a `NaN` cell (not an empty
  string) when only *some* rows of an existing column are missing the key,
  which is pandas' own `DataFrame` construction behavior, predates this
  fix, and is identical across all eight sites now using this pattern.
  Checked the third table the 2026-08-29 item named as at-risk — Workshop
  Prep's "Questions to Ask" (~line 2115-2124) — and it turns out not to use
  a DataFrame at all; it iterates with `q.get("category", "Other")` /
  `q.get("question", "")`, already immune to a missing key. That leaves
  only the Stories table still exposed to this pattern, which is already
  fully tracked by the separate open "User Stories table shows raw dict
  keys" item below (a different, larger fix — a display-vs-storage split,
  not a one-line reindex) — so the 2026-08-29 item is now fully resolved
  and removed from Open items above rather than carried forward.
- **Correction to the 2026-09-15 open item on `get_client()`'s comment
  (removed from Open items above, not carried forward).** That entry
  claimed the comment's reference to `httpx2.Client` was likely a typo
  since no such package could be found on PyPI or in `requirements.txt`.
  Independently re-verified tonight and found that claim wrong:
  `httpx2` is a real, current PyPI package (`httpx2==2.13.0`, "The next
  generation HTTP client," by the original `httpx` author), and it *is* a
  genuine transitive dependency of the pinned `anthropic==1.1.0` — the
  Nightly Evals job's own pip-install log (run #49, last night) lists
  `httpx2-2.13.0` being installed alongside `anthropic-1.1.0`, and
  `pip show httpx2` in a fresh venv confirms `Required-by: anthropic`.
  Inspected `anthropic.Anthropic.__init__`'s actual signature directly:
  it types `http_client: httpx2.Client | None = None`, exactly matching
  the comment's technical claim. It's not in `requirements.txt` because
  `requirements.txt` intentionally pins only direct dependencies (see the
  file's own header note) — `httpx2` is transitive, same as `httpcore2`,
  `anyio`, etc. right above/below it in the same install log. So the
  comment at ~line 583-590 needed no correction and no deletion; this was
  a case of the routine's own prior-night conclusion being wrong, not the
  code. No code or comment change made — flagging the correction here per
  the log's own append-only convention rather than editing the 2026-09-15
  entry that's no longer present now that the item is resolved.
- Re-checked the Nightly Evals GitHub Action directly (run #49, on
  `8b74569`, last night's log commit): still `failure`, identical
  `[st.error] AI request failed: Connection error.` symptom on every one
  of the 7 fixtures, same as every run since 2026-08-19. The httpx2
  correction above doesn't explain or fix this — a fresh venv in this
  routine's own environment installs the identical `httpx2==2.13.0` and
  successfully reaches `api.anthropic.com` (confirmed with a deliberately
  invalid API key: got back a real `401 AuthenticationError` from the API,
  not a connection error), so `httpx2` itself isn't broken in general; the
  failure is specific to something about the GitHub Actions runner's
  network path, not a library-naming problem. No change to the standing
  Open items entry on this — still needs Devarsh to check connectivity
  from an actual GitHub Actions runner to `api.anthropic.com` directly.
  `evals/latest_report.md` is still the stale 2026-08-18 report;
  `evals/LEARNED.md` still has no entries — nothing to act on or close.
- Confirmed `requirements.txt` still matches every third-party import in
  `synergyai_app.py` (unchanged from prior nights' checks). Confirmed no
  stale references to the deleted `otp_email.py` anywhere outside this
  log's own historical entries.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv to run
  `py_compile`, `--dry-run`, and the standalone functional verification
  described above against the real packages.

---

## 2026-09-19

**Committed**

- `c4c803f` Fix ScopeBot's steer-back prompt naming two nonexistent module
  names
- `cb6aef6` Fix `build_docx_from_markdown` leaking raw markdown emphasis in
  headings/lists

**Worth knowing**

- `synergyai_app.py` had not changed since last night's commit (`83322f2`),
  and last night's entry already records a background agent reading it end
  to end. Rather than repeat that same full pass on an unchanged file, ran
  a second-pass review agent tonight specifically primed with the current
  Open items list, to surface things a first full read-through could miss
  without re-deriving (and re-reporting) the same ~25 known items. It did;
  the two fixes above are what survived cross-referencing against that
  list.
- `Story Creator` / `Meeting Actionizer` (the old ScopeBot prompt wording)
  were never real tab names in this file as far as this routine can tell —
  this looks like the prompt was written to intended/early names that
  drifted from the actual `st.tabs([...])` labels (~line 1789:
  "Agile Story & Backlog Creator", "Meeting Intelligence & Actionizer"),
  not a recent regression. Comment-and-adjacent-string fix only; no
  behavior change beyond what ScopeBot tells users to go look for.
- `build_docx_from_markdown` fix verified beyond compile/dry-run: called
  directly via the evals `streamlit_shim` against a markdown sample mixing
  `**bold**`/`*italic*`/`~~strike~~` inside a heading, a `-` bullet, a `*`
  bullet, and a numbered item — all now export as clean text. Left one
  related edge case unfixed and out of scope for tonight: a line with 5+
  leading `#` (e.g. `##### Sub-heading`) still falls through to the plain
  paragraph branch with the literal `#####` characters printed, since the
  function only special-cases heading levels 1-4. Judged too speculative
  to fix blind (whether the AI's document-generation prompts ever actually
  produce a 5th-level heading is unconfirmed, and picking a heading-depth
  cap is a small design choice, not a pure bug fix), so not logged as a
  new open item either — flagging here only in case it turns up for real
  later.
- Checked the Nightly Evals GitHub Action directly (run #48, on `d37c468`,
  last night's log commit): still `failure`, same
  `[st.error] AI request failed: Connection error.` symptom as every run
  since 2026-08-19. No change to the standing Open items entry.
  `evals/latest_report.md` is still the stale 2026-08-18 report;
  `evals/LEARNED.md` still has no entries — nothing to act on or close.
- Confirmed `requirements.txt` still matches every third-party import in
  `synergyai_app.py` (unchanged from last night's check; the file's import
  lines did not change).
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not opened
  or touched, per standing instructions.
- No Python dependencies were pre-installed in this environment (fresh
  container); installed `requirements.txt` into a scratch venv to run
  `py_compile`, `--dry-run`, and the `build_docx_from_markdown` functional
  check above against the real packages.

---

## 2026-09-18

**Committed**

- `83322f2` Fix UTF-16/UTF-32 CSV uploads silently decoding as garbled
  cp1252 text

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end (all 2705
  lines, explicitly excluding every item already sitting in Open items
  above and everything already fixed in prior dated entries) and
  `requirements.txt` against actual imports — no drift (every third-party
  import maps to a pinned package; `streamlit-authenticator` remains
  unused in this file by design, for `auth.py`, which was not opened).
- **Fixed — `.csv` uploads had no BOM/charset detection, unlike the `.txt`
  branch three lines above it in the same function.** The old code tried
  `pd.read_csv(uploaded_file)` (implicit UTF-8) and fell back to
  `encoding="cp1252"` on any `UnicodeDecodeError`; `cp1252` maps every
  byte 0-255 to some character, so it can never itself raise. Confirmed
  directly against the pinned `pandas==3.0.5`: a UTF-16-encoded CSV (a
  plausible Excel "Unicode Text" export saved with a `.csv` extension)
  triggers the `UnicodeDecodeError` on the UTF-8 attempt as expected, but
  the cp1252 fallback then silently produces garbage column headers/rows
  (`ÿþN`, all-NaN data) with no error anywhere — same charset-handling bug
  class already fixed for Source URL fetches (2026-09-05, 2026-09-16) and
  `.txt` uploads (2026-09-13), just recurring in a third, previously-
  uncovered code path. Fix mirrors the `.txt` branch's existing BOM-sniff
  order (UTF-32 checked before UTF-16, since a UTF-32 LE BOM's first two
  bytes are identical to the UTF-16 LE BOM) and hands the decoded text to
  `pd.read_csv` via `io.StringIO`. Verified beyond compile/dry-run: ran
  the actual `extract_text_from_upload()` end-to-end (via the evals
  `streamlit_shim`, not isolated logic) against UTF-8, UTF-8-with-BOM,
  UTF-16, UTF-32, and legacy cp1252 CSV bytes — all five now decode
  correctly; also re-checked the plain `.txt` path and an unsupported
  extension as regressions, both unaffected. Also confirmed the empty-CSV
  edge case (`pandas.errors.EmptyDataError`, a `ValueError` subclass)
  behaves identically before and after, so it's still caught by the
  function's existing `except ValueError` branch.
- No new open items raised tonight. The same review agent's other
  observations (embedded-image bytes read before a size check in the
  docx/pptx paths, a URL-fetch error path surfacing raw exception text,
  case-sensitive document-repo name dedup) were all confirmed to already
  be the same bug classes as existing Open items above (PDF image
  decompression, raw exception text, case-sensitive name dedup
  respectively), just recurring in adjacent spots — not logged as
  separate new items.
- Checked the Nightly Evals GitHub Action directly (run #47, on `6c6d0e8`,
  last night's commit): failed with the identical
  `[st.error] AI request failed: Connection error.` symptom on every one
  of the 7 fixtures, same as every run since 2026-08-19. No new
  diagnostic information — status on the standing Open items entry is
  unchanged. `evals/latest_report.md` is still the same stale 2026-08-18
  report; `evals/LEARNED.md` still has no entries — nothing to act on or
  close there.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read beyond confirming import lines, per standing
  instructions.
- This environment again had no Python dependencies pre-installed (fresh
  container); installed `requirements.txt` into a scratch venv to run
  `py_compile`, `--dry-run`, and the additional targeted functional
  verification described above against the real packages — no changes to
  the environment's own packages.

---

## 2026-09-17

**Committed**

- `44fc89b` Remove unused BORDER import from theme in synergyai_app.py

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end (all 2705
  lines, explicitly excluding every item already sitting in Open items
  above and everything already fixed in prior dated entries) and
  `requirements.txt` against actual imports — no drift. The only finding
  was the dead `BORDER` import fixed tonight; every other candidate it
  initially flagged turned out to already be covered by an existing open
  item (the six `generate_*` empty-result item covers the only
  `pd.DataFrame(...).rename(...)` blocks still missing the
  `reindex(fill_value="")` guard) or already fixed in a prior night's
  entry.
- No stale references to the deleted `otp_email.py` anywhere in the
  codebase (only in this log's own historical entries, which is expected
  and correctly left alone since the log is append-only).
- `evals/latest_report.md` is still the same stale 2026-08-18 report
  (Nightly Evals Action still failing per the standing open item, no new
  evidence tonight). `evals/LEARNED.md` still has no entries — nothing to
  act on or close there.
- This environment again had no Python dependencies pre-installed (fresh
  container); installed `requirements.txt` into a scratch venv to run
  `py_compile` and `--dry-run` against the real packages rather than
  skipping verification. No repository files changed by this.

---

## 2026-09-16

**Committed**

- `f18f8b7` Fix mojibake on text/plain Source URL fetches with no declared charset
- `e7902ae` Stop resending failed ScopeBot replies to the model as real turns

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end (all 2694
  lines, explicitly excluding every item already sitting in Open items
  above and everything already fixed in prior dated entries) and
  `requirements.txt` against actual imports — no drift.
- **Fixed — `fetch_url_text`'s `text/plain` branch had the exact mojibake
  bug the HTML branch was fixed for on 2026-09-11 (`e19a372`).**
  `resp.encoding = resp.encoding or "utf-8"` never actually falls back,
  since `requests` defaults `resp.encoding` to `ISO-8859-1` (a truthy
  value) whenever `Content-Type` omits a charset — a plain-text page
  served with no declared charset (common) silently mojibake'd every
  non-ASCII character. Now reuses the same `declared_charset` guard the
  HTML path already uses: only trust `resp.encoding` when the header
  actually named one, default to UTF-8 otherwise.
- **Fixed — a failed ScopeBot reply was permanently baked into the chat
  context sent back to the model.** When `chat_with_bot()` returned `None`
  on an API error, the on-screen fallback text ("Sorry, I couldn't
  process that...") was appended to `chat_history` exactly like a real
  assistant turn, and `_recent_chat_messages` had no way to tell the
  difference — so a single transient failure (rate limit, network blip)
  stayed in the model's context for up to the next ~10 exchanges,
  producing confused/apologetic follow-up answers with no visible cause.
  The fallback still displays and stays in the on-screen transcript
  unchanged; it's now flagged `is_error` and filtered out of what
  `_recent_chat_messages` sends to the API.
- Considered and rejected: the same review agent also flagged CSV
  uploads as missing a UTF-8 BOM strip (`pd.read_csv(uploaded_file)`,
  unlike the `.txt` branch's `utf-8-sig` handling). Reproduced against
  the actual pinned `pandas==3.0.5` before touching anything: a
  BOM-prefixed CSV's header already comes back clean (`'Name'`, not
  `'﻿Name'`) with plain `pd.read_csv`, no `utf-8-sig` needed — this
  version of pandas already strips it. Not a real bug; no code change
  made. Flagging the near-miss so a future night doesn't re-propose the
  same fix without re-checking against the pinned version first.
- `evals/latest_report.md` is still the same stale 2026-08-18 report
  (Nightly Evals Action still failing per the standing open item, no new
  evidence tonight). `evals/LEARNED.md` still has no entries — nothing to
  act on or close there.
- This environment had no Python dependencies pre-installed at all
  (fresh container); installed `requirements.txt` into a scratch venv to
  actually run `py_compile` and `--dry-run` against the real packages
  rather than skipping verification. No repository files changed by this.

---

## 2026-09-15

**Committed**

- `2c002da` Close the URL fetch response on an HTTP error status
- `1dd8e81` Fix repo-upload overwrite notice suppressed by a duplicate-in-batch name
- `6354da5` Show a notice when Gap Detector's upload is saved to the repository
- `7e47d36` Stop overclaiming Jira/Azure DevOps import compatibility on stories CSV

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end (all 2684
  lines, explicitly excluding every item already sitting in Open items
  above and everything already fixed in prior dated entries) and
  `requirements.txt` against actual imports — no drift (every top-level
  import maps to a pinned package or the stdlib, and every pinned package
  is used; `streamlit-authenticator` remains unused in this file by
  design, for `auth.py`, which was not opened).
- **Fixed — the repository-upload success message never mentioned an
  overwrite when the same filename was also repeated within the upload
  batch.** The check was `elif f.name in existing_names`, so a name that
  hit the "repeated in this batch" branch could never also hit the
  "replaced an existing document" branch, even though `add_doc_to_repo`
  overwrote the existing document either way. Changed to two independent
  `if`s so both notices can fire together.
- **Fixed — checking "Also add this file to the project's document
  repository" in the Elicitation Analysis (Gap Detector) tab gave no
  feedback at all**, unlike the equivalent upload flow in the Project &
  Documents tab. Now shows a one-line caption saying whether the document
  was added or replaced an existing one with the same name.
- **Fixed — the Backlog Stories CSV download button was the only CSV
  export in the app claiming a specific external tool's import format**
  ("Jira/Azure DevOps import format"), but its columns are the raw story
  fields and don't match either tool's actual bulk-import headers.
  Relabeled to match the plain "Download as CSV (.csv)" wording every
  other CSV button in the file already uses.
- **Fixed — `fetch_url_text`'s final response was left open on an HTTP
  error status.** Every other early-exit path in the function (redirect
  loop, disallowed content-type, oversized body) already calls
  `resp.close()` before raising; `raise_for_status()` on the last
  response didn't, leaving the connection to be reclaimed only by GC/pool
  timeout on any 4xx/5xx page. Not a behavior change from the caller's
  perspective (the `HTTPError` is still raised and already handled), just
  a resource-cleanliness fix consistent with the function's existing
  pattern.
- One new open item raised above: a comment in `get_client()` references
  a nonexistent `httpx2.Client`, almost certainly a typo/leftover from the
  original SDK-version diagnosis. Left alone deliberately — this is the
  exact function involved in the 2026-08-26 production break, and this
  routine isn't confident enough in the underlying technical claim to
  guess at correct replacement wording, comment-only change or not.
- Considered and did not report: whether `.pptx` table cell extraction
  needs the same merge-dedup logic as `.docx` — python-pptx wasn't
  installed in the review environment to verify whether pptx actually
  returns duplicated text for merged cells (unlike python-docx, where it
  confirmed does), so this was left unconfirmed rather than raised as a
  guessed finding.
- `evals/latest_report.md` is still the same stale 2026-08-18 report
  (Nightly Evals Action still failing per the standing open item, no new
  evidence tonight). `evals/LEARNED.md` still has no entries — nothing to
  act on or close there.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read beyond confirming import lines, per standing
  instructions.
- `python3 -m py_compile synergyai_app.py` and `evals/run_evals.py
  --dry-run` both passed on the unmodified file before any change, and
  again after all four of tonight's commits combined; dependencies
  weren't preinstalled in this session's environment, so a throwaway venv
  was created from `requirements.txt` (as in prior nights) to run the
  dry-run check — no changes to the environment's own packages.

## 2026-09-14

**Committed**

- `c54ec76` Fix "Added N document(s)" over-counting on duplicate filenames in a batch upload
- `088ecb2` Show truncation ellipsis on the Gap Detector's notes preview

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end (all 2682
  lines, explicitly excluding every item already sitting in Open items
  above and everything already fixed in prior dated entries) and
  `requirements.txt` against actual imports — no drift (every top-level
  import maps to a pinned package or the stdlib, and every pinned package
  is used; `streamlit-authenticator` remains unused in this file by
  design, for `auth.py`, which was not opened).
- **Fixed — the repository-upload success message over-counted documents
  when a batch contained duplicate filenames.** `add_doc_to_repo()`
  replaces any existing document with the same name, so a batch with the
  same filename twice only ever produces one distinct document in the
  repository, but the old code incremented `added` once per loop
  iteration with readable text rather than once per distinct name — the
  accompanying "appeared more than once" note explained the overwrite,
  but the headline count was still wrong. Fixed by counting
  `len(seen_this_batch)` after the loop instead.
- **Fixed — the Gap Detector's "Notes accounted for" preview truncated to
  200 characters with no indicator**, unlike every other truncation
  point in the file (all of which show an explicit notice when they cut
  text off). Now appends "…" when the note was actually longer than the
  preview shown.
- Three new open items raised above: unbounded growth of the Change
  Impact Analyzer's history list (a distinct list from the already-open
  chat-transcript item, same class of problem); "Build / Refresh RTM"
  silently overwriting `rtm_rows` with no confirmation (low-stakes today,
  becomes a real risk if the already-open "edits aren't persisted" item
  is ever fixed); and `.docx` table extraction not deduping
  vertically-merged (row-spanning) cells, unlike its existing handling of
  horizontally-merged ones. None are mechanical fixes — each needs a
  design call, so none were attempted.
- `evals/latest_report.md` is still the same stale 2026-08-18 report
  (Nightly Evals Action still failing per the standing open item, not
  re-investigated further tonight — no new evidence). `evals/LEARNED.md`
  still has no entries (open or closed) — nothing to act on or close
  there tonight.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read beyond confirming import lines, per standing
  instructions. Confirmed no stale references to the deleted
  `otp_email.py` remain anywhere in the repo (only in this log's own
  past entries, as expected).
- `python3 -m py_compile synergyai_app.py` and `evals/run_evals.py
  --dry-run` both passed on the unmodified file before any change, and
  again after each of tonight's two commits; dependencies weren't
  preinstalled in this session's environment, so a throwaway venv was
  created from `requirements.txt` (as in prior nights) to run the
  dry-run check — no changes to the environment's own packages.

## 2026-09-13

**Committed**

- `7b73389` Fix UTF-32 BOM misdetected as UTF-16 in .txt uploads
- `19c0eb8` Sort Business Glossary terms case-insensitively

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end (all
  2676 lines, explicitly excluding every item already sitting in Open
  items above and everything already fixed in prior dated entries) and
  `requirements.txt` against actual imports — no drift (re-confirmed
  directly too: every top-level import maps to a pinned package or the
  stdlib, and every pinned package is used; `streamlit-authenticator` is
  unused in this file by design, documented as being for `auth.py`,
  which was not opened).
- **Fixed — a UTF-32-encoded `.txt` upload was silently decoded as
  UTF-16, producing garbled text with no error.** `extract_text_from_
  upload`'s `.txt` branch (~line 1078) checked only the first two bytes
  for a UTF-16 BOM (`\xff\xfe` or `\xfe\xff`), but a UTF-32 LE BOM's
  first two bytes are the identical `\xff\xfe` — `bytes.decode("utf-16")`
  on UTF-32 bytes doesn't raise, it just produces mojibake (confirmed
  directly: decoding UTF-32 LE-encoded "hello" as UTF-16 yields spaced-
  out garbage, not an exception). Fixed by checking the 4-byte UTF-32 LE
  and BE BOM patterns first, before the narrower 2-byte UTF-16 check.
  Verified standalone through the app's own code (not just in
  isolation): a UTF-32 LE upload now extracts cleanly, a UTF-16 LE
  upload is unaffected (regression check), and a plain UTF-8 upload is
  unaffected.
- **Fixed — the Business Glossary table sorted terms ASCII-case-
  sensitively, not alphabetically.** `gl_df.sort_values("Term")`
  (~line 1977) used pandas' default string sort, so every uppercase-
  initial term sorted before every lowercase-initial term (e.g. "Zebra"
  before "api") — confusing for a BA scanning an alphabetized glossary.
  Fixed with a case-folded sort key. Verified standalone: `["Zebra",
  "api", "Banana", "apple"]` now sorts to `["api", "apple", "Banana",
  "Zebra"]`.
- Two new open items raised above: `fetch_url_text`'s per-read (not
  total) timeout, and case-sensitive project-name deduplication. Both
  need a small design call (a timeout ceiling/strategy; a
  case-insensitive-uniqueness policy decision) rather than being
  mechanical fixes.
- `evals/latest_report.md` is still the same stale 2026-08-18 report
  (Nightly Evals Action still failing per the standing Open items entry
  — not re-investigated further tonight, no new evidence).
  `evals/LEARNED.md` still has no entries (open or closed) — nothing to
  act on or close there tonight.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read beyond confirming import lines, per standing
  instructions. Confirmed no stale references to the deleted
  `otp_email.py` remain anywhere in the repo.
- `python3 -m py_compile synergyai_app.py` and `evals/run_evals.py
  --dry-run` both passed on the unmodified file before any change, and
  again after each of tonight's two commits; dependencies weren't
  preinstalled in this session's environment, so a throwaway venv was
  created from `requirements.txt` (as in prior nights) to run the
  dry-run check and the additional standalone verification described
  above — no changes to the environment's own packages.

## 2026-09-12

**Committed**

- `6fcbee4` Warn when a repo upload silently overwrites an existing
  document

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end
  (~2666 lines, excluding everything already in Open items and every
  prior dated entry) looking for new, safe, narrowly-scoped issues.
  Two findings came back: the overwrite-warning gap fixed tonight, and
  the markdown-escaping issue above (left as suggest-only, per its own
  reasoning — the seemingly-obvious fix doesn't work, and severity is
  low/cosmetic, not security-relevant).
- **`6fcbee4` verified beyond compile/dry-run:** before committing, ran
  the upload handler's dedup/overwrite logic in isolation against three
  cases in the same batch (a name matching an existing repo document, a
  name repeated twice within the batch, and a genuinely new name) and
  confirmed the message correctly distinguishes "replaced an existing
  document" from "appeared more than once in this selection" and that
  the final repository still ends up with exactly one entry per name.
- `requirements.txt` was checked directly against actual imports in both
  `synergyai_app.py` and `auth.py`/`db.py`'s import lines — no drift.
- `evals/latest_report.md` is still the same stale 2026-08-18 report
  (Nightly Evals Action still failing per the standing Open items
  entry — not re-investigated further tonight, no new evidence).
  `evals/LEARNED.md` still has no entries (open or closed) — nothing to
  act on or close there tonight.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read beyond confirming import lines, per standing
  instructions. Confirmed no stale references to the deleted
  `otp_email.py` remain anywhere in the repo.
- `python3 -m py_compile synergyai_app.py` and
  `evals/run_evals.py --dry-run` both passed on the unmodified file
  before any change, and again after tonight's edit; dependencies
  weren't preinstalled in this session's environment, so a throwaway
  venv was created from `requirements.txt` (as in prior nights) to run
  the dry-run check — no changes to the environment's own packages.

## 2026-09-11

**Committed**

- `e19a372` Fix Source URL fetch mojibake on pages with no Content-Type
  charset
- `f8673cf` Fix merged Word table cells duplicating text in extracted
  content

**Worth knowing**

- **`e19a372` root cause:** `requests` defaults `resp.encoding` to
  `ISO-8859-1` (RFC 2616) whenever a `Content-Type: text/html` response
  omits a `charset` param — which is the common case for UTF-8 pages
  that only declare their charset via a `<meta>` tag, since most modern
  sites do exactly that. The pre-existing `resp.encoding or "utf-8"`
  fallback never fired because that RFC default is truthy, not `None`,
  so every such page was decoded as Latin-1 and sent to Claude (and
  shown to the BA) as mojibake, with no error anywhere. Verified the
  exact behavior against the pinned `requests==2.34.2` directly before
  touching anything. Fix hands BeautifulSoup the raw bytes so its own
  sniffer (BOM / `<meta charset>`) does the work, only passing the
  header's encoding as a hint when the server actually declared one —
  tested all three cases (no header charset, explicit non-UTF-8 header
  charset with no `<meta>` tag, `text/plain`) with mocked responses
  before committing.
- **`f8673cf` root cause:** python-docx returns the identical `Cell`
  object once per grid column a horizontally-merged cell spans, so the
  original `[cell.text for cell in row.cells]` turned any merged
  header/grouping cell (common in requirements tables) into repeated
  text in the extracted line. Fix dedupes consecutive cells by object
  identity, not text content — verified directly with python-docx that
  this correctly leaves two *distinct* adjacent cells holding equal
  text alone, and that vertically-merged cells (a separate case, each
  row still correctly shows its own content) are unaffected.
- Both fixes went further than the background review agent's own
  report: the agent flagged the docx merge-duplication finding as
  "suggest only, not safe to auto-fix," citing no real merged-cell
  sample document to verify against. Before accepting that, a synthetic
  merged-cell `.docx` was built and run through the actual
  `extract_docx_with_formatting()` end-to-end (not just the isolated
  cell-iteration logic), which resolved the agent's stated uncertainty
  directly — the fix was then applied. The agent's third finding (PDF
  embedded-image decompression, below) was left as suggest-only for a
  different reason — no adversarial PDF sample was available to verify
  a fix against, and a partial fix only bounds cumulative damage rather
  than the actual risk — so that one is a new open item, not a fix.
- A background review agent read `synergyai_app.py` end to end
  (~2650+ lines, excluding everything already in Open items and every
  prior dated entry) looking for new, safe, narrowly-scoped issues.
  `requirements.txt` was checked directly against actual imports in
  both `synergyai_app.py` and `auth.py` — no drift (all third-party
  imports map onto a pinned requirement; standard-library imports need
  no entry).
- One new open item raised above: PDF embedded images are fully
  decompressed into memory before any size check runs, unlike zip-backed
  (docx/pptx) uploads which are checked before extraction.
- Checked the Nightly Evals GitHub Action directly: last night's
  scheduled run (#40, on `7c26e49`, the commit this routine started
  from tonight) failed with the standing symptom, same as every run
  since 2026-08-19. No new diagnostic information — status on the
  standing Open items entry is unchanged; not re-investigated further
  per that entry's own reasoning (a third guess at the same symptom
  isn't warranted without new evidence).
- `evals/LEARNED.md` still has no entries (open or closed) — nothing to
  act on or close there tonight.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read beyond confirming import lines, per standing
  instructions. Confirmed no stale references to the deleted
  `otp_email.py` remain anywhere in the repo.
- `python3 -m py_compile synergyai_app.py` and
  `evals/run_evals.py --dry-run` both passed before each of tonight's
  two commits; dependencies weren't preinstalled in this session's
  environment, so a throwaway venv was created from `requirements.txt`
  (as in prior nights) to run the dry-run check and the additional
  targeted functional verification described above — no changes to the
  environment's own packages.

## 2026-09-10

**Committed**

- `fbb8436` Truncate change_request_text before sending to the API, like
  every other primary AI input (this single commit also carries the
  Process Transcript fix below — see Worth knowing)

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end (all
  ~2650 lines, explicitly excluding every item already sitting in Open
  items above and everything already fixed in prior dated entries) and
  `requirements.txt` against actual imports in both `synergyai_app.py`
  and `auth.py`'s import lines — no drift.
- **Fixed — `generate_change_impact()`'s `change_request_text` was the
  one primary AI-input field in the file with no `truncate()`/
  `MAX_CHARS` guard.** Verified directly by reading the function and
  its only call site (~line 2504, Change Request Impact Analyzer):
  `change_request_text` comes from an unbounded `st.text_area` with no
  `max_chars`, while the function's other argument (`existing_context`)
  was already truncated two lines below with a caption. A BA pasting a
  long change request (e.g. a multi-paragraph email thread) had it sent
  to the API completely unbounded with no notice. Now truncated with
  the identical pattern already used for `existing_context`.
- **Fixed — the Process Transcript button showed a second, redundant
  "Couldn't extract any readable text" error stacked on top of
  `extract_text_from_upload`'s own message.** Verified directly that
  `extract_text_from_upload` already shows a specific `st.error`/
  `st.warning` on every code path that returns empty text for the only
  two file types this uploader accepts (`.txt`, `.docx`); the call site
  (~line 1977) then added its own generic error on the same condition.
  Matches the file's two other call sites of `extract_text_from_upload`,
  neither of which double-messages. Fix removes the duplicate; the
  branch that skips `process_meeting()` on empty text is unchanged.
- Both fixes above landed in a single commit (`fbb8436`) rather than
  two separate ones — a staging oversight, not intentional bundling.
  Each was independently verified before being applied and is
  self-contained; noted here so the commit list above isn't misread as
  one fix covering two unrelated call sites.
- One new open item raised above: individual chat messages are
  silently truncated for the API with no on-screen trace anywhere —
  distinct from the already-open "chat transcript display never
  trimmed" item, which is about unbounded *display* growth, not this
  invisible per-message truncation.
- Checked the Nightly Evals GitHub Action directly: last night's
  scheduled run (#39, on `b2d5595`, the commit this routine started
  from tonight) failed with the identical
  `[st.error] AI request failed: Connection error.` symptom on every
  one of the 7 fixtures, same as every run since 2026-08-19. No new
  diagnostic information — status on the standing Open items entry is
  unchanged.
- `evals/LEARNED.md` still has no entries (open or closed) — nothing to
  act on or close there tonight.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read beyond confirming import lines, per standing
  instructions. Confirmed no stale references to the deleted
  `otp_email.py` remain anywhere in the repo.
- `python3 -m py_compile synergyai_app.py` and
  `evals/run_evals.py --dry-run` both passed before committing;
  dependencies weren't preinstalled in this session's environment, so a
  throwaway venv was created from `requirements.txt` to run the
  dry-run check (no changes to the environment's own packages).

## 2026-09-09

**Committed**

- `1df5b19` Warn when duplicate filenames in one upload batch silently
  overwrite each other

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end (all
  ~2634 lines, explicitly excluding every item already sitting in Open
  items above and everything already fixed in prior dated entries) and
  `requirements.txt` against actual imports — no drift, confirmed
  directly (every top-level import in `synergyai_app.py` and the
  import lines of `auth.py` map to a pinned package or the stdlib).
- **Fixed — the "Add to Repository" button's success count didn't
  reflect that two files with the same name in one upload batch
  silently overwrite each other.** `add_doc_to_repo()` (~line 547)
  dedupes by name, replacing any existing document with a matching
  name; the button handler (~line 1810) counted every processed file
  toward "Added N document(s)" with no check for same-batch name
  collisions, so a user who selected two same-named files (plausible
  via drag-and-drop from different folders, or multiple file-picker
  invocations before hitting the button) silently lost the first
  file's content with a success message implying nothing was lost.
  Verified directly by reading `add_doc_to_repo` and the call site
  before fixing. Fix tracks repeated filenames within the batch and
  appends a note to the success message naming them and stating only
  the last version of each was kept — narrow, self-contained, no
  AI/prompt/auth involvement, no change to the underlying
  last-write-wins storage behavior.
- Two new open items raised above from the same review: no cap on
  repository size/document count per project, and the chat transcript
  display growing unbounded (only what's sent to the API is capped).
  Both are product/UX decisions (what limit, what happens at the
  limit, truncate vs. paginate), not mechanical fixes.
- Checked the Nightly Evals GitHub Action directly (not just the stale
  `evals/latest_report.md`, still dated 2026-08-18): last night's run
  (#38, on `3c286ba`) failed with the identical
  `[st.error] AI request failed: Connection error.` symptom on every
  fixture, same as every run since 2026-08-19. No new diagnostic
  information — status on the standing Open items entry is unchanged.
- `evals/LEARNED.md` still has no entries (open or closed) — nothing
  to act on or close there tonight.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read beyond confirming import lines / docstring headers,
  per standing instructions. Confirmed no stale references to the
  deleted `otp_email.py` remain anywhere in the repo.
- `python3 -m py_compile synergyai_app.py` and
  `evals/run_evals.py --dry-run` both passed before committing;
  `bs4`/other dependencies weren't preinstalled in this session's
  environment, so a throwaway venv was created from `requirements.txt`
  to run the dry-run check (no changes to the environment's own
  packages).

## 2026-09-08

**Committed**

- `3dae7f7` Show empty-state messages for Key Decisions, Recommended Next
  Actions, and Workshop Prep agenda/questions

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end (all 2624
  lines, explicitly excluding every item already sitting in Open items
  above and everything already fixed in prior dated entries) and
  `requirements.txt` against actual imports — no drift.
- **Fixed — three more fields silently render nothing when the AI validly
  returns an empty list, same bug class as the already-open "six
  `generate_*` functions give no UI feedback on an empty result" item but
  in three different functions not on that item's list.** `process_meeting`
  (~line 1981) showed no message at all for an empty `decisions` list, even
  though `action_items` two lines below it already has an explicit `else:
  st.caption(...)` for the same case. `generate_change_impact` (~line 2508)
  had the identical gap for `recommended_actions`, with `affected_
  requirements` directly above it already handling it. `generate_workshop_
  prep` (~line 2036-2047) had it for both `agenda` and `questions`, with no
  sibling field in that block handling it either way. All three verified
  by reading the exact code (not just the agent's report) before fixing;
  each fix copies the sibling `else: st.caption(...)` idiom already
  present and working in the same function, so no new UX wording was
  invented — this is why these were safe to fix directly rather than left
  for the standing open item (that one needs a wording decision across six
  *different* functions that have no existing sibling pattern to copy).
- Two secondary observations came up but weren't logged as new open items:
  (1) the "Build / Refresh RTM" button fully overwrites `proj["rtm_rows"]`
  from scratch, discarding any hand-edits made in the RTM's own
  `st.data_editor` if the user regenerates afterward — same class of gap
  as the already-open "editor edits never written back to project state"
  item, just widening it to a fourth table (RTM) rather than a separate
  issue, matching how the Glossary/RTM widening was handled on 2026-08-30;
  (2) `fetch_url_text`'s Content-Type check (added 2026-09-05) only
  rejects a fixed list of known-binary types, so a server that omits the
  header entirely still sails through to the HTML parser — narrow,
  low-likelihood in practice, and adjacent to the already-open `.txt`
  binary-content item rather than a new decision on its own.
- Checked the Nightly Evals GitHub Action run history directly: last
  night's scheduled run (#37, on `82f6aab`) also failed, identical shape
  and identical `[st.error] AI request failed: Connection error.` symptom
  on every fixture as every run since 2026-08-19. No new diagnostic
  information in the job log beyond what's already in the standing Open
  items entry — status unchanged, no new guess warranted.
- `evals/LEARNED.md` still has no entries (open or closed) — nothing to
  act on or close there tonight.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read beyond confirming their locations/import lines, per
  standing instructions.

## 2026-09-07

**Committed**

- `a8658ec` Catch all zipfile parse failures, not just
  BadZipFile/OSError, in archive safety check

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end
  (explicitly excluding every item already sitting in Open items
  above and everything already fixed in prior dated entries) and
  `requirements.txt` against actual imports — no drift (every
  installed package version in a fresh venv matched the file's pins
  exactly, `pip list` cross-checked against `requirements.txt`).
- **Fixed — a corrupted zip-backed upload (.docx/.pptx/.xlsx) with a
  malformed central-directory filename entry crashed the app instead
  of showing the existing "isn't a readable Office document" message.**
  `_assert_safe_archive` (~line 1016) only caught
  `zipfile.BadZipFile`/`OSError` around
  `zipfile.ZipFile(uploaded_file)`, but the constructor can also raise
  `UnicodeDecodeError` while parsing a central-directory entry whose
  UTF-8 flag bit is set but whose filename bytes aren't valid UTF-8 —
  confirmed directly with a hand-crafted malformed zip reproducing the
  exact exception, not just by reading the code. Neither the
  function's own except clause nor the call site (which only catches
  `ValueError`) covered that, so the exception propagated fully
  unhandled, crashing that Streamlit run with a raw traceback. Widened
  the except clause to `Exception`, matching the same broad-except
  pattern the rest of `extract_text_from_upload` already uses for
  every other parsing failure. Verified standalone (loaded through
  evals' own `streamlit_shim`): the malformed-zip case now raises the
  friendly `ValueError`; a plain garbage-bytes upload and a valid
  archive are both unaffected.
- One new open item raised above (`.txt` uploads silently accepting
  binary content via the cp1252 fallback) — real gap, same class
  already fixed for Source URLs and zip-backed uploads, but the
  obvious fix (a NUL-byte check) has a genuine edge-case tradeoff
  against non-BOM UTF-16 text files, so left for a decision rather
  than guessed at.
- Checked the Nightly Evals GitHub Action run history directly (not
  `evals/latest_report.md`, still dated 2026-08-18, or
  `evals/LEARNED.md`, still no entries): last night's scheduled run
  (#36, on `e017bbe`) also failed, identical shape to every run since
  2026-08-19 (`Run eval harness` step fails, `Commit results` step
  skipped). No new information — status on the standing Open items
  entry is unchanged.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read beyond confirming their locations/import lines, per
  standing instructions.

## 2026-09-06

**Committed**

- `928931d` Warn instead of silently calling the AI when the story
  table is empty for test-case generation

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end
  (explicitly excluding every item already sitting in Open items above
  and everything already fixed in prior dated entries) and
  `requirements.txt` against actual imports — no drift (also verified
  directly: every top-level import in `synergyai_app.py`, plus the
  import block at the top of `auth.py` — nothing else in that file —
  maps to one of the 11 pinned packages, and every pinned package is
  used). Every installed package version in a fresh venv matched the
  file's pins exactly (`pip list` cross-checked against
  `requirements.txt`).
- **Fixed — "Generate Test Cases" called the AI with an empty prompt
  when the story table was emptied.** The story `data_editor`
  (~line 2352) has `num_rows="dynamic"`, so a user can delete every row
  in one action. `edited_df.to_dict("records")` was then passed
  straight to `generate_test_cases()` (~line 2371) with no check,
  unlike every sibling "Generate ..." button in the file (User
  Stories, Prioritization, Change Impact, Glossary), which all warn and
  skip the AI call when their input is empty. Verified the gap
  directly by reading the call site and confirming `stories` (the
  value checked at ~line 2349, before the expander renders) and
  `edited_df`/`story_records` (the value actually sent, after any
  in-table edits) are different values — so a non-empty initial
  generation does not protect against an empty edited table at click
  time. Fixed by checking `story_records` for emptiness immediately
  before the AI call and showing "Add at least one user story first."
  (same short, direct wording style as every other in-file warning of
  this kind) instead of calling the AI. No change to the empty-result
  UX-feedback question already sitting in Open items above — this is a
  different gap (empty *input*, not an empty *AI response*).
- Two new open items raised above (dashboard counter semantics, silent
  2,000-char truncation in two tabs) — both are real, narrowly-scoped
  UX questions surfaced by tonight's review, but each needs a wording/
  design decision rather than being a mechanical fix, so neither was
  acted on.
- Checked the Nightly Evals GitHub Action run history directly (not
  `evals/latest_report.md`, still dated 2026-08-18, or
  `evals/LEARNED.md`, still no entries): last night's scheduled run
  (#35, on `a0005d8`) also failed, identical shape to every run since
  2026-08-19 (`Run eval harness` step fails, `Commit results` step
  skipped). No new information — status on the standing Open items
  entry is unchanged.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read beyond confirming their locations/import lines, per
  standing instructions.

## 2026-09-05

**Committed**

- `8325cf1` Preserve hyperlinked text in .docx extraction; reject binary
  content when fetching Source URLs

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end
  (explicitly excluding every item already sitting in Open items above
  and everything already fixed in prior dated entries) and
  `requirements.txt` against actual imports — no drift. One high-
  confidence finding and three borderline observations came back; the
  high-confidence one plus a second candidate surfaced while verifying it
  were independently re-verified against the pinned dependency versions
  (`python-docx==1.2.0`) and standalone constructed test files before
  being fixed.
- **Fixed — `fetch_url_text` decoded binary responses as garbled "text"
  with no Content-Type check.** The function downloaded and decoded the
  entire response body before ever looking at `Content-Type`, then fed
  anything that wasn't `text/plain` straight into
  `BeautifulSoup(body, "html.parser")`, which never raises on garbage
  input. Pasting a link to a PDF, image, or other binary file (plausible
  in this workflow — a BA linking to a spec sheet or exported diagram
  instead of a webpage) silently added decoded-binary noise to the
  project's document repository and downstream AI prompts, with no error
  shown. Fixed by checking `Content-Type` immediately after the response
  headers arrive (before downloading or decoding the body) and rejecting
  known-binary types (`image/*`, `video/*`, `audio/*`, `font/*`, PDF,
  zip, octet-stream, legacy Office formats) with a clear
  `st.error`-surfaced message, via the same `ValueError` path
  `_assert_public_url`'s SSRF check already uses. Verified standalone:
  PDF and image content types are rejected before any body bytes are
  read; HTML, `text/plain`, and pages with a missing/empty Content-Type
  header are unaffected; a JSON content-type is deliberately not
  rejected (falls through to the existing HTML-parser path unchanged —
  not the failure mode this fix targets).
- **Fixed — `.docx` hyperlinked text silently dropped when mixed with
  plain text in the same paragraph.** `extract_docx_with_formatting`
  (~line 810) iterated `para.runs` to rebuild each paragraph's text with
  markdown-style bold/italic/strikethrough markers. python-docx does not
  include a paragraph's hyperlinks in `.runs` — a hyperlink's runs live
  under a separate `Hyperlink` object — so a paragraph like "See
  attached: `<link>policy document</link>` for details." kept the plain
  text but dropped "policy document" entirely, with no warning. The
  existing `if not para.runs: ... para.text` fallback only covered a
  paragraph that was *entirely* a hyperlink (a real case, already
  working); a mixed paragraph has non-empty `para.runs` from its plain
  text, so it never hit that fallback. Verified directly against the
  pinned `python-docx==1.2.0`: `Paragraph.text` does include hyperlink
  text (confirmed from its docstring and by inspection), which is why
  the hyperlink-only case worked and masked this gap. Fixed by iterating
  `para.iter_inner_content()` instead and pulling a `Hyperlink`'s own
  `.runs` in place, preserving both document order and per-run
  bold/italic/strike formatting. Verified standalone with constructed
  `.docx` files covering mixed plain+hyperlink+plain, hyperlink-only,
  plain-only, bold-plain, and bold-hyperlink paragraphs — only the mixed
  case changed output (hyperlink text now included), all others
  byte-for-byte unaffected.
- Two borderline observations came up but weren't logged as open items
  since neither needs a decision on its own: (1) the Glossary and RTM
  `st.data_editor` tables have the same never-written-back-to-project-
  state gap as the already-open Story/Test Case editor item above — just
  widening that item's known scope, not a separate issue; (2) one more
  `generate_*` function (`generate_document`, the Documentation
  Generator's markdown path) may share the already-open "no UI feedback
  on a valid empty AI result" pattern — plausible but very rare in
  practice for a free-text generation call, not independently verified,
  and covered by the same open decision as the six already listed.
- Checked the Nightly Evals GitHub Action run history directly (not
  `evals/latest_report.md`, still dated 2026-08-18, or `evals/LEARNED.md`,
  still no entries): last night's scheduled run (#34, on `a050c98`) also
  failed, same shape and same `[st.error] AI request failed: Connection
  error.` symptom on every fixture as every run since 2026-08-19. No new
  information — status on the standing Open items entry is unchanged.
- `evals/LEARNED.md` has no entries (open or closed) — nothing to act on
  or close there tonight.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read beyond confirming their locations, per standing
  instructions.

## 2026-09-04

**Committed**

- `3423252` Fix header-only CSV/XLSX uploads being treated as empty
- `6f5bdf5` Move PDF "no extractable text" warning to after annotations/images
  are appended

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end (explicitly
  excluding every item already sitting in Open items above and everything
  already fixed in prior dated entries) and `requirements.txt` against actual
  imports — no drift. Two candidate findings came back; both were
  independently re-verified against the actual file and standalone test
  scripts before being fixed. One initial candidate (stale `st.multiselect`
  selections after a document is removed) was checked against the pinned
  `streamlit==1.62.0` source and ruled out — the widget already filters stale
  values out of session state rather than raising, so it was never a bug.
- **Fixed — header-only CSV/XLSX uploads discarded their column names.**
  `extract_text_from_upload` (line ~1072/1078) used `df.empty` to decide
  whether a CSV/XLSX upload had extractable text, but `df.empty` is `True`
  whenever a DataFrame has zero *rows*, even if it has real column headers.
  Verified directly against the pinned `pandas==3.0.5`: a CSV with a header
  row and no data rows (e.g. `Name,Email,Phone\n`, the shape of a Data
  Dictionary starter template a BA would plausibly upload) round-trips to
  `df.empty == True`, so the header text was silently discarded and the
  file reported as empty via a misleading "it may be empty" warning. Same
  root cause for an XLSX sheet with only a header row. Fixed by checking
  `len(df.columns) > 0` instead, at both call sites. Verified standalone
  (loading the app through evals' own `streamlit_shim`) that: a header-only
  CSV now keeps its column names in the extracted text; a genuinely empty
  sheet (no header, no data — `len(df.columns) == 0`) still produces empty
  text and still triggers the warning, so that path wasn't weakened; and a
  normal data CSV/XLSX is byte-for-byte unaffected.
- **Fixed — PDF "may be scanned/image-only" warning fired before
  annotations/images were appended to the extracted text.**
  `extract_pdf_with_annotations` (line ~884) checked `text.strip()` against
  the raw page-text layer only, before reviewer-comment annotations (~897)
  and vision-described images (~916) were appended to that same `text`
  variable and returned. A scanned PDF with no text layer but with sticky-
  note comments or embedded screenshots showed the "it may be a
  scanned/image-only document" warning even though the function went on to
  populate `text` with real, usable content from those sources — misleading
  for exactly the kind of document (a scanned/annotated PDF) this pipeline
  exists to handle. Moved the check to the end of the function, after every
  source (page text, annotations, vision descriptions) has had a chance to
  contribute. Verified standalone with a real pypdf-built PDF: a text-less
  page carrying only a sticky-note annotation no longer triggers the
  warning (the annotation content is genuinely present in the returned
  text), while a truly empty page (no text, no annotations, no images)
  still triggers it exactly as before.
- Checked the Nightly Evals GitHub Action run history directly (not
  `evals/latest_report.md`, still dated 2026-08-18, or `evals/LEARNED.md`,
  still no entries): last night's scheduled run (#33, on `399e786`) also
  failed, same shape as every run since 2026-08-19 (`Run eval harness` step
  fails, `Commit results` step skipped). No new information — status on the
  standing Open items entry is unchanged.
- `evals/LEARNED.md` has no entries (open or closed) — nothing to act on or
  close there tonight.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not touched
  or read beyond confirming their locations, per standing instructions.

## 2026-09-03

**Committed**

- `f45beb0` Cap per-image byte size before vision decode; fix alpha
  flattening and image ordering

**Worth knowing**

- A background review agent read `synergyai_app.py` end to end (all 2572
  lines, explicitly excluding every item already sitting in Open items
  above and everything already fixed in prior dated entries). Four
  candidate findings came back; three were verified and fixed, one was
  judged too trivial to act on or log.
- **Fixed — missing per-image size cap.** `MAX_UNCOMPRESSED_BYTES` (200MB)
  only bounds the *whole* zip-backed archive's declared uncompressed size
  (`_assert_safe_archive`); it does nothing to stop one single embedded
  image from being close to that entire budget. `_prepare_image_for_vision`
  (line ~698) had no independent check before handing bytes to
  `Image.open()`. Added a 15MB `MAX_IMAGE_BYTES` check at the top of that
  function, using the same silent-skip-to-`None` path already used for an
  unreadable image — no new failure mode, no downstream change. Note for
  context: PIL's own default `Image.MAX_IMAGE_PIXELS` guard already catches
  true pixel-count decompression bombs (raises `DecompressionBombError`,
  caught by the function's existing broad `except Exception`), so this
  fix closes the *byte-size* gap specifically — a large-but-legal image
  well under PIL's pixel-count ceiling could still be tens or hundreds of
  MB and force an expensive decode with nothing stopping it before now.
- **Fixed — alpha channel silently dropped, not flattened.**
  `img.convert("RGB")` on an RGBA/transparent source (same function)
  discards alpha directly rather than compositing onto a background first,
  so a transparent PNG screenshot/diagram embedded in a doc could reach
  Claude vision with black or undefined-color regions where it should read
  as blank — degrading description quality on exactly the kind of content
  (UI screenshots, diagrams) this pipeline exists to read accurately. Now
  composites onto a white background before converting, only when the
  source actually has an alpha channel (RGBA/LA/P-with-transparency);
  plain RGB sources are untouched. Verified standalone: a fully-transparent
  RGBA test image now round-trips to a white pixel instead of black.
- **Fixed — image descriptions matched to images by position, not the
  model's own `image_number`.** `IMAGE_ANALYSIS_SCHEMA` requires the model
  to return a 1-based `image_number` per entry specifically so answers can
  be matched back to the image sent, but `describe_images_with_vision`
  (line ~756) never read that field — it just iterated the returned array
  in order and re-numbered by position. If the model's array order ever
  diverged from input order for even one image, the description attributed
  to "image 3" would silently be describing a different image, with
  nothing to catch it. Now sorts by `image_number` when it's a clean
  1..n permutation of the batch; falls back to original order otherwise
  (a missing/duplicate number is more likely a minor model slip than a
  sign the whole batch is untrustworthy). Verified standalone with an
  out-of-order two-item list.
- **Not acted on, not logged as an open item** — too trivial to need a
  decision, just noting it: `extract_text_from_upload` (line ~1019) derives
  the extension as `name.split(".")[-1]`, so a file with no extension at
  all (some OS file pickers allow bypassing the uploader's `type=[...]`
  filter via "All files") produces a confusing error like
  `Unsupported file type: .myfile` — a stray dot prepended to the whole
  filename rather than a real extension. Narrow, rare, cosmetic-only.
- All three fixes verified with a standalone script loading
  `synergyai_app.py` through evals' own `streamlit_shim` (oversized bytes
  rejected, a normal RGB image still round-trips, a transparent RGBA image
  composites to white) before committing, in addition to
  `python3 -m py_compile` and `evals/run_evals.py --dry-run`.
- Checked the Nightly Evals GitHub Action run history directly (not
  `evals/latest_report.md`, still dated 2026-08-18, or `evals/LEARNED.md`,
  still no entries): last night's scheduled run (#32, on `30ed1fb`) also
  failed — same shape as every run since 2026-08-19 (`Run eval harness`
  step fails, `Commit results` step skipped). No new information — status
  on the standing Open items entry is unchanged.
- `evals/LEARNED.md` has no entries (open or closed) — nothing to act on
  or close there tonight.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read, per standing instructions.

## 2026-09-02

**Committed**

- `29afaac` Add UTF-8 BOM to CSV downloads so Excel renders non-ASCII
  content correctly

**Worth knowing**

- All four `st.download_button(..., <df>.to_csv(index=False), ...,
  mime="text/csv")` call sites (Meeting Action Items line 1955,
  Prioritization line 2126, Backlog Stories line 2318, Test Cases line
  2352) passed a plain `str` payload. Verified directly against the
  pinned `streamlit==1.62.0` source
  (`runtime/download_data_util.py::convert_data_to_bytes_and_infer_mime`):
  a `str` payload is encoded via bare `.encode()` (UTF-8, no BOM); the
  app's own `mime="text/csv"` argument is used as-is regardless of the
  function's inferred mimetype, so switching to a `bytes` payload has no
  other effect. Windows Excel opened by double-click decodes a BOM-less
  CSV using the system codepage, not UTF-8, so any accented name, em
  dash, or curly quote coming out of the AI (common in generated content)
  would render as mojibake. Fixed by encoding with `utf-8-sig` instead of
  plain `str`, at all four sites — the same encoding the app already
  treats as correct on the upload side (2026-08-31 fix). Verified
  standalone with non-ASCII sample data: the BOM is present and
  `.decode("utf-8-sig")` round-trips to the original CSV text exactly.
- Full pass tonight: a background review agent read `synergyai_app.py`
  end to end (explicitly excluding every item already sitting in Open
  items above and everything already fixed in prior dated entries) and
  `requirements.txt` against actual imports — no drift found. The CSV/BOM
  finding above was independently re-verified (exact line numbers,
  streamlit source, and a standalone encode/decode check) before being
  fixed. Two borderline items came up that weren't logged as new open
  items since neither needs a decision, just noting them: (1)
  `build_docx_from_markdown` strips `**`/`*`/`~~` markers via plain
  string replacement rather than applying real bold/italic/strikethrough
  Word runs, so emphasis and struck-through content are visually
  indistinguishable in the exported .docx — real fidelity gap, but fixing
  it means run-level formatting logic, not a one-line change; (2) several
  more `generate_*` functions' free-typed suggestion/focus fields
  (`generate_document`, `generate_data_dictionary`, `generate_asis_tobe`,
  `generate_glossary`, `generate_prioritization`, `generate_workshop_prep`)
  aren't routed through `truncate()`/`MAX_CHARS`, same class of thing
  already discussed and left alone for `analyze_gaps`'s "Additional
  Notes" field on 2026-08-30 (operator-typed, realistically short) — just
  noting it's not only that one call site.
- Checked the Nightly Evals GitHub Action run history directly (not
  `evals/latest_report.md`, still dated 2026-08-18, or `evals/LEARNED.md`,
  still no entries): last night's scheduled run (#31, on `4a05258`) also
  failed, same `[st.error] AI request failed: Connection error.` symptom
  on every fixture as every run since 2026-08-19. No new information —
  status on the standing Open items entry is unchanged.
- `auth.py`, `db.py`, `AUTH_ENABLED`, and `check_access()` were not
  touched or read beyond confirming their locations, per standing
  instructions.

## 2026-09-01

**Committed**

- `a93099f` Guard generate_test_cases against NaN/None leaking into the AI
  prompt as "nan"

**Worth knowing**

- Resolved the previously-unconfirmed "nan" open item (raised 2026-08-30)
  rather than leaving it open again. The live Streamlit widget isn't
  reachable from this container, so instead of guessing, verified the
  underlying pandas mechanics directly: a DataFrame column with a blank
  cell round-trips through `.to_dict("records")` as a real float `NaN` (or
  `None`), and `s.get(k) or ''` doesn't catch that because `NaN` is truthy
  in Python — `str(nan)` ("nan") would flow straight into the AI prompt.
  Fixed `generate_test_cases()` by routing the three story fields through
  `_blank_or_value()`, the same helper already used elsewhere in the file
  for exactly this NaN-vs-real-value distinction (originally added for
  Excel/Word cell values) — no new logic. Verified with a standalone
  script, loading `synergyai_app.py` through evals' own `streamlit_shim`,
  that a NaN/None story field now renders as an empty string in the built
  prompt text instead of "nan". This closes the item without needing to
  drive the actual `st.data_editor` widget in a browser: the fix is
  correct regardless of whether Streamlit fills a blank cell with `NaN` or
  `None`, since `_blank_or_value()` (via `pd.isna()`) treats both the same.
- Checked the Nightly Evals GitHub Action run history directly (not
  `evals/latest_report.md`, still dated 2026-08-18, or `evals/LEARNED.md`,
  still no entries): last night's scheduled run (#30, on `2dde763`) also
  failed, same symptom as every run since 2026-08-19. No new information —
  status on the standing Open items entry is unchanged.
- Full pass tonight read `synergyai_app.py` end to end directly (all
  ~2570 lines) and checked `requirements.txt` against actual imports in
  both `synergyai_app.py` and `auth.py` (imports only, not the rest of
  `auth.py`) — no drift. Re-checked every `unsafe_allow_html=True` call
  site for the 2026-08-29 XSS pattern (user-controlled text interpolated
  into raw HTML) — the two fixed then are still the only two; every other
  site passes only static strings. `auth.py`, `db.py`, `AUTH_ENABLED`, and
  `check_access()` were not touched or read beyond confirming their
  imports/locations. No other item looked both safe and self-contained
  enough to act on tonight — everything else that came up either matched
  an item already sitting in Open items above or wasn't confidently minor.

## 2026-08-31

**Committed**

- `dbc875d` Add missing FORMATTING_GUIDANCE to two AI calls; fix stale
  workshop-prep title; add CSV encoding fallback

**Worth knowing**

- `FORMATTING_GUIDANCE` (the constant that tells the model `**bold**` =
  critical/non-negotiable, `~~strikethrough~~` = removed/historical, and a
  "Reviewer Comments" section = stakeholder feedback) is appended to eight
  of the ten functions that consume raw extracted document text; two —
  `generate_workshop_prep` and `generate_change_impact` — were missing it,
  even though both are fed `proj["extracted_text"]` verbatim (workshop
  prep at line ~1969, change impact at line ~2413). A document with
  struck-through legacy content could have had workshop questions or a
  change-impact assessment built as if that removed content were still
  live requirements. Fixed by appending the same constant, no new logic.
- The Workshop Prep download's `.md` title read the live `focus_area`
  text_input widget value, not the value actually used to generate the
  content (`proj["workshop_prep"]` stores the result but never the focus
  text it was generated from). Editing the focus box after generating,
  then downloading without regenerating, produced a downloaded document
  whose title didn't match its body. Fixed the same way the file already
  handles this for the Documentation Generator (`proj["last_doc_type"]`
  stored alongside `proj["last_doc_draft"]` specifically so the displayed
  label can't drift from the live widget) — added `proj["workshop_prep_focus"]`
  and read it back instead of the live widget.
- CSV upload (`extract_text_from_upload`) had no encoding fallback,
  unlike the `.txt` branch in the same function, which already handles
  UTF-16 BOM, `utf-8-sig`, and a `cp1252` fallback. A CSV exported from
  Excel with curly quotes, accented names, or currency symbols is
  commonly `cp1252`/`latin-1`, and previously failed with a raw decode
  error surfaced via the generic exception handler instead of just being
  read. Added the same `try/except UnicodeDecodeError` → retry with
  `cp1252` pattern the `.txt` branch already uses.
- Full pass tonight: a background review agent read `synergyai_app.py`
  end to end (explicitly excluding every item already sitting in Open
  items above) and `requirements.txt` against actual imports — no drift
  found there, and `streamlit-authenticator` being present but unimported
  at module level is correct (it's used inside `auth.py`, which was not
  read beyond confirming that). Every candidate finding was independently
  re-verified against the actual file (line numbers, call sites, and the
  existing `last_doc_type` precedent) before being fixed. `auth.py`,
  `db.py`, `AUTH_ENABLED`, and `check_access()` were not touched or read.
- One borderline item came up that wasn't logged as an open item since it
  doesn't need a decision, just noting it: `extract_docx_with_formatting`
  and `extract_pptx_with_formatting` both silently drop "Reviewer
  Comments" extraction on any exception (~line 810-813) with no
  user-facing warning. This mirrors the app's established "bonus signal,
  degrade silently" design already used explicitly for image description
  (documented in `describe_images_with_vision`'s docstring) — plausibly
  intentional consistency rather than an oversight, just without an
  explicit comment saying so at that specific spot. Not confident enough
  either way to change it.
- Checked the Nightly Evals GitHub Action run history directly (not
  `evals/latest_report.md`, still dated 2026-08-18, or `evals/LEARNED.md`,
  still no entries): last night's scheduled run (#29, on `85d37ab`) also
  failed, same symptom as every run since 2026-08-19. No new information
  — status on the standing Open items entry is unchanged.
- `evals/run_evals.py --dry-run` and `python3 -m py_compile
  synergyai_app.py` both required a working `requests`/`bs4`/`pandas`/etc.
  install to run at all; this container had no packages installed, so
  they were run inside an isolated venv (`pip install -r
  requirements.txt`) built fresh for tonight's checks rather than into
  system Python. Both passed cleanly before and after tonight's edit.

## 2026-08-30

**Committed**

- `2521c72` Trim project name before dedup/storage; cap image extraction at
  MAX_IMAGES_PER_DOC

**Worth knowing**

- The project-name fix closes a real (if minor) bug: the New Project form
  stripped the name only for the "is it empty" check, so a name with
  incidental leading/trailing whitespace (e.g. pasted from another
  document) bypassed the duplicate-name check and created a second,
  visually-identical project that would never collide with future
  dup-checks either, since the raw value was also what got stored as the
  dict key.
- The image-extraction fix is a memory/latency cleanup, not a behavior
  change: `describe_images_with_vision()` already slices to the first
  `MAX_IMAGES_PER_DOC` (8) images before sending anything to Claude, but
  all three extractors (docx, PDF, pptx) were collecting *every* embedded
  image into memory first regardless of that cap. A document within the
  existing upload-size limits (20MB / 200MB decompressed) can legitimately
  contain far more than 8 images — a scanned packet, an image-heavy slide
  deck — so this was doing real, unbounded-ish work for output that was
  always going to be discarded. Output is unchanged: still the first 8
  images found, in the same order.
- Full pass tonight covered `synergyai_app.py` end to end (background
  review pass, then independently verified each finding — including exact
  line numbers and surrounding logic — before deciding what was safe) and
  `requirements.txt` against actual imports: no drift. `auth.py`, `db.py`,
  `AUTH_ENABLED`, and `check_access()` were not touched or read beyond
  confirming their locations, per standing instructions.
- Checked the actual GitHub Actions run history for the Nightly Evals
  workflow directly rather than trusting `evals/latest_report.md` (still
  dated 2026-08-18) or `evals/LEARNED.md` (still no entries): last night's
  scheduled run (#28, on `6722ed3`) also failed, same as every run since
  2026-08-19. No new information beyond what's already in the standing
  Open Items entry — status is unchanged, still needs Devarsh to check the
  secret/connectivity directly.
- Two smaller observations came up in review but weren't logged as open
  items — deliberately, since neither needs a decision, just noting them:
  `analyze_gaps()`'s free-typed "Additional Notes" field is appended to
  the AI prompt after `truncate(text)` is applied to the document text, so
  `MAX_CHARS` isn't a hard ceiling on that call's total prompt size
  (low-risk since notes are operator-typed, not adversarial, and
  realistically short); and large CSV/XLSX uploads are serialized to
  AI-facing text via `pandas.DataFrame.to_string()`, which re-renders with
  column alignment and can be noticeably larger/slower than the source
  file for a wide or many-row sheet within the current 20MB cap — a
  content-shaping decision, not something to change unilaterally.

## 2026-08-29

**Committed**

- `437f771` Escape project name before rendering as HTML in section headers
- `eb53396` Fix example text being sent to AI as a real instruction
- `6b80036` Guard against malformed AI fields and unreadable archives crashing the app

**Worth knowing**

- `437f771` is a real (if low-severity) XSS fix: `section_header()` renders
  its `title`/`subtitle` arguments straight into `st.markdown(...,
  unsafe_allow_html=True)`, and two call sites interpolated the current
  project name — free text from an unvalidated "New Project Name" field —
  into that HTML. A project named e.g. `<img src=x onerror=...>` would
  execute as HTML wherever that project's name is shown again. Checked all
  6 `unsafe_allow_html=True` sites in the file; these were the only two
  that interpolate user-controlled data, so the fix is `html.escape()` at
  just those two spots rather than a change to `section_header()` itself.
  Session data only (no shared/multi-user state), so impact is scoped to
  self-XSS in the acting user's own session — still worth closing given
  the app's SOC2-relevant direction.
- `eb53396` was a genuine, silent bug: `st.text_area()`'s second positional
  argument is `value` (a real default), not placeholder text. The
  Documentation Generator's "special instructions" box passed its example
  text positionally, so every draft generated without the user manually
  clearing the box first sent "e.g., Ensure the regulatory compliance
  section is highly detailed." to the AI as an actual instruction — every
  sibling instructions box elsewhere in the file correctly uses
  `placeholder=`, which is how this stood out.
- `6b80036` bundles three unrelated small crash-guards found in the same
  pass, all the same failure class as recent nights: code trusting
  AI-returned JSON shape or upload bytes more strictly than the schema
  actually guarantees. None of these were reachable via the eval fixtures
  (which is why the eval loop hasn't caught them) — they need a null
  field, a missing field, or a malformed archive to trigger.
- Did NOT act on a fourth candidate from tonight's review:
  `call_structured_multimodal` not discarding a max-tokens-truncated
  result. This is the same issue already sitting in Open items (raised
  2026-08-28) — re-reading it tonight didn't change the open question
  (whether a truncation check fits the function's intentional
  silent-degrade design), so it's left as-is rather than re-raised or
  acted on unilaterally.
- Full pass tonight covered synergyai_app.py end to end (read via a
  background review pass, then independently verified line-by-line before
  any fix) and requirements.txt against actual imports (no drift). Three
  more things came up that looked plausible but weren't safe to act on
  unilaterally — see the new entries above in Open items.
- evals/latest_report.md (dated 2026-08-18) and evals/LEARNED.md (no open
  entries) turned out to be stale and unreliable, not just quiet: checked
  the actual GitHub Actions run history for `Nightly Evals` rather than
  taking the files at face value, and found every scheduled run since
  2026-08-19 has failed with the AI calls themselves erroring
  (`Connection error`) — see the new Open items entry above for the full
  timeline. So step 3 of tonight's process (checking LEARNED.md for
  confirmed regressions) had nothing real to check against; that's a gap
  worth Devarsh knowing about even though tonight's code fixes came from
  direct code review, not the eval signal.

## 2026-08-28

**Committed**

- `d0e8ecc` Remove stale README reference to deleted email-verification setup
- `ff5ca84` Warn on truncated AI text output; fix stale copy

**Worth knowing**

- `ff5ca84` extends last night's truncation fix (`c2aaa1b`, which covered
  `call_structured`) to the two remaining plain-text call sites, `call_text`
  and `call_chat`. `call_text` backs the Documentation Generator, so a draft
  cut off at the token ceiling was previously rendered and offered for
  download with no indication it was incomplete — same bug class as last
  night, different call site. Unlike `call_structured`, which discards a
  truncated result outright (a partial JSON object misrepresents
  completeness), these two now warn but still return the partial text, since
  discarding a cut-off draft or chat reply would throw away something the
  user can still read and salvage.
- The same commit also removed a dangling "risk score" mention in
  `analyze_gaps`'s system prompt (schema no longer has that field, per
  2026-08-27), added the missing "Traceability & Change Impact" module to
  ScopeBot's system prompt (it only named 4 of the app's 5 tabs), and gave
  the Meeting Action Items table the same column-rename treatment every
  other generated table already gets.
- Full review this pass covered synergyai_app.py end to end and
  requirements.txt against actual imports; no drift found there. Three
  things came up that looked at first like tonight's fixes but weren't safe
  to act on unilaterally — see the new entries above in Open items.

## 2026-08-27

**Committed**

- `c2aaa1b` Stop silently rendering truncated AI results; replace risk score with gap count
- `83e1545` Add Harborview scenario fixtures and eval coverage for change impact
- `35259d1` Read table content in uploaded Word and PowerPoint files
- `6831e95` Fix empty-file text leak, None leak, and error copy in upload handling

**Worth knowing**

- The truncation bug was the significant one. `call_structured` returned the
  model's tool output without checking `stop_reason`, so a response cut off at
  the token ceiling rendered as a finished analysis — producing "0 open items"
  beside a summary describing four specific gaps. A document with real problems
  read as clean. Shared `max_tokens` raised 2000 → 8000.
- The risk score was removed from the schema entirely, not just hidden: nothing
  defined the 0–100 scale, so the model invented it fresh each run and the same
  document could score differently while looking authoritative.

## 2026-08-26

**Committed**

- `13013cf` Pin direct dependencies to verified versions
- `d629ce8` Show readable names in the AI Model picker instead of raw API IDs
- `8e1ff08` Read PDFs that are encrypted with an empty user password
- `297bd7c` Bound the chat context sent to the API on long ScopeBot sessions
- `b075845` Read pictures and text inside grouped PowerPoint shapes
- `9f72fec` Cap the decompressed size of .docx/.pptx/.xlsx uploads
- `28952bf` Block SSRF via Source URLs: reject non-public addresses, validate every redirect hop
- `e1f2cab` Fix misleading repo-upload success message; drop dead pptx.util.Emu import

**Worth knowing**

- `28952bf` and `9f72fec` close two of the intake-hardening gaps identified in
  the earlier compliance review (SSRF via the Source URLs feature; zip-bomb
  expansion in Office uploads).
- `13013cf` pins direct dependencies only, not transitive ones — deliberately
  not a lockfile. Stricter reproducibility for audit purposes is still open.

## 2026-08-25

**Committed**

- `7cdb15a` Fix table-export crash on non-string AI fields; safer .txt decoding and empty-doc warning

---

## Before 2026-08-25

Not recorded here. The routine could not push to GitHub until 2026-08-26 (the
Claude GitHub App lacked write access), so several nights of verified fixes were
committed inside ephemeral containers and lost when those were reclaimed. Some
were later reapplied by hand; the rest exist only in the session transcripts
linked from the routine's page. This file starts from the point the record
became reliable.
