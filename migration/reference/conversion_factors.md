# Automation share per source: what to plan with

⚠ **INTERNAL ONLY.** The benchmark percentages below come from the internal EPL training deck. **Never** write them, or any conversion / accuracy percentage, in customer-facing text (SOW, deck, email, sheet shared with the customer or partner). See `guardrails.md` for the wording to use instead.

## 1. Published benchmark (what Genie Migrate converts correctly)
Source: "[EPL Training] Genie Migrate and Data Warehouse Migrations – Nov 12, 2026" (go/geniemigrate → EPL training), slide "Accurate code, out of the box".
Definition used by the product team: *"Each benchmark is a custom evaluation suite built from customer code. A file counts as converted when the output runs on Databricks and preserves the original logic (semantic check scored by an LLM judge)."*

| Source | Benchmark (files converted) | Stage |
|---|---|---|
| Amazon Redshift | 97% | GA |
| Oracle | 88% | GA |
| Snowflake | 87% | GA |
| T-SQL (SQL Server, Synapse) | 86% | GA |
| Teradata | 86% | GA |
| Google BigQuery | 85% | GA |
| Informatica PowerCenter | 80% | Beta |
| PySpark notebook target (all 7 warehouses) | "80%+ / 85%+" (AI Factory) | GA |
| SSIS, Alteryx | no published number | PrPr / Beta |
| Anything not supported | 0% | – |

The external pitch says *"over 97% conversion accuracy for SQL code"* and *"reducing delivery timelines by 25%"*. These are marketing headlines. **Don't plan with them.**

## 2. Why we don't plan with the benchmark as-is
- **"Runs and keeps the logic" is not "produces the right data".** Real customer example (BigQuery → Databricks, 120 data marts): **85%** of converted models ran as-is, **+10%** more after a one-line fix, but only **75%** matched the source aggregates. Hidden business rules (e.g. which timezone a timestamp uses) aren't in the code.
- The benchmark is measured per **file** on curated suites. A customer's estate has its own mix, dead code, and dynamic SQL.
- The product team's own guidance: *"Conversion accuracy is one stage — migration is the whole chain"* (dependencies, orchestration, governance, deployment, monitoring, reconciliation). *"If pressed for a %, always state the denominator; never a naked number."*
- The product team's own estimating advice: *"Run Genie Migrate on a sample of easy, medium, and hard files, then scale the result to the full estate."* That is our pilot / calibration sprint.

## 3. Planning automation share (default) = benchmark × confidence factor
| Stage | Confidence factor | Reason |
|---|---|---|
| GA | **0.85** | Gap between "runs" and "data matches" in the customer example (75/88 ≈ 0.85). |
| Beta | **0.75** | Beta, results can change, smaller evidence base. |
| PrPr / TBD / unsupported | **0** | Plan as manual. |

| Source → target | Benchmark | Factor | **Planning share `a`** |
|---|---|---|---|
| Redshift → DBSQL / PySpark | 97% | 0.85 | **82%** |
| Oracle → DBSQL / PySpark | 88% | 0.85 | **75%** |
| Snowflake → DBSQL / PySpark | 87% | 0.85 | **74%** |
| SQL Server / Synapse (T-SQL) → DBSQL / PySpark | 86% | 0.85 | **73%** |
| Teradata (SQL, not BTEQ) → DBSQL / PySpark | 86% | 0.85 | **73%** |
| BigQuery → DBSQL / PySpark | 85% | 0.85 | **72%** |
| Informatica PowerCenter → PySpark + Lakeflow Jobs | 80% | 0.75 | **60%** |
| Any warehouse → SDP (Beta) | use the source's benchmark | 0.75 | e.g. T-SQL 86% → **65%** |
| SSIS (PrPr), Alteryx (Beta, no benchmark) | – | – | **0%** unless the customer is enrolled and a pilot gives a number |
| Teradata BTEQ, Informatica IICS/IDMC, DataStage, Talend, Ab Initio, SAS, COBOL, Airflow / Control-M / Autosys | – | – | **0%** (manual) |

Then apply the complexity adjustment from `effort_model.md` (L × 0.85, VH × 0.6).

## 4. Rules
1. **The share the user gives wins, if they give one.** If the FDE or EM says "plan with 60%", use 60% and say so. Still apply review, unit test and data validation to every object.
2. **A pilot result beats everything.** After a pilot, replace `a` with the measured share of objects that **matched the source data** (not just "ran"). Write down the sample size. With fewer than 10 objects, blend it: `a = (pilot + planning) / 2`.
3. **Never round up.** If you're unsure between two numbers, use the lower one.
4. **Don't stack savings.** The automation share already covers the conversion saving. Don't also cut testing, validation or project management because "Genie Migrate is fast".
5. Show the user the table you used (source, benchmark, factor, `a`, and where it came from) every time.

## 5. Other useful facts (internal)
- **Inference cost:** median **$1.06 per SQL file** (≈15.1 DBUs at US list). PySpark target costs ~**56% more** than DBSQL for the same files. Typical migration = "thousands of dollars" of inference. This is customer consumption, not services hours. Mention it as an assumption if the customer pays for compute.
- **Unsupported sources at large scale:** the internal field guidance points FDE-led work to **Devin** for sources Genie Migrate doesn't support (e.g. DataStage, Talend, COBOL) or to lift conversion at 1000s of objects. **Devin needs the customer's written consent** (an email reply is enough, kept with the engagement records) and is **FDE-team only**, never customer access. Don't assume Devin in hours. If you mention it, it's an option to confirm.
- An internal **Informatica "Migration Factory" / informatica-viz** asset (field team, not the Genie Migrate product) also handles IDMC and BTEQ. It's useful for assessment. Don't assume it in hours unless the FDE confirms it's available for this engagement.
- Genie Migrate is **UI-only**. REST APIs / MCP are planned for FY27 Q4.
- **Refresh:** re-read go/geniemigrate and the EPL deck monthly. Benchmarks change as the product team's "AI Factory" loop improves conversion rates. Update this file and the date below.

_Last refreshed: 2026-12-08 (go/geniemigrate v29 dated 2026-11-24; EPL deck updated 2026-11-18)._