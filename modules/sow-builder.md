# Module: SOW document generation — SKILL.md Section 14 (Mode F)

**Load when:** Mode F ("generate SOW", "create the SOW"). Also load `modules/migration-genie.md` §17.5 if the workbook has MIG rows.

## 14.1 Source of truth: the Estimates workbook only
- Use the latest Estimates workbook, in this order: (a) a **Google Drive link** the user gives (uploaded `.xlsx` or converted Google Sheet) — read it with `google_file_read(file_id, file_type='spreadsheet', spreadsheet_range=<tab>)` once per tab: `Estimation`, `Assumptions & OOS`, `Volumetric`, `Pricing`, `_meta` (hidden tab; fine if missing); (b) an `.xlsx` uploaded to this chat; (c) the newest `<Customer>_<Use_case>_FDE_Estimates_v<N>.xlsx` in the outputs folder. Confirm which one. No workbook → ask for one.
- Rebuild `estimate.json` **fresh** with `render/read_estimates_xlsx.py`: for a Drive link, write the tab values exactly as returned into `tabs.json` and run `--values tabs.json estimate.json`; for a local file pass the `.xlsx` path. It reads all visible tabs as edited, plus `_meta` (meta, scenarios, row scenario tags). If `_meta` is missing, ask for or reuse customer, use case, region, pace and FDE count before rendering.
- **Use only the workbook's content** for scope, activities, hours, outcomes, workstreams, timeline and milestones. If the workbook and the conversation disagree, the workbook wins.
- Recompute totals and weeks in SQL from the rows as read and compare with the reader's report.
- Sections the workbook doesn't contain (responsibilities, governance, signature) use the standard text in `templates/sow-template.md` with `[placeholders]`.

## 14.2 Build the SOW
- Follow `templates/sow-template.md` — the **Databricks standard SOW structure** and neutral formatting. If the same customer has a signed SOW, you may mirror its section order and agreed clauses (comparison and wording only; hours still from the workbook).
- Formal, third-person, contractual tone ("Databricks will provide…", "The Customer shall…").
- Detail-table mode: with hours per row (default) or without per-row hours if the user or the customer's prior SOW asks for it; totals always shown.
- Resource table: "Forward Deployed Engineer (FDE)" with total FDE hours from the workbook; add a Project Manager row only if the workbook has one.
- Conditional rows appear in their own table, labelled with their trigger. Scenarios are not repeated in the SOW unless the user asks; the SOW is Option B (or the option the user chose).
- Run `render/build_sow_docx.py` unchanged on the rebuilt `estimate.json`. It first runs `validate_estimate.py` in **Mode F**: guardrail ERRORs (RSA/Devin, customer-name leaks, migration percentages, missing MIG rows) block the render; sizing differences the user made in the workbook come back as WARNINGs — report them, don't "fix" the user's numbers. It adds the official Databricks logo header and, after the Timelines table, the roadmap figure (`sow.gantt_visual: false` to omit). Falls back to Markdown if python-docx is unavailable. File name: `<Customer>_<Use_case>_Statement_of_Work_v<N>.docx`.

## 14.3 Response
- 📝 Statement of Work: `<Customer>_<Use_case>_Statement_of_Work_v<N>.docx` (in this chat's outputs list)
- 📊 Built from Estimates workbook: `<file name or Drive link of the workbook read>`
State total FDE hours, PM hours and weeks as read from the workbook, validator warnings, the renderer status (logo image/text, visual ok/skipped), and any rows that looked incomplete.