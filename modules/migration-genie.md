# Module: Migration scope (Genie Migrate) — SKILL.md Sections 17 and 18.7

**Load when:** any legacy code, ETL, warehouse, scheduler or history migration is in scope (any archetype, incl. partner-led advisory). Section numbers are kept so `migration/` files that cite "Section 17.2" / "18.5" / "18.7" still resolve. The validator enforces MIG rows, Genie Migrate naming and the no-percentage rule (`render/validate_estimate.py`, rule `GUARD-MIG`); set `meta.migration_sources` and `meta.beta_contingency_hours`.

**Rules carried from SKILL.md §1:** 1.22 bundled method, no conversion percentages; 1.23 name Genie Migrate for every GA/Beta source; 1.24 migration is never one row (MIG-INV, MIG-GM, MIG-CODE, MIG-JOBS sized by count, MIG-VAL-HIST, MIG-VAL-INCR, MIG-CUTOVER as separate rows; same split for DE history backfills).

## 17. MIGRATION SCOPE (Genie Migrate)

### 17.1 When it applies
Any requirement to convert legacy warehouse SQL, stored procedures, ETL mappings or workflows, scripts or schedulers (SQL Server, Synapse, Teradata, Oracle, Snowflake, Redshift, BigQuery, Informatica PowerCenter, SSIS, Alteryx, DataStage, BTEQ, dbt, Airflow, Control-M, Autosys, etc.) to Databricks SQL, PySpark, Spark Declarative Pipelines, Lakeflow Designer or Lakeflow Jobs. This covers a pure migration and a migration that is only one part of a wider build. Archetype A4 (`profiles/archetypes.md`).

The migration method is bundled with this skill. It was copied as-is from the retired `genie-migrate-estimation` skill:
- `migration/genie-migrate-procedure.md`: the 10-step procedure (freshness, inputs, coverage, automation share, bucket formula, fixed lines, sanity check, owner split, output, pilot re-baseline) and Feedback.
- `migration/reference/coverage.md`: source × target × release stage.
- `migration/reference/conversion_factors.md`: benchmark → planning automation share (**INTERNAL ONLY**).
- `migration/reference/effort_model.md`: inputs, hours per object (R / C / U / V), formula, fixed and percentage lines, worked example.
- `migration/reference/guardrails.md`: what never to say or commit to, and customer-safe wording.

Read the procedure and all four reference files whenever migration is in scope. They are the **only** source for coverage and release stages, automation shares, per-object hours, fixed lines and guardrails. Never size migration objects from memory, and never use `references/hour-heuristics.md` for migrated objects. Don't load the retired `genie-migrate-estimation` skill.

**How to read the copied files inside this skill:**
- "this skill", "SKILL.md" or "step P" in the copied files = `migration/genie-migrate-procedure.md`.
- "the estimation skill / rate card" = this skill's Section 10 SQL and the Section 18.5 rate card (`modules/sheet-spec.md`).
- "the skill owner" = the migration owner listed in `CHANGELOG.md`.
- **Override:** where the copied files say to keep Beta contingency as its own visible line, this skill instead folds it into the **single Buffer row** in Estimation (Section 17.2). It stays visible as its own line only in the chat INTERNAL block.

### 17.1a Delivery model and dbt patterns (v3.8, mandatory)
- **Ask the delivery model before sizing any migration (SKILL.md rule 33).** Ask "Who converts the remaining code: the partner, the customer, Databricks, or a split by wave?" Also ask "Has any of it already been built, and by whom?" Ask these in every mode. In Mode T/Q, answer them from the evidence (see the takeover signals in SKILL.md rule 33) and record the answer as an assumption. Never default silently to "partner builds".
- **Takeover or rescue:** when the signals show a partner or customer build that is late or failing, size two variants: (a) advisory oversight and (b) Databricks takes over the remaining build. Use pattern D3 for any dbt work and count only the objects that are not yet signed off. Show both variants to the user, with the evidence for each.
- **dbt projects:** pick pattern D1 / D2 / D3 from `migration/reference/effort_model.md` §2b. One pattern per group of models. Say which pattern, and why, in the INTERNAL block. Orchestration (Airflow, other schedulers) is a separate MIG-JOBS row, and it is often out of scope in advisory SOWs. Confirm it, don't assume it.
- **Directed partner build (the usual "takeover"):** "Databricks takes over" usually means Databricks FDEs **direct** junior partner engineers who do the hands-on work. It rarely means Databricks staff build alone. The engineers' role name varies between SOWs ("Solution Engineer", "Engineer", "Consultant"), but they are partner resources doing the heavy lifting under FDE guidance (ENG-20: 260 FDE h directing 640 partner h).
  - **FDE rows:** direction, design and review of **every** object (not a sample). Use pattern D3-DIRECTED in `effort_model.md` §2b.
  - **Partner hands-on effort:** goes in Partner rows, or `meta.other_delivery_hours` until the renderers support Partner rows. Never put it in FDE rows.
  - **Who sells the partner hours:** ask whether Databricks sells them in its own SOW (as in ENG-20) or the partner contracts separately.

