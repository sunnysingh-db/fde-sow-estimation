# Engagement archetypes

Classify every engagement into one archetype **before** sizing (SKILL.md Section 10.1). State the evidence (phrases from the inputs) that selected it. Combine the archetype with one or more domain packs (`packs/domain-packs.md`).

Bands are calibrated from `benchmarks/` (India FDE engagements 2024–2026) and must be re-checked against the nearest benchmarks on every run.

## Selection signals

| Archetype | Pick when the inputs say | Typical FDE band | Pace (h/week per FDE) | Scope-mode default | PM default (if user says "assume") |
|---|---|---|---|---|---|
| **A1 Office-hours / assessment advisory** | "advisory", "office hours", "review", "assessment", "well-architected", "best practices", "SME", "debottleneck", 1–2 models or use cases, customer builds everything | 40–200 | 10–16 (time-boxed 4-week assessments up to 40) | fit-to-ask | none, or partial ≤10% |
| **A2 Advisory + guided build** | "guidance", "hands-on where needed", reference implementation, one stream or use case, customer team builds with FDE pairing | 80–320 | 20–25 | fit-to-ask | partial ≈15% of FDE |
| **A3 Hands-on POC / build** | "build", "POC", "MVP", "implement", "deliver", several use cases, App/agent delivery, Databricks owns build quality | 90–1,000+ | 40 | exhaustive | partial 15–20% (TPM) for ≤8 weeks; fixed h/week for longer builds |
| **A4 Migration** | legacy code / ETL / scheduler / cross-cloud conversion | advisory 30–100; hands-on per `migration/` (large estates run to thousands of delivery hours with multi-role teams) | advisory 17–32; hands-on 40 | exhaustive | advisory partial ≈15–18%; hands-on ≈10% of delivery hours |
| **A5 Subscription / retainer / squad** | "N months", "days per week", "subscription", "squad", "fixed capacity", "CoE" | fixed by contract | per contract | focus areas | per contract |
| **A6 Programme advisory / design authority** (v3.2) | partner- or customer-led build **and** ≥ 3 workstreams **and** ≥ 12 weeks (e.g. "8–10 month programme", "work packages WP1–WPn", several technology / business-line waves, joint SOW with a partner) | max(weeks × 20–25, bottom-up rows) — typically 600–1,500 | 20–25 sustained (30 in discovery); never < 15 while waves run | exhaustive | 4 h/week × weeks when ≥ 3 parties; else ≈10 percent |

**A2 vs A6:** pick A6 whenever all three A6 signals hold, even if every row is advisory. A2 bands (80–320 h) come from 1–2 workstream engagements and must not be used to cap a programme.

When signals conflict (e.g. "small project, immediate approval" + a long requirement list), size the full scope **and** a "fits the signal" variant; show both with the delta and let the user choose.

## Sizing model per archetype

### A1 Office-hours / assessment advisory
- Hours = Σ(topic reviews × 2–10 h) + documents (4–10 h each) + gap report (5–10 h). Code-review samples sized per pipeline/model (≈5 h per sampled pipeline in a platform review).
- No hands-on rows. Buffer 15% (single row). 1–2 deliverables (best-practice / gap report, architecture recommendations). OOS up to 12 items.
- Mandatory rule rows: `A1-DISC` discovery & architecture review; `A1-DOC` recommendations document; `A1-READOUT` final readout.

### A2 Advisory + guided build
- Hours = activity rows from the domain packs × advisory factor (40–60% of hands-on baseline), with hands-on rows marked `Hands-on`.
- Repeated units: unit 1 full, then the decreasing curve (85% → 60% → 45% → 30%); "passive advisory" for a long tail (e.g. 100+ remaining models) as one capped row.
- 2–4 deliverables; OOS 6–10 items.
- Mandatory rule rows: `A2-DISC`, `A2-ARCH` solution/architecture design, `A2-DOC` best-practice and architecture document, `A2-KT` knowledge-transfer session(s).

### A3 Hands-on POC / build
- Full activity rows from the packs at hands-on baseline. Size each role separately (FDE, PM).
- Always-on rule rows (keep unless the user marks them customer-owned, with reason): `A3-GOV` project governance cadence; `A3-ENV` environment/workspace setup, service principals and secrets; `A3-SEC` security review; `A3-PARITY` parity/validation against current output (when replacing an existing workload); `A3-UAT` UAT support and KT per use case; `A3-RUNBOOK` runbooks/handover; `A3-HYPER` hypercare (default 2 weeks, optional in POCs).
- Per-use-case template for porting an existing workload: discovery → port → parity → scale → MLOps → UAT/KT.
- Deliverables uncapped but itemised with named counts.

