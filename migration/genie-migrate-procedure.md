---
name: genie-migrate-estimation
description: "Use whenever an estimate, scope or SOW includes converting legacy code to Databricks (SQL Server, Synapse, Teradata, Oracle, Snowflake, Redshift, BigQuery, Informatica PowerCenter, SSIS, Alteryx, DataStage, BTEQ, dbt, schedulers) to Databricks SQL, PySpark notebooks, Spark Declarative Pipelines or Lakeflow Jobs. Works out which parts Genie Migrate can convert (by source, target and release stage), plans a conservative automation share, and returns conversion, review, unit-test, data-validation and pilot hours per source. It never overcommits on conversion rates and never puts percentages in customer-facing text. Hours only: rates and money belong to the estimation skill / rate card."
---

# Genie Migrate–aware conversion estimate

**Core rule:** Genie Migrate cuts the typing, not the testing. For each source:
- Only the **automation share** of objects gets the cheaper "review and fix" effort.
- The rest is **converted by hand**.
- **Every** object, whichever way it was converted, is unit-tested and data-validated.

Reference files (read them, don't guess):
- `reference/coverage.md`: what Genie Migrate supports, source × target × stage.
- `reference/conversion_factors.md`: benchmark → planning automation share (**INTERNAL ONLY**).
- `reference/effort_model.md`: hours per object, formula, fixed lines, worked example.
- `reference/guardrails.md`: what never to say or commit to, and safe customer wording.

## Steps

1. **Freshness check.** Look at the "Last refreshed" date in `conversion_factors.md`. If it's more than 30 days old, or the user asks about a source/target not in `coverage.md`, try to re-read go/geniemigrate (https://databricks.atlassian.net/wiki/spaces/UN/pages/6995673301) and the Genie Migrate docs (https://docs.databricks.com/aws/en/migration/genie-migrate/). If you can't reach them, carry on with the reference files and tell the user which date's facts you used.

2. **Collect the inputs per source** (see `effort_model.md` §1): source + version, target, object inventory by type, complexity split, delivery model (FDE-led hands-on / partner-led with Databricks advisory / customer-led).
   - Look first in what the user already gave you: the conversation, attached files, the engagement folder, discovery notes, an Analyzer or Profiler report.
   - Ask **only** for what blocks the estimate: the source system and a rough object count. Ask at most 3 questions in one message.
   - Anything else you don't know: use the defaults in `effort_model.md` and write each one as a **bold** assumption.

3. **Check coverage** for every source → target pair in `coverage.md`:
   - Note the stage: GA / Beta / Private Preview / not supported.
   - Correct wrong assumptions straight away. For example: "Informatica to SQL" → PowerCenter converts to **PySpark + Lakeflow Jobs**; IICS isn't supported; BTEQ, DataStage and schedulers are manual.
   - Split mixed estates. Teradata SQL is supported but BTEQ is manual, so count them as separate rows.

4. **Pick the automation share `a`** per source with this precedence:
   1. a share the **user** states ("plan with 60%");
   2. a **pilot** result (objects whose data matched the source);
   3. the **planning share** in `conversion_factors.md` §3.

   Apply the complexity adjustment: L × 0.85, VH × 0.6. Never round up.

5. **Calculate per source × complexity bucket** with the formula in `effort_model.md` §3:
   `hours = N_auto × R + N_manual × C + N × (U + V)`.
   - If you can run code or SQL, use it for the arithmetic. Otherwise go step by step.
   - Re-add every total and confirm it foots before you show it.

6. **Add the fixed and percentage lines** (`effort_model.md` §4):
   - assessment, Genie Migrate project setup, the **pilot / calibration sprint** (always, unless one is already done);
   - integration + end-to-end testing at 15%;
   - orchestration rebuild (always manual);
   - **Beta contingency** at 20% for Beta sources/targets;
   - data-validation tooling;
   - performance tuning, only if it's in scope.

   Keep contingency as its own visible line.

7. **Sanity check against no Genie Migrate.** Also compute the conversion subtotal with `a = 0`.
   - Report the saving as hours and as a share of the conversion subtotal. Internally only.
   - If the saving is **more than 40%** of the conversion subtotal, re-check your inputs and say why it's that high. It's rarely right, because testing and validation don't shrink.

8. **Split the effort by owner.** Say who does each line:
   - **FDE-led hands-on:** Databricks does the lines.
   - **Partner-led:** the partner does the conversion. Databricks hours are the advisory share only: review of a **named sample** (e.g. "up to 10 representative objects across S/M/L"), pattern guidance, pilot oversight, validation approach review. Don't turn the partner's conversion hours into Databricks hours.
   - **Customer-led:** effort sits with the customer. Databricks hours are advisory only.

9. **Output, in this order:**
   1. **Coverage table**: source → target, stage, how it's treated (GA / Beta + contingency / manual).
   2. **Bucket table**: source, complexity, N, a_b, N_auto, N_manual, hours (with the R/C/U/V used).
   3. **Line items**: activity · owner (Databricks / partner / customer) · hours · basis. Use these names: *Assessment & inventory* · *Genie Migrate setup* · *Pilot & calibration* · *Accelerator-assisted conversion & review* · *Manual conversion* · *Unit testing* · *Data validation* · *Integration & end-to-end testing* · *Orchestration rebuild* · *Beta contingency* · *Performance tuning*. Hand these to the estimation skill / rate card the team uses; **this skill doesn't apply rates or money**.
   4. **Customer-safe assumptions and out-of-scope lines**, written with the wording in `guardrails.md`. **No percentages, no benchmark numbers, no customer names.**
   5. **INTERNAL notes**, clearly labelled "INTERNAL – do not share": the shares used and where they came from, the date of the coverage facts, the saving vs no Genie Migrate, open risks (Beta features, unsupported pieces, missing inventory).

10. **Re-baseline after a pilot.** When the user shares pilot results:
    - Recompute with the measured share. Use objects that **matched the source data**, not just "ran". If the pilot has fewer than 10 objects, use the blended rule in `conversion_factors.md` §4.
    - Update the per-object hours if the pilot measured them.
    - Show old vs new side by side.

## Feedback
If the user corrects a factor, an hour value or a rule ("our Teradata pilots land at 65%", "unit test for L should be 3 h"), confirm the change with them. Then propose a precise edit to the matching reference file, with the source and date, for the skill owner to approve. Don't change the guardrails without the owner.