### 17.2 How it plugs into the flow
- **Ingestion, requirements:** number migration requirements like the others. Per source, capture: system and version, target, object inventory by type, complexity split, whether an Analyzer or Profiler report exists, scheduler, delivery model (FDE-led hands-on / partner-led / customer-led), pilot already done, data sign-off method, and whether cutover, parallel run or performance tuning are in scope.
- **Research, mapping, limitations:** run procedure steps 1 and 3: the freshness check and the coverage check per source → target. Correct wrong assumptions immediately (for example "Informatica to SQL" is PySpark + Lakeflow Jobs; IICS, BTEQ, DataStage and schedulers are manual). Split mixed estates into separate rows. Every Beta or Private Preview piece goes into the Platform Feature Limitations table with its fallback. Tell the user which date's coverage facts you used. Use `references/research-playbook.md` §3a.
- **Triage (Section 8):** the source system and a rough object count per estate are always in the Top-5 (`references/discovery-question-bank.md` §L). Unknown non-blocking inputs use the defaults in `migration/reference/effort_model.md` §1, recorded as **bold** assumptions (counts not confirmed by the Analyzer → estimate marked ±30%).
- **Approval gate (Section 9):** also present the coverage table (source → target, stage, treatment), the conversion path per source, the pilot / calibration sprint placed early with its re-baseline point, the data-validation approach, and who converts (Databricks, partner or customer). No migration hours before approval.
- **Estimation (Section 10):** run procedure steps 4–8 (share precedence, bucket formula, fixed lines, sanity check against no Genie Migrate, owner split). Do the bucket math in SQL. Then add the line items into the same SQL `VALUES` list, as one Estimation workstream per source (for example `05 Migration – Teradata SQL`), using the procedure's line-item names and the layout in 18.7.
  - **FDE hours = Databricks-owned lines only.** In partner-led or customer-led work, the FDE hours are the advisory share (named sample review, pattern guidance, pilot oversight, validation approach review). Partner or customer conversion effort is described in the Delivery Approach and Assumptions, never in the FDE Hours column.
  - **One Buffer row only.** Buffer = 15% engagement buffer of all sized rows + Beta contingency per Beta source (from `migration/reference/effort_model.md` §4), recorded in `meta.beta_contingency_hours`. The 15% base excludes the Beta contingency. The Buffer row's Sub-activities say it covers general delivery risk plus the manual-conversion fallback for each Beta source named, with no percentages.
  - Don't add generic orchestration or data quality rows for the same migrated objects, and never reduce testing, validation, orchestration or cutover hours elsewhere because conversion is automated.
  - The pilot exit becomes a Gantt Chart and Estimation deliverable: "Pilot complete; estimate re-baselined".
  - Rates and Cost come from the Section 18.5 rate card. The migration method produces hours only.
  - In the pre-artefact chat review, also show the coverage table, the bucket table, and a block labelled **"INTERNAL – do not share"** with the shares used and their source, the coverage-facts date, the saving versus no Genie Migrate, and open risks. If the saving is over 40% of the conversion subtotal, explain why or fix the inputs.

### 17.3 Customer-safe artefacts (guardrails)
Treat the scoping doc, the workbook and the SOW as customer-facing and apply `migration/reference/guardrails.md`:
- Never write conversion, accuracy or automation percentages (including "97%"), benchmark numbers, savings versus manual conversion, or outcomes that depend on Genie Migrate.
- Never name other customers from internal case studies. Never mention Devin or internal-only accelerators.
- The bucket table (with shares) and the INTERNAL block stay in chat only. The doc shows coverage stage and treatment plus object counts by source × complexity.
- Estimation **Activities/tasks** and **Sub-activities** text, and the Volumetric tab, name activities and object counts only, with no percentages.
- Assumptions use the guardrails' bold customer-safe wording. Name the review sample for advisory work (for example "up to 10 representative objects across simple, medium and complex").
- Unsupported pieces are in scope as manual conversion unless the user moves them to Out of Scope. Genie Migrate inference cost is customer consumption, not FDE hours.

### 17.4 Pilot results and revisions (Modes D and E)
When the user shares pilot results, follow procedure step 10. Use objects that **matched the source data**, and the blended rule for fewer than 10 objects. Recompute in SQL and produce a new scoping `.docx` + Estimates `.xlsx` version. The What Changed table shows old versus new migration hours per source, with no measured percentages in the doc. Show the measured share only in the chat INTERNAL block.

### 17.5 SOW (Mode F)
Migration scope, hours and milestones still come only from the fresh workbook read. Add the standard migration assumptions and the optional Service Description sentence from `templates/sow-template.md`. The validator blocks any percentage tied to Genie Migrate; still scan the SOW before delivering.

### 17.6 Corrections
If the user corrects a migration factor, per-object hour or rule, follow the procedure's Feedback section. Confirm the change with the user, then propose a precise edit to the matching `migration/reference/` file, with the source and date, for the migration owner to approve. Don't change `guardrails.md` without the owner. When coverage or benchmarks are refreshed from go/geniemigrate, update `coverage.md` / `conversion_factors.md` and their dates.

## 18.7 Migration rows (workbook)
- **Estimation:** one Workstream per source (for example `Migration – Teradata SQL`), one row per procedure line item (Assessment & inventory, Genie Migrate setup, Pilot & calibration, Accelerator-assisted conversion & review, Manual conversion, Unit testing, Data validation, Integration & end-to-end testing, Orchestration rebuild, Performance tuning), each traced to its MIG rule ID. Only Databricks-owned lines; Ownership = `Databricks`. Beta contingency has no row of its own: its hours go into the single Buffer row. Sub-activities give object counts and the named sample, never percentages.
- **Gantt Chart:** Pilot & calibration sits early, and its exit reads "Pilot complete; estimate re-baselined".
- **Volumetric:** one row per source with object counts by type and S / M / L / VH, the inventory basis (Analyzer report or customer counts), and the converter (Databricks / partner / customer). No automation shares.
- **Assumptions & OOS:** the guardrails' customer-safe migration assumptions, plus partner or customer conversion effort stated as theirs.