### A4 Migration
- Follow SKILL.md Section 17 and `migration/` exclusively. Pilot first; Beta contingency inside the single Buffer row.

### A6 Programme advisory / design authority (v3.2)
- **Sizing order:** (1) duration rows from `references/hour-heuristics.md` §1c (design authority 3 h/week × weeks, gate per wave, go-lives, hypercare); (2) one `*-WAVE` row per technology / business-line / site wave; (3) workstream rows sized from §1b volume tiers with the advisory factor applied to review rows only; (4) 15 percent buffer; (5) check FDE hours ≥ weeks × 15 (MATH-FLOOR, ERROR for A6).
- **Pace:** 25–30 h/week in discovery and foundation, then a sustained 20–25 h/week; no taper below 15 h/week until the last build wave has gone live. Hypercare weeks may drop to 8 h/week.
- **Mandatory rule rows:** `A6-DISC` discovery (≈4 weeks), `A6-ARCH` architecture agreement, `A6-DA` weekly design authority, `A6-GATE` wave gate reviews, one `*-WAVE` row per wave, `A2-DOC`, `A2-KT` (≥ 1 KT session per workstream family), `A3-HYPER` hypercare; plus every pack's mandatory rows.
- **Partner delivery:** FDE hours never absorb partner build effort. If the user asks for partner effort, present it as a separate estimate (e.g. a partner row under each FDE row at the partner's rate). The standard renderers accept FDE and PM rows only, so partner rows are an open renderer item (CHANGELOG) — say so when you produce them.
- **Deliverables:** gate sign-off per wave, design-authority log, pattern guides per workstream; OOS states that build is partner/customer-owned.
- **Benchmarks:** compare only against benchmarks with ≥ half the workstreams and ≥ half the weeks (validator scale matching); with fewer than 3, explain the basis instead of shrinking to small engagements.

### A5 Subscription / retainer
- Hours = days/week × 8 × weeks (capacity); scope written as focus areas with outcomes, not activity hours. Buffer is not added on top of contracted capacity.

## Pace and duration rules
- Weeks = (FDE rows + buffer) ÷ (pace × FDE count), rounded up. Show a range (e.g. "6–7 weeks") when pace was assumed.
- **When a programme duration is stated (v3.2):** duration is an input, not an output. Set `meta.duration_weeks`, size the §1c duration rows first, and check hours ≥ weeks × 15 × FDE count (MATH-FLOOR). Never shorten the plan to the build window if the programme (incl. cutover and hypercare) runs longer.
- No Gantt week above pace × FDE count; never more than 40 h/week per FDE.
- Multi-FDE: give both elapsed weeks and single-FDE weeks.

## Lessons from calibration (keep in mind)
- First-pass scoping sheets often land well above the signed SOW (one Genie/ontology engagement went from 500 to 250 FDE hours between first scoping and signature). Run the benchmark check before showing a first number.
- Advisory engagements sized with hands-on heuristics roughly double (blind tests: 145 vs 70; 191 vs 140). Always apply the archetype factor and pace.
- Builds that port existing data-science code are under-sized when parity checks, UAT and post-launch support are dropped. Keep `A3-PARITY`, `A3-UAT`, `A3-HYPER`.
- **Under-sizing is just as real as over-sizing (Dec 2026, partner-led energy lakehouse programme):** a 9-work-package, 10-month advisory programme first came out at 520 FDE h (avg 16 h/week, tapering to 8 h/week) and had to be re-sized to 1,084 FDE h (~25 h/week). The 491-hour gap: volume-blind rows (43 percent), duration-blind cadence and taper (21 percent), minimum AI rows used as the size (20 percent), missing per-wave rows (16 percent). Fixes: A6, §1b volume tiers, §1c duration rows, WAVE rows, MATH-FLOOR, scale-matched benchmarks.

## Adding a new archetype
If an engagement doesn't fit (e.g. training/enablement programme, DR drill, cross-region platform move), size it with the closest archetype, label the gap in the Estimation basis, and propose a new section here with: signals, sizing model, pace, PM default, mandatory rule rows, deliverable/OOS caps, and the benchmark(s) that justify the band (SKILL.md Section 16.3).

## Advisory style guide (added 2026-12-16) — SKILL.md rule 31

**Scope.** §A is the *default writing and layout style* for partner-led advisory estimates and SOWs (A1/A2/A6 where a delivery partner builds and Databricks advises). It is a style pattern, **not** a sizing rule and not a blanket template: hours still come from SKILL.md Sections 10 and 30 plus the user's instructions, and engagement-specific user instructions win. Do not apply §A to hands-on builds (A3), hands-on migrations or subscriptions (A5) unless asked.
Customer-specific approved estimates are not stored in the skill; in Modes D/E the user supplies the approved previous version as the baseline (SKILL.md rule 31).

### §A. Default style for partner-led advisory sheets and SOWs
**A1. Estimation tab**
- 10-12 rows, one per delivery phase of the partner plan, plus one PM row. Fewer, broader rows beat many fine-grained rows.
- Workstream = partner delivery phase, short: `Discover`, `Foundation`, `Ingest`, `Transform`, `Validation`, `<domain use case>` (e.g. `Customer 360`, `Claims Analytics`), `Consume`, `Code Review`, `Go-Live`; `All Workstreams` for the PM row.
- Phases values: `Solution Design Review`, `Design Pattern`, `Advisory`, `Code Review`, `Handover`, `Program Management`.
- Activity names: `<Topic> Design-Pattern Advisory`, `<Topic> Review`, `<Source> → Databricks <Target> ... Advisory`, `<Topic> Approach Advisory`, `Go-Live Readiness Review & Consolidated Handover`, `Program Management & Coordination`; technology in brackets where useful, e.g. `(MySQL + PostgreSQL)`, `(Genie Migrate)`, `(Customer 360)`, `(representative)`.
- Sub-activities: one sentence — what Databricks reviews/guides → the representative sample → who builds. E.g. "Ingestion pattern for the MySQL and PostgreSQL sources with Lakeflow Connect, reviewed on one representative source of each type; <Partner> replicates across the rest." / "Reconciliation approach against Redshift, reviewed on one representative flow; <Partner> builds and runs the reconciliation." / "Guidance on ... and on issues <Partner> escalates during build and UAT."
- Samples are small and named: 1 representative source per source type, 1 representative job/flow per pattern, up to 3 jobs for code review. Long tail = escalation-based advice, not volume-scaled review hours.
- Deliverables: short noun phrases — `<Topic> Recommendations`, `<Topic> Guidance`, `<Topic> Review Notes`, `(sample-based)` where a sample applies; Go-Live = review notes + "Consolidated Recommendations & Handover Doc"; PM = "Advisory Status Notes".
- Effort = `Advisory` on every row (hands-on only when the user asks). Ownership = `Databricks`.
- PM row: workstream `All Workstreams`, phase `Program Management`, "Coordination, scheduling and advisory status notes across the engagement (on top of the FDE allocation)", tapered ≈4 h/week at start and close, 2-3 h/week mid-engagement.
- Weekly shape: front-load Discover/Foundation/Ingest W1-W3, Transform + Validation mid-engagement, a dip during partner build-only weeks, Go-Live/handover peak in the last 2 weeks; total weekly load (FDE + PM) ≈ 25-28 h for 1 FDE.
- Language: "<Partner> builds / configures / replicates across the rest"; Databricks "reviews / advises / guides". Name the partner wherever ownership could be ambiguous.

**A2. Volumetric tab** — columns `#`, `Dimension / Workload`, `Volume (as-is, per delivery proposal)`; one line per row, `~` for approximate figures. Rows: Source systems; Current platform; Bronze; Silver & scripts; Gold; domain use case; Consumption; Target environment; Delivery timeline as partner phases with week ranges joined by `→`. Engagement summary: Customer; Partner (delivery) — "owns planning, execution, testing, cutover, hypercare & all migration outcomes"; Engagement type — "Databricks FDE advisory — solution design guidance, design patterns, technical reviews & key decisions".

**A3. Pricing tab** — `Role` | `Rate card (per hour)` | `Hours` | `Cost`, then Total.

**A4. Still governed by SKILL.md unless the user overrides for an engagement** — terminology rule 1 (FDE), PM rate in `pricing/rate-card-india.md`, 15% buffer rule, Genie Migrate guardrails. If a user-approved sheet deviates, follow the deviation only for that engagement and flag it elsewhere. Fonts/fills come from `render/build_estimates_xlsx.py`; if the original .xlsx is supplied, match its fonts and fills.
