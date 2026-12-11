# Renderers — the only way this skill produces files

The skill creates **files only** (no Google Docs/Sheets). Never write rendering code during a run: fill the inputs and run these scripts unchanged inside `run_code` (load the `code_execution` skill first). Write outputs to the chat outputs folder.

| Script | Input → Output | Used in |
|---|---|---|
| `build_scoping_docx.py` | scoping Markdown (per `templates/scoping-doc-template.md`) → `<Customer>_<Use_case>_FDE_Scoping_v<N>.docx` | Modes A, D, E |
| `build_estimates_xlsx.py` | `estimate.json` (`estimate.schema.json`) → `<Customer>_<Use_case>_FDE_Estimates_v<N>.xlsx` (5 tabs + hidden `_meta`) | Modes A, D, E |
| `read_estimates_xlsx.py` | latest (possibly user-edited) `.xlsx` → fresh `estimate.json` | Mode F |
| `build_sow_docx.py` | `estimate.json` → `<Customer>_<Use_case>_Statement_of_Work_v<N>.docx` | Mode F |

## Validator (`validate_estimate.py`) — run before every render
`python render/validate_estimate.py estimate.json [--scoping-md scoping.md] [--sow-md sow.md] [--mode A|D|E|F|T] [--strict]`
- Prints a summary plus JSON findings (`severity` ERROR / WARNING / INFO, `rule_id`, `location`, `message`, `fix_hint`); exit 0 = no ERROR.
- Rules: `GUARD-TERM`, `GUARD-LEAK`, `GUARD-MIG`, `STRUCT-TRACE`, `STRUCT-AI`, `STRUCT-DELIV`, `STRUCT-FOUND` (workspace/UC readiness → FOUND rows), `MATH-SUM`, `MATH-CAP`, `MATH-BUF`, `MATH-WEEKS`, `CLAUSE-ASM`, `CLAUSE-OOS`, `CAL-BENCH`, `SCEN-SUM`, `VOL-CONFIRM`, `SETUP`.
- Genie Migrate support is read from `migration/reference/coverage.yaml` (falls back to parsing `coverage.md`); copy it too.
- Mode F downgrades sizing rules to WARNING (the edited workbook is the system of record); guardrails stay ERROR.
- `build_estimates_xlsx.py` (Mode A) and `build_sow_docx.py` (Mode F) call it automatically and stop on ERROR; `--skip-validate` is for debugging only and must be reported.
- **Data files it reads** — write them verbatim next to `render/` with the same layout, or the related checks are skipped with a `SETUP` warning: `benchmarks/*.yaml`, `benchmarks/mapping-internal.md`, `clauses/assumptions.md`, `migration/reference/coverage.md`.
- Tests: `python -m unittest tests.test_validate_estimate -v` (20 tests: one passing example, one failing case per rule, xlsx round trip with and without scenarios).

## Steps
1. Read each script with `load_skills(skill_name="fde-sow-estimation", file_path="render/<script>")` and write it **verbatim** to `<work>/render/` (the outputs folder is fine), plus the validator data files above.
2. Modes A/D/E: write `estimate.json` from the SQL-computed rows (`example-estimate.json` is a full example; set `meta.doc_file` to the scoping file name) and the scoping Markdown; run
   `python build_estimates_xlsx.py estimate.json <xlsx>` and `python build_scoping_docx.py scoping.md <docx>`.
3. Mode F: `python read_estimates_xlsx.py <latest xlsx> estimate.json` → check its totals against SQL → `python build_sow_docx.py estimate.json <sow docx>`.
   - **Drive link instead of a file:** read the tabs `Estimation`, `Assumptions & OOS`, `Volumetric`, `Pricing`, `_meta` with `google_file_read(..., file_type='spreadsheet', spreadsheet_range=<tab>)`, save `{tab: values}` as `tabs.json`, then `python read_estimates_xlsx.py --values tabs.json estimate.json`. Works for an uploaded `.xlsx` and for a converted Google Sheet, as long as tab names and column headers (`Sno`, `Activities/tasks`, `Week N`, …) are unchanged. Rows may be added above `Totals`.
   - A scoping `.docx` shared as a Drive link can be read with `google_file_read(..., file_type='doc')` for Mode D/E revisions.
4. Read each printed JSON report:
   - `ok` → deliver; quote totals (must equal SQL), `logo` (image/text) and `visual` (SOW roadmap path or skipped).
   - `invalid` → fix the input (errors list), re-run. Typical: missing trace, two Buffer rows, a week above pace × FDEs, "RSA" in text.
   - `check_failed` → fix the listed problem, re-run.
   - `fallback_csv` / `fallback_markdown` → library unavailable; deliver the fallback and say so.
5. Never edit the scripts during a run; propose fixes to the owner (`CHANGELOG.md`).

## What the scripts guarantee
- Validation before writing (trace on every FDE row, one Buffer row, weekly capacity, banned terms, consistent week counts).
- Workbook: Section 18 layout, live formulas (row Hours, Cost, Totals, role summary, Pricing, Headroom), grey bold headers, borders, shaded Gantt; hidden `_meta` for round-trip edits.
- SOW: Databricks standard structure, **official Databricks logo** in every page header (downloaded once from Wikimedia Commons and cached as `databricks_logo.png`; text logo if offline), Gantt table grouped into 4-week blocks beyond 12 weeks, plus a consulting-style **roadmap figure** after the table (bars by effort type with hours, milestones, weekly-load strip with capacity line; every number from the JSON; `sow.gantt_visual: false` omits it), conditional rows table, non-India rates as `[regional rate card needed]`.
- Scoping doc: logo header, styled headings, tables, bullets from Markdown.
- Fallback chain and a self-check after writing.

Tested 10 Dec 2026: 6- and 16-week, India and non-India, invalid input rejected, xlsx edit → read-back → SOW round trip (edited hours reflected), logo download in a fresh directory.