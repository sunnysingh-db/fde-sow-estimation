# Feedback loop: estimate ledger, estimate-at-completion, close-out (v3.7)

Purpose: learn how long work actually takes without pretending the evidence is finer than it is. Owner: skill owner (`CHANGELOG.md`). Starting rules to pilot; none of the thresholds are empirically validated yet.

## 1. Principles
1. **Keep the layers apart.** `technical` (sized work) → `risk` (buffer) → `floor` (commercial minimum uplift) → `negotiated`. Rows carry `rows[].layer` (default: Buffer = risk, all else = technical). Calibration compares actuals with the technical + risk layers only; floors and negotiation describe how we sell, not how long work takes ⚙ `EST-LAYER`.
2. **Evidence at its own grain.** Salesforce logs time per engagement, so it calibrates engagement totals and the FDE/PM split, never per-driver rates. **Never** allocate engagement actuals to workstreams in proportion to the estimate (that feeds the estimate back as evidence) ⚙ `ledger.py check_closeout`.
3. **Grade every source** (`config/estimation-policy.json` `evidence_grades`): A verified time entries; A-W workstream-coded entries; B delivery-manager reconciliation; C FDE recollection; D Jira / git / calendar / artefacts (scope and complexity only, never hours); E signed SOW hours (commercial reference only, never "actuals") ⚙ `EST-EVID`.
4. **Scope change before statistics.** An overrun with doubled scope is not an estimation error. Record scope change and its rough size at EAC and close-out.
5. **LLM as challenger, not oracle.** A second model may critique assumptions, exclusions and missing work; it never supplies hours.

## 2. Records
| Record | When | Produced by | Fields |
|---|---|---|---|
| Estimate ledger | each stage: `estimated`, `approved` (sizing review), `offered`, `signed` | `render/ledger.py estimate.json --stage <s>` | engagement_key (hash, no customer name), salesforce_project_id, revision, snapshot hash, archetype, packs, region, funding, weeks, hours per layer × role, overrides, unconfirmed assumptions |
| Overrides | every non-rule adjustment | `estimate.json.overrides[]` | target, before, after, reason_code (policy list), rationale, by, reviewed_by ⚙ `EST-OVR` |
| Estimate-at-completion (EAC) | at each milestone or every 4 weeks | close-out schema, `record_type: eac` | hours spent + forecast to complete, scope change, grade |
| Close-out (2 minutes) | engagement end | `render/closeout.schema.json`, `record_type: closeout` | final FDE h, PM h, scope completed?, scope change + rough size, main variance reason, ≤ 2 misestimated activities, grade |

Close-out questions (ask exactly these, one message): 1 final FDE hours and PM hours (from Salesforce if available → grade A, else B or C); 2 was the agreed scope delivered (yes / substantially / partial / no)?; 3 did scope change, and roughly by how many FDE hours?; 4 the main reason actual differs from estimate (enum); 5 up to two activities that were clearly under- or over-estimated.

## 3. Storage (shared Unity Catalog)
Tables (created 2026-12-20 in the skill's own schema, append-only; `account users` have SELECT + MODIFY): `feedback.ledger_table` = `sunny_uc.skills.estimate_ledger` (columns = `ledger.py` record keys) and `feedback.actuals_table` = `sunny_uc.skills.engagement_actuals` (columns = `closeout.schema.json` properties; `misestimated_activities` stored as a JSON string). If the user cannot write to them or the key is `ask`, show the JSON line instead. Append with a DataFrame using the table's own schema (`spark.createDataFrame([record], schema=spark.table(<table>).schema).write.mode("append").saveAsTable(<table>)`) or parameterised SQL; never string-concatenate values into SQL. Customer names never go into these tables (engagement_key is a hash).

## 4. Actual hours source
Salesforce time data is **not connected** (no access; decided 2026-12-20). Actuals come from the close-out questions: grade B when the delivery manager reconciles against Salesforce or timesheets, grade C from FDE recollection. If Salesforce access is granted later, ingest through Lakeflow Connect (integration user + PS time-data owner's approval), keep the source grain, map by `salesforce_project_id` and record grade A.

## 5. Calibration policy (only after evidence exists)
- Start engagement-level: ratio = actual FDE h / (technical + risk FDE h), on comparable completed scope only (exclude `scope_change` ≠ none unless adjusted by `scope_change_hours`).
- Small samples: shrink towards 1.0 — adjusted log-ratio = n·mean / (n + 5). Report bias (median ratio), MdAPE, and how often actuals fell inside favourable–adverse.
- Minimums: < 5 comparable close-outs → descriptive only; ≥ 10 per archetype → archetype bias factor may be proposed via CHANGELOG (golden-set re-run); ≥ 20 with intervals that held → `meta.calibrated: true` and P50/P80 wording allowed. Per-driver recalibration needs grade A-W evidence and is deferred.
- The golden set (`eval/golden-set.md`) is a regression test, not a back-test; back-tests use close-outs.
