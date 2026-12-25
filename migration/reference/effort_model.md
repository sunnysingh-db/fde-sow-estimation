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

## 2b. dbt / SQL-model projects (Redshift, Snowflake, BigQuery, Postgres dbt or Dataform → Databricks)
> **Status: proposed by Sunny Singh on 21 Dec 2026. Pending approval by the migration owner.** Use these values with the label "dbt rates v0 (pending owner approval)" in the chat INTERNAL block. Evidence: ENG-20 (hands-on dbt takeover, 131 models), ENG-21 (advisory sample review), ENG-22 (tool-led fixed fee, 198 models + 291 other objects). See `benchmarks/2026-12-dbt-migration-patterns.yaml`.

dbt models are mostly SQL dialect changes inside a dbt project. They are not stored procedures. The C/R/U/V table in §2 overstates them by about 2× (ENG-20 backtest: 2,033 h modelled vs 900 h actual). dbt is **TBD in Genie Migrate** (`coverage.md`), so treat it as manual or tool-led unless go/geniemigrate says otherwise. The Redshift/Snowflake SQL inside the models may still go through Genie Migrate SQL conversion; if so, name it.

**First pick the delivery pattern** (it comes from the delivery-model question, SKILL.md rule 33). Never mix two patterns on the same models.

| Pattern | Who converts | Databricks hours (planning) | Evidence |
|---|---|---|---|
| **D1 Advisory sample review** | Partner or customer | Conversion strategy + playbook 8–12 h; review of a named sample at ≈1 h per model (sample 10–50); dbt-on-Databricks adapter/config, macros, incremental strategy guidance 4–8 h. The long tail is handled by escalation. | ENG-21 (sample of 50 dbt models in an 18-week programme), ENG-15 |
| **D2 Tool-led conversion + FDE oversight** | Migration tool or partner (often a fixed fee, priced outside FDE hours) | FDE target design and conventions 16–24 h, plus ≈0.4 FDE h per object for parity-evidence review and CI/CD/testing support, plus PM per §1c when there are ≥ 3 parties. The tool or partner fee is a separate commercial line, never FDE hours. | ENG-22 (192 FDE h across ~490 objects) |
| **D3 Hands-on conversion (squad)** | A hands-on squad: Databricks FDEs alone (**D3-DB**), or junior partner engineers working under FDE direction (**D3-DIRECTED**, the usual India pattern) | **Squad hours** per model, all-in (convert + unit test + data validation): **S 3 · M 6 · L 12 · VH 20 h**. Default dbt split **S 50 · M 35 · L 12 · VH 3** (bold assumption until the Analyzer grades it). Then add the §4 fixed lines: assessment 16 h, integration testing 15%, reconciliation framework 16–24 h, and orchestration only if it is in scope. **D3-DIRECTED split:** FDE hours = direction, design and review of **every** model (≈1 h per model, 0.5 h for S) plus the fixed lines that need a Databricks owner. Everything else is partner hands-on effort, shown as Partner rows or in `meta.other_delivery_hours`, never as FDE hours. | ENG-20: squad 900 h / 137 artifacts; FDE share 260 h (≈29%, ≈1.9 h per artifact) |

D3 grading of a dbt model: S = select/rename/cast with ≤ 2 refs; M = joins, window functions, incremental merge; L = macros, Jinja loops, Redshift/Snowflake-specific functions, snapshots; VH = custom materialisations, UDFs, or Python models. dbt tests and assertions count as part of their model, not as separate objects, unless they are migrated as separate data-quality checks (ENG-22: 243 assertions).

**Partial build already done (takeover / directed build):** count only the models that are **not yet signed off**, and split them into two groups.
- **Never converted:** D3 all-in rates.
- **Converted but not signed off:** review + fix + unit test + validate at §2 **R+U+V** rates: S 1.5 · M 3.5 · L 8 · VH 16 h (≈3.4 h per model on the default split). These are needed because the partner's unit tests can't be trusted (ENG-20: models reported "complete" without unit tests).

Then add:
- the retrofit of source changes made during the migration, at ≈1 h per changed model;
- **multi-cycle UAT** (ENG-20: the plan's 1 day of UAT became several incremental cycles).

**Show the squad as a range:** low = the partial-build split above; high = D3 all-in on every unsigned model. ENG-20 backtest: low 754 h (−16%), high 1,116 h (+24%), actual 900 h. The FDE share is sized separately, bottom-up (review every object ≈0.75 h + fixed rows): ENG-20 backtest 248 vs 260 FDE h (−5%).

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