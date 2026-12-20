# Scope model (`scope.json`) — v3.5.0

Load when assembling `estimate.json` (Modes A, D, E) and on every revision. The scope model is the single record of *what* is being sized; `estimate.json.rows` record *how many hours*. Schema: `render/scope.schema.json`. Checked by `render/validate_scope.py` (called automatically by `validate_estimate.py`).

## When to write it
- Mode A: after Section 8 triage, before Section 10 sizing. Fill it from the 5.1 requirement list, the 8.2 quantified-details table and the Top-5 answers.
- Modes D/E: load the latest `<Customer>_<Use_case>_scope_v<N>.json`, apply the change, save `v<N+1>`. Re-size only rows whose requirement or driver changed (incremental revision); "What Changed" lists the changed IDs.
- Save it in `outputs/` next to the workbook and embed the same object as `estimate.json.scope`. It contains no rates or other customers' data, but it is internal: do not attach it to customer emails.

## Fields
| Field | Meaning | Rule it feeds |
|---|---|---|
| `requirements[]` | `id` (R-number), `text` (verbatim), `class` Core / Guidance / Customer-owned / Partner-owned / Optional, optional `rows` (trace IDs delivering it) | SCOPE-CORE, SCOPE-OWNER |
| `drivers[]` | `id`, `name` (customer term), `tier` (key in `references/volume-tiers.yaml`), `count`, `unit`, `status` Evidenced / Inferred / Assumed / Conflict, optional `basis` hands-on/advisory, `rows`, `source`, `override_reason` | SCOPE-COUNT, SCOPE-TIER |
| `waves[]` | `id`, `name`, `trace` of its `*-WAVE` row, `go_live_week` | SCOPE-WAVE |
| `duration_weeks` | stated programme duration (an input, rule 30c) | SCOPE-DUR, MATH-FLOOR |
| `decisions[]` | Top-5 questions, answer, `default_used`, swing hours | audit trail |
| `premortem[]`, `challenge[]` | output of Section 8.7 | audit trail |

## Rules
- Every Core requirement maps to at least one row (its R-number in `trace`, or a trace listed in `rows`). A Core item you cannot size goes back to the user, not silently to Out of Scope.
- Customer-owned and partner-owned requirements carry **no FDE hours**; they appear in assumptions with owner and ready-by week. If Databricks reviews them, reclassify as Guidance.
- Every driver whose unit is in `references/volume-tiers.yaml` has a count. Unknown → `count` = the Assumed default, `status: Assumed`, plus a `[Volumes]` assumption naming it.
- Rows linked to a counted driver carry at least 80% of the tier minimum (validator SCOPE-TIER). Below that, re-size or record `override_reason` with the driver (template reuse, partner builds the long tail, …).
- Record row provenance in `rows[].sizing` = `{basis, factor, tier, count}`; apply exactly one advisory method per row (ADV-DOUBLE).
- `references/volume-tiers.yaml` is the machine copy of `references/hour-heuristics.md` §1b/§1c; `tests/test_validate_scope.py` fails if they drift.

## Minimal example
```json
{"version": 1, "duration_weeks": 40,
 "requirements": [{"id": "R1", "text": "Ingest 153 SAP tables via CDC", "class": "Core", "rows": ["DE-INGEST"]},
                  {"id": "R7", "text": "Network and PrivateLink", "class": "Customer-owned"}],
 "drivers": [{"id": "D1", "name": "SAP tables", "tier": "cdc_tables", "count": 153, "unit": "tables", "status": "Evidenced", "source": "RFP §2.1"}],
 "waves": [{"id": "W1", "name": "Wind", "trace": "DE-WAVE-1"}, {"id": "W2", "name": "Solar", "trace": "DE-WAVE-2"}]}
```
