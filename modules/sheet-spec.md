# Module: Estimates workbook spec — SKILL.md Section 18 (18.1–18.6)

**Load when:** assembling `estimate.json` for `render/build_estimates_xlsx.py` (Modes A, D, E). Migration rows: `modules/migration-genie.md` §18.7. The renderer implements the layout; this file tells you what to put in each field. The validator checks the mechanical rules (capacity, buffer, traces, clause counts/categories, quantitative deliverables, scenarios).

Every Estimates workbook is an `.xlsx` produced by `render/build_estimates_xlsx.py`. Same format for every archetype; only hours, Effort and wording change. Hours always come from Section 10 sizing. Resource value is `FDE` or `PM` (never "RSA"). Compute totals in SQL first; the workbook uses live formulas for Cost, row Totals and Totals rows.

## 18.0 Workbook layout (v3.6) and Overview (tab 0)
Tabs in order: `Overview`, `Assumptions & OOS`, `Estimation`, `Gantt Chart`, `Volumetric`, `Pricing`, hidden `_meta` (`layout_version` = 3.6). The reader finds tables by tab and header names, so 3.5 workbooks (no Overview, header row 2, no `Hands-on by`) still read back.
- **Overview** (derived, never read back; built from existing fields, nothing new to fill): title, customer/partner/use case/type/funding/weeks, live FDE, PM and total hours and fees, objective, "What you get, by workstream" (deliverables, FDE hours excl. buffer, weeks active), "What we need from you" (`customer_provides` or `prerequisites`), top 5 exclusions, conditional-scope note, disclaimer. It answers the sponsor's question in one minute: what am I buying, by when, for how much, and what must I do.

## 18.1 Assumptions & OOS (tab 1)
Header: `#` | `Assumptions` | *(spacer)* | `Out of Scope` (v3.6 removed the duplicated Sections/Deliverables lists; they now sit on Overview and Estimation)
- Numbered rows; columns run independently.
- Assumptions (≥30 for A2–A4, ≥15 for A1; ≤35 words each) selected from `clauses/assumptions.md` (§A engagement clauses + §B technical category sweep), each prefixed `[Category]`, slots filled with features, volumes, owners and weeks; plus engagement-specific ones. A §B category with nothing to say gets one line stating why.
- Deliverables column: quantitative per `clauses/deliverables.md` (count × artefact, named scope, exit criterion).
- Out of Scope (8–12, each ≤20 words) selected from `clauses/out-of-scope.md`, plus every exclusion in a partner/delivery SOW and every Optional requirement.
- Below: **Engagement Objective** (one paragraph: customer, partner, duration, volumes) and **Disclaimer** (one paragraph).

## 18.2 Estimation (tab 2)
Title rows 1–2, header row 3: `Sno` | `Workstream` | `Phases` | `Activities/tasks` | `Sub-activities` | `Deliverables` | `Effort` | `Resource` | `Ownership` | `Hands-on by` | `Trace` | `Hours` | `Rate` | `Cost` | `Week 1` … `Week N` (the redundant trailing `Totals` column was removed in v3.6). `Rate` links to Pricing B2/B3 (single rate source). Week cells are the only inputs (blue); Buffer rows amber, PM rows lavender; drop-down lists on Effort and Resource; filter on the header.
- `Hands-on by` (optional `rows[].hands_on_by`): who does the build. Default: Advisory FDE rows → `meta.partner`, else `Customer`; all other rows → `Databricks`. Set it explicitly when that default is wrong; it removes the "Ownership = Databricks but the partner builds" ambiguity.
- Effort = `Advisory`, `Hands-on`, `Conditional` or `Buffer`; Resource = `FDE` or `PM`; Ownership = `Databricks`; Trace = R-number(s) or rule ID.
- Phases: Architecture Review, Design Pattern, Code Review, Advisory, Build, Test, Contingency, Program Management.
- One row per workstream-level activity (typically 10–15) grouping the Section 10 sized items; Sub-activities state what is reviewed / built and the named sample (1–3 sentences).
- ML, Genie and GenAI are separate workstreams with 2–3 rows each (rule 1.27).
- Hours = formula summing week columns (must equal SQL-sized hours); Cost = Hours × Rate.
- Buffer row (Effort = Buffer, Phase = Contingency, 15%) and PM row, both spread across weeks. Conditional rows go in `conditional_rows` (below the Totals row) unless approved inside the total.
- Optional `scenarios` tag per row (`["A","B","C"]`; omitted = all) for Good / Better / Best.

