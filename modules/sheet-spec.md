# Module: Estimates workbook spec — SKILL.md Section 18 (18.1–18.6)

**Load when:** assembling `estimate.json` for `render/build_estimates_xlsx.py` (Modes A, D, E). Migration rows: `modules/migration-genie.md` §18.7. The renderer implements the layout; this file tells you what to put in each field. The validator checks the mechanical rules (capacity, buffer, traces, clause counts/categories, quantitative deliverables, scenarios).

Every Estimates workbook is an `.xlsx` produced by `render/build_estimates_xlsx.py`. Same format for every archetype; only hours, Effort and wording change. Hours always come from Section 10 sizing. Resource value is `FDE` or `PM` (never "RSA"). Compute totals in SQL first; the workbook uses live formulas for Cost, row Totals and Totals rows.

## 18.1 Assumptions & OOS (tab 1)
Header: `#` | `Assumptions` | *(spacer)* | `Out of Scope` | *(spacer)* | `Advisory Sections` (hands-on: `Delivery Sections`) | *(spacer)* | `Deliverables`
- Numbered rows; columns run independently.
- Assumptions (≥30 for A2–A4, ≥15 for A1; ≤35 words each) selected from `clauses/assumptions.md` (§A engagement clauses + §B technical category sweep), each prefixed `[Category]`, slots filled with features, volumes, owners and weeks; plus engagement-specific ones. A §B category with nothing to say gets one line stating why.
- Deliverables column: quantitative per `clauses/deliverables.md` (count × artefact, named scope, exit criterion).
- Out of Scope (8–12, each ≤20 words) selected from `clauses/out-of-scope.md`, plus every exclusion in a partner/delivery SOW and every Optional requirement.
- Advisory/Delivery Sections = Estimation activities in order (excluding buffer and PM); Deliverables = matching deliverable for each, with named counts.
- Below: **Engagement Objective** (one paragraph: customer, partner, duration, volumes) and **Disclaimer** (one paragraph).

## 18.2 Estimation (tab 2)
Header: `Sno` | `Workstream` | `Phases` | `Activities/tasks` | `Sub-activities` | `Deliverables` | `Effort` | `Resource` | `Ownership` | `Trace` | `Hours` | `Rate` | `Cost` | `Week 1` … `Week N` | `Totals`
- Effort = `Advisory`, `Hands-on`, `Conditional` or `Buffer`; Resource = `FDE` or `PM`; Ownership = `Databricks`; Trace = R-number(s) or rule ID.
- Phases: Architecture Review, Design Pattern, Code Review, Advisory, Build, Test, Contingency, Program Management.
- One row per workstream-level activity (typically 10–15) grouping the Section 10 sized items; Sub-activities state what is reviewed / built and the named sample (1–3 sentences).
- ML, Genie and GenAI are separate workstreams with 2–3 rows each (rule 1.27).
- Hours = formula summing week columns (must equal SQL-sized hours); Cost = Hours × Rate.
- Buffer row (Effort = Buffer, Phase = Contingency, 15%) and PM row, both spread across weeks. Conditional rows go in `conditional_rows` (below the Totals row) unless approved inside the total.
- Optional `scenarios` tag per row (`["A","B","C"]`; omitted = all) for Good / Better / Best.

## 18.3 Gantt Chart (tab 3)
- Row 1 title: `<Customer> — Databricks FDE <Advisory|Delivery> : <N>-Week Gantt (tied to Estimation)`; row 2 capacity note. One row per Estimation row with identical weekly hours; non-zero cells shaded; bold `Weekly total (hrs)`. No week above pace × FDE count.
- Sequence advisory slightly ahead of the partner's or customer's build phases.

## 18.4 Volumetric (tab 4)
- Rows (`volumetric`): units in scope, sources, current platform, tables, jobs/workloads, curated assets, BI/reports, existing workloads, code-review sample, environments, target environment, delivery timeline — only stated values ("not stated" otherwise). Engagement summary is added by the renderer.

## 18.5 Pricing (tab 5)
- Rows FDE, PM, Total; with `budget` the renderer adds Budget and Headroom.
- Rates and commercial models: `pricing/rate-card-india.md`. Non-India customer → `[regional rate card needed]` (renderer does this when `meta.region` ≠ india).
- **Scenarios (optional):** when a budget cap, hard deadline or ambiguous scope exists, fill `scenarios` (A Guardrailed MVP — Core R-numbers only, fits the cap, deferred items named; B Recommended baseline — the main estimate; C Full / accelerated — exhaustive scope or multi-FDE compressed timeline). Compute all three in one SQL pass (`references/hour-heuristics.md` §4). The renderer adds a Scenario comparison block below the Pricing table; the reader ignores it and restores scenarios from `_meta`. This replaces the old "fits the cap variant".

## 18.6 Formatting and naming
- Applied by the renderer (bold grey headers, borders, wrap, freeze panes, widths). File name: `<Customer>_<Use_case>_FDE_Estimates_v<N>.xlsx`.