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

### A5 Subscription / retainer
- Hours = days/week × 8 × weeks (capacity); scope written as focus areas with outcomes, not activity hours. Buffer is not added on top of contracted capacity.

## Pace and duration rules
- Weeks = (FDE rows + buffer) ÷ (pace × FDE count), rounded up. Show a range (e.g. "6–7 weeks") when pace was assumed.
- No Gantt week above pace × FDE count; never more than 40 h/week per FDE.
- Multi-FDE: give both elapsed weeks and single-FDE weeks.

## Lessons from calibration (keep in mind)
- First-pass scoping sheets often land well above the signed SOW (one Genie/ontology engagement went from 500 to 250 FDE hours between first scoping and signature). Run the benchmark check before showing a first number.
- Advisory engagements sized with hands-on heuristics roughly double (blind tests: 145 vs 70; 191 vs 140). Always apply the archetype factor and pace.
- Builds that port existing data-science code are under-sized when parity checks, UAT and post-launch support are dropped. Keep `A3-PARITY`, `A3-UAT`, `A3-HYPER`.

## Adding a new archetype
If an engagement doesn't fit (e.g. training/enablement programme, DR drill, cross-region platform move), size it with the closest archetype, label the gap in the Estimation basis, and propose a new section here with: signals, sizing model, pace, PM default, mandatory rule rows, deliverable/OOS caps, and the benchmark(s) that justify the band (SKILL.md Section 16.3).