## 18.3 Gantt Chart (tab 3)
- Row 1 title: `<Customer> — Databricks FDE <Advisory|Delivery> : <N>-Week Gantt (tied to Estimation)`; row 2 capacity note. Columns `Activities/tasks` | `Role` | `Effort` | `W1…WN` | `Total`. Every cell is a formula linked to Estimation (v3.6), so edits flow through and the plan cannot drift; bars are conditional formatting. Rows below: `FDE total`, `PM total`, `Weekly total`, and when `meta.pace_hpw` is set `FDE capacity` and `FDE headroom` (negative headroom turns red). Capacity compares FDE hours only, never PM.
- Sequence advisory slightly ahead of the partner's or customer's build phases.

## 18.4 Volumetric (tab 4)
- Rows (`volumetric`): units in scope, sources, current platform, tables, jobs/workloads, curated assets, BI/reports, existing workloads, code-review sample, environments, target environment, delivery timeline — only stated values ("not stated" otherwise). Engagement summary is added by the renderer.

## 18.5 Pricing (tab 5)
- Rows FDE, PM, Total; with `budget` the renderer adds Budget and Headroom.
- Rates and commercial models: `pricing/rate-card-india.md`. Non-India customer → `[regional rate card needed]` (renderer does this when `meta.region` ≠ india).
- **Scenarios (optional):** when a budget cap, hard deadline or ambiguous scope exists, fill `scenarios` (A Guardrailed MVP — Core R-numbers only, fits the cap, deferred items named; B Recommended baseline — the main estimate; C Full / accelerated — exhaustive scope or multi-FDE compressed timeline). Compute all three in one SQL pass (`references/hour-heuristics.md` §4). The renderer adds a Scenario comparison block below the Pricing table; the reader ignores it and restores scenarios from `_meta`. This replaces the old "fits the cap variant".

## 18.6 Formatting and naming
- Applied by the renderer: navy title and slate headers with white text, light row banding, blue input cells, amber buffer, lavender PM, currency and hour formats, gridlines off, freeze panes, landscape fit-to-width print with repeated headers, recalculation on open. Do not restyle by hand. File name: `<Customer>_<Use_case>_FDE_Estimates_v<N>.xlsx`.

## 18.8 Row writing standard (v3.6)
| Field | Rule | Avoid |
|---|---|---|
| Workstream | `NN Domain`, 1–4 words | sentences |
| Phases | controlled list in 18.2 | mixing phase and workstream |
| Activity | verb + object + material scope: "Build and certify 5 metric views" | noun fragments ("5 metric views", "Benchmark gate"), meeting lists |
| Sub-activities | method + named scope/sample + who builds; 1–3 sentences | open-ended "support", tool lists |
| Deliverables | count × artefact + named coverage + `exit:` measurable criterion | "guidance", "best practices" alone |
| Assumption | `[Category]` + party + condition + week: "[Identity & security] The customer grants workspace admin access by Week 1." | "access will be provided as needed" |
| Out of scope | the excluded action or volume boundary: "Configuration of Genie agents beyond the 2 included." | "anything not listed" as the main exclusion |
Hands-on verbs: build, configure, implement, reconcile, test. Advisory verbs: review, assess, recommend, validate, guide (the partner or customer builds; say so in Sub-activities and `Hands-on by`). Name the threshold scope in exits (per agent or in aggregate). Buffer row: activity `Buffer (15%) — delivery contingency`, sub-activities "reserved effort for in-scope delivery uncertainty; does not extend scope". Conditional rows: add `deliverable` and `trace` (shown in the conditional block).

v3.7 additions (⚙ validator, WARNING while piloted):
- `rows[].capability` on every FDE row: the Databricks capability the work exercises, from `config/estimation-policy.json` `capabilities` (`Engagement` for discovery, PM and handover-only rows); shown in the Overview "Databricks capability" column ⚙ `DELIV-CAP`.
- Hands-on deliverables end with `exit: <number> <measure> on <sample>[, signed by <role>]` ⚙ `DELIV-EXIT`. Commit to outputs and acceptance; state outcomes as objectives, never guarantees (T&M / advisory) ⚙ `EST-SAFE`.
- Banned unless counted and capped: support, guidance, best practices, assist, as needed, ongoing ⚙ `STRUCT-DELIV`.
- `rows[].layer` (`technical` default, `risk` = Buffer, `floor`, `negotiated`) and optional `rows[].range {low, high}` feed the sizing review card (SKILL.md §9.1); the workbook layout is unchanged apart from the Overview capability column.
