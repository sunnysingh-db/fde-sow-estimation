# Databricks SOW Document Template (FDE) — standard structure

Derived from analysis of 16+ real Databricks Statement of Work documents across Indian BFSI, manufacturing, energy, retail and digital-native customers. Source SOWs used "RSA"; this template uses **FDE / Forward Deployed Engineer** throughout. Never write RSA. Never name other customers.

**Data rule:** scope, activities, FDE hours, outcomes, workstreams and timeline come only from a fresh read of the Estimates Sheet. Sections not covered by the Sheet use the standard text below with `[placeholders]`.

**Customer overlay:** if the same customer has a signed Databricks SOW, you may mirror its section order and its agreed clause wording; everything else follows this template.

## Document structure (Databricks standard order)

### 1. SOW Header (mandatory boilerplate)
```
STATEMENT OF WORK No. [001]

This Statement of Work Number [001] (the "SOW") describes professional services
to be performed by Databricks, Inc. ("Databricks") for [Customer Company Name]
("Customer") under the Order to which it is attached. This SOW may not be
modified or amended except in writing signed by a duly authorized representative
of each party.
```

### 2. Project Name
```
Project Name (the "Project")
[Customer] - [Engagement title from the Sheet name]
```

### 3. Duration of the Project
```
The total project duration is estimated at [N] weeks.
```
N = the last week with hours on the Sheet's Gantt Chart tab; if missing, compute in SQL as (FDE hours incl. buffer) ÷ (pace × FDE count) using the pace stated in the Gantt capacity note. Use a range ("[6–7] weeks") when the Sheet states one.

### 4. Background and Objective
Two short paragraphs: **Background** (current state and problem, from the Sheet's Volumetric and Assumptions tabs) and **Objective** (from the Sheet's Engagement Objective).

### 5. Service Description
Pattern A — Time and Material:
```
Service Description – In Time and Material (TM)
This is a Time and Material services engagement for Databricks to perform the
tasks highlighted in the Scope of Work section of the document for the customer
with best efforts.
```
Pattern B — Advisory:
```
The Databricks Forward Deployed Engineer (FDE) will provide technical advisory
and delivery guidance on the following focus areas: [workstream names from the Sheet].
```
Pattern C — Prepaid T&M / Success Credits / fixed-price cap: use the wording in `pricing/rate-card-india.md`.
Then 1–2 sentences summarising the workstreams named in the Sheet. Advisory bullets start with "Advisory on…", "Review of…", "Guidance on…".

### 6. Scope of Services
Mirror the Sheet's **Estimation** tab exactly (same workstreams, phases, activities, sub-activities, deliverables and hours, in the same order):
| Workstream / Phase | Activities/tasks | Sub-activities | Deliverables | FDE Hours |
Include the single Buffer row (Phase = Contingency) and the PM row as they appear in the Sheet. Close with the Totals row. **Detail-table mode:** with per-row hours (default) or without per-row hours (totals only) when the user or the customer's prior SOW asks. Conditional rows go in a separate table titled "Conditional activities (subject to trigger)".

### 7. Deliverables
Numbered list from the Deliverables column of the **Assumptions & OOS** tab, each with named counts in customer vocabulary.

### 8. Timelines
Mirror the Sheet's **Gantt Chart** tab: one row per Estimation row, same weekly hours.
| Task | Resources | W1 … WN |
Include the Buffer and PM rows. For more than ~12 weeks, group weeks into 4-week blocks. Add a note that the Gantt is indicative.

### 9. Databricks Resources
| Profile | Role | No. of Resources | Available Hours |
|---|---|---|---|
| Forward Deployed Engineer (FDE) | Architecture, solutioning, delivery guidance and build support | [N] | [total FDE hours from Sheet] |
| Databricks Project Manager / TPM | Coordination, tracking of hours, risks and escalations | 1 | [only if present in Sheet] |
| Total Resources | | [N] | |

Key definitions (include when using day/week units):
- "Day" means an 8-hour Service day, based on local business hours per Customer's Service location.
- "Week" means Monday–Friday, 9AM–6PM local time, excluding local holidays.

