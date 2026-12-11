# Effort model: code conversion with Genie Migrate

The principle: **Genie Migrate cuts the typing, not the testing.**
- **Every** object still gets unit-tested and data-validated, whether Genie Migrate converted it or a person did.
- Only the share Genie Migrate converts correctly (the **automation share**) is cheaper. Those objects need a review and small fixes instead of a full rewrite.
- The rest (**1 − automation share**) is converted by hand, then tested and validated like everything else.

All hour values below are **planning assumptions** (owner: the estimation-skill owner). Replace them with the customer's pilot results as soon as you have any (see step P in `SKILL.md`).

## 1. Inputs you need, per source
| Input | Where it comes from | If unknown |
|---|---|---|
| Source system + version | Customer / partner | Ask (blocking). |
| Target (Databricks SQL, PySpark, SDP, Lakeflow Jobs) | Solution design | Default: DBSQL for warehouse SQL; PySpark + Lakeflow Jobs for Informatica. |
| Object inventory by type | **Genie Migrate Analyzer** (SQL or ETL) or Profiler output; otherwise the customer's own counts | Use the customer's counts, add a **bold** assumption "counts to be confirmed by the Analyzer", and mark the estimate ±30%. |
| Complexity split (S / M / L / VH) | Analyzer complexity grades | Default split **S 40% · M 35% · L 20% · VH 5%**, stated in **bold**. |
| Release stage of this source → target | `coverage.md` | Re-read go/geniemigrate. |
| Automation share | `conversion_factors.md` (or the customer pilot) | Use the conservative default in that file. |

Object types to count separately: tables / views (DDL), stored procedures / scripts, SQL queries / reports, ETL mappings / workflows / packages, orchestration (jobs, schedules), utilities (load scripts, shell wrappers).

## 2. Hours per object (planning assumptions)

| Activity (per object) | S | M | L | VH | Applies to |
|---|---|---|---|---|---|
| **C** Manual conversion (rewrite + make it run) | 2 | 6 | 16 | 32 | objects NOT converted by Genie Migrate |
| **R** Review + fix Genie Migrate output (read the diff, fix flagged constructs, make it run) | 0.5 | 1.5 | 4 | 8 | objects converted by Genie Migrate |
| **U** Unit test (build test case, run, fix) | 0.5 | 1 | 2 | 4 | **ALL** objects |
| **V** Data validation (row counts, aggregates, sample column compare against the source) | 0.5 | 1 | 2 | 4 | **ALL** objects that produce data |

Tables/views with simple DDL: use S. ETL mappings: grade by transformation count from the ETL Analyzer (≤5 = S, 6–15 = M, 16–40 = L, >40 or custom code = VH).

**Automation share by complexity.** Complex objects convert less well. Apply the source's automation share `a` like this:
- S and M: `a`
- L: `a × 0.85`
- VH: `a × 0.6`

## 3. Formula, per source × complexity bucket
```
N          = object count in the bucket
a_b        = automation share for this bucket (section 2)
N_auto     = floor(N × a_b)      # always round DOWN
N_manual   = N − N_auto
hours      = N_auto × R  +  N_manual × C  +  N × (U + V)
```
Show this per bucket in a table (source, complexity, N, a_b, N_auto, N_manual, R/C/U/V, hours) so the user can check every number. Recompute the totals at the end and confirm they foot.

## 4. Fixed and percentage lines (add them per source unless stated otherwise)
| Line | Planning assumption | Notes |
|---|---|---|
| Assessment: Profiler + Analyzer runs, inventory, complexity grading | 16 h per source (+8 h per extra 1,000 objects) | Skip only if the customer already gave an Analyzer report. |
| Genie Migrate project setup: workspace, connections, conversion config, first run, triage of the output | 8 h per source | |
| **Pilot / calibration sprint**: convert a representative sample (10–20 objects across S/M/L), measure the real automation share and hours | 24 h per source | **Always include** unless the customer has already done one. Re-baseline the estimate after it. |
| Integration + end-to-end testing (pipelines run together, dependencies, schedules) | **15%** of (conversion + review + unit test) hours | |
| Orchestration rebuild: schedules, dependencies, Lakeflow Jobs | 1 h per scheduled job/workflow (S), 3 h (M/L) | Schedulers (Airflow, Control-M, Autosys) are not converted by Genie Migrate: always manual. |
| Performance tuning of converted code | 10% of conversion + review hours | Only if performance is in scope. |
| **Beta contingency** | **20%** of the (R + C + U + V) hours for that source | Only for Beta sources/targets. Show it as a separate line with the reason. |
| Data validation tooling | If Genie Migrate data validation applies (SQL Server/Synapse only, preview stage, **customer enrolled**): you may reduce **V** by 25%, stated in **bold**. Otherwise build or reuse a reconciliation framework: 16–24 h. | |

Never fold contingency into the per-object rates. Keep it visible.

## 5. Worked example (illustrative numbers, not a real customer)
Source: Informatica PowerCenter → PySpark + Lakeflow Jobs (**Beta**). 200 mappings: S 80 · M 70 · L 40 · VH 10. Automation share `a` = 60% (the planning share for Informatica in `conversion_factors.md`).

| Bucket | N | a_b | N_auto | N_manual | Hours |
|---|---|---|---|---|---|
| S | 80 | 0.60 | 48 | 32 | 48×0.5 + 32×2 + 80×(0.5+0.5) = 24 + 64 + 80 = **168** |
| M | 70 | 0.60 | 42 | 28 | 42×1.5 + 28×6 + 70×(1+1) = 63 + 168 + 140 = **371** |
| L | 40 | 0.51 | 20 | 20 | 20×4 + 20×16 + 40×(2+2) = 80 + 320 + 160 = **560** |
| VH | 10 | 0.36 | 3 | 7 | 3×8 + 7×32 + 10×(4+4) = 24 + 224 + 80 = **328** |
| **Conversion subtotal** | 200 | | 113 | 87 | **1,427** |

Then add: assessment 16 · setup 8 · pilot 24 · integration testing 15% of 1,427 = 214 · Beta contingency 20% of 1,427 = 285 · orchestration (e.g. 30 workflows × 1–3 h). Total = 1,427 + 16 + 8 + 24 + 214 + 285 = **1,974 h + orchestration**.

Compare without Genie Migrate (a = 0): 80×(2+1) + 70×(6+2) + 40×(16+4) + 10×(32+8) = 240 + 560 + 800 + 400 = **2,000 h** conversion subtotal. So at a 60% automation share, conversion drops from 2,000 h to 1,427 h (about −29%), **not −60%**, because testing and validation don't shrink. Say this to the user whenever the saving looks bigger than it is.

## 6. Who does the work
This skill produces **hours by activity**. It does **not** apply rates or money. Pass the hours to the estimation skill / rate card that the team uses. If the engagement is advisory (partner does the conversion), the Databricks hours are only the review/advisory share. Say clearly which hours are partner/customer effort and which are Databricks effort.