### 10. Assumptions
Every assumption in the Sheet's **Assumptions & OOS** tab (selected from `clauses/assumptions.md`), plus these standard items when not already present:
- Customer will provide access to environments, data and artifacts by Week 1.
- Customer will provide SMEs and domain experts on demand.
- Customer team deploys all artifacts to production environments.
- [Advisory only — hands-on implementation is the Customer's responsibility]
- The work will be delivered remotely. [when applicable]

**Migration assumptions (include only when the Sheet has migration lines).** Use the customer-safe wording in `migration/reference/guardrails.md`:
- Effort assumes accelerator-assisted conversion (Genie Migrate) for supported objects, with every object reviewed, unit-tested and data-validated by the delivery team.
- Objects that the accelerator cannot convert, or that fail review, are converted manually within the estimated hours.
- Object counts and complexity are based on [Analyzer report dated … / Customer-provided inventory] and will be re-baselined after the pilot.
- [Beta feature] is in Beta; if it isn't usable for this estate, the manual-conversion contingency applies. (One line per Beta source or target in the Sheet.)
- [Partner-led only] The partner performs code conversion. Databricks reviews up to [N] representative objects across simple, medium and complex.
- Genie Migrate inference consumption is billed to the Customer as platform consumption.

Optional Service Description sentence: "Genie Migrate, Databricks' AI-assisted migration tooling, will be used to accelerate code conversion for supported sources. The delivery team reviews, tests and validates all converted code against the source before sign-off."

**Never in a SOW:** conversion, accuracy or automation percentages (including "97%"), benchmark numbers, savings versus manual conversion, timeline commitments that depend on Genie Migrate ("fully automated", "zero manual effort", "X% faster"), other customers' names, or Devin or any internal-only accelerator.

### 11. Out of Scope
Every item in the Out of Scope column of the Sheet's **Assumptions & OOS** tab (from `clauses/out-of-scope.md`), plus these standard items when not already present:
- Any task not explicitly mentioned in the Scope of Services.
- Configuration and integration of non-Databricks products and systems.
- Workspace management, infrastructure, network provisioning.
- Data validation on downstream applications.
- Product fixes for platform limitations; workarounds only.
- Platform consumption costs.

### 12. Description of Databricks and Customer Responsibilities & Prerequisites
**Pre-requisites:** Databricks workspace deployed with access; cloud storage provisioned; source connectivity configured; code artifacts made available.
**Databricks to provide:** Forward Deployed Engineer and, as needed, other Databricks SMEs; engagement of Databricks engineering or product teams for technical blockers.
**Customer to provide:** technical, business and domain experts on demand; a Customer project manager; executive sponsorship; access to environment, data and artifacts.

### 13. Project Governance (optional annexure)
| Connect Type | Frequency | Expected Duration | Required Customer Stakeholders |
|---|---|---|---|
| Discovery workshop | As agreed at kickoff | 2 hours | [Leads] |
| Stand-up (led by FDE) | Daily or as agreed | 30 mins | [Leads] |
| Cadence call | Weekly | 30–45 mins | [Sponsor, Leads] |
| Steering committee | Bi-weekly / Monthly | 1 hour | [Sponsor, PM] |

### 14. Fees and Expenses
Table Role | Rate (per hour) | Hours | Fees (USD) with a Total row, from the Sheet's **Pricing** tab, then the funding sentence:
```
The Customer shall pay Databricks [N] Success Credits / [amount] for [total FDE hours]
FDE hours [and PM hours] at [rate]. Travel and living expenses, if on-site work is
requested, are reimbursed at actuals as per [policy].
```
Use `[regional rate card needed]` for non-India customers.

### 15. Signature Block
Page break, then a two-column borderless table: "For Databricks, Inc." | "For [Customer legal entity]", each with Signature / Name / Title / Date lines.

## Formatting (neutral Databricks standard)

- US Letter or A4 per customer preference; 1" margins.
- Header on every page: "databricks" logo (official logo image if available in the conversation; otherwise the text "databricks" in bold, colour #FF3621) and the line "Statement of Work".
- Body: a clean sans-serif (e.g. DM Sans or Arial) 10 pt, black, line spacing 1.15. Section headings bold, 11 pt, unnumbered.
- Tables: thin borders; header row bold on light grey or light blue; Totals row bold; Gantt bars shaded.
- Bullets for Deliverables, Assumptions, Out of Scope; ≤15 words each in the Sheet, full sentences allowed in the SOW.
- Formal, third-person, contractual tone; `[brackets]` for fields needing customer input.

## Output
- `.docx` only, produced by `render/build_sow_docx.py` (never Google Docs): `<Customer>_<Use_case>_Statement_of_Work_v<N>.docx` in the chat outputs. Header carries the official Databricks logo; the Timelines table is followed by the roadmap figure. Users upload to Drive themselves if needed.
- Check before delivering: no "RSA" anywhere, no other customer names, totals match the SQL recomputation, every count has named items.