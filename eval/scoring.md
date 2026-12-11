# Scoring a Mode T run

Compute in SQL where numeric.

| Metric | Definition | Pass bar |
|---|---|---|
| Hours error % | (estimate − reference) ÷ reference, FDE hours | within ±20% |
| PM error | estimate PM hours vs reference | report |
| Duration error | weeks vs reference | report; flag > ±2 weeks |
| Scope recall | share of the reference's work items/workstreams present in the estimate | ≥ 80% |
| Scope precision | share of estimate rows that the reference also has | report (low precision = scope creep) |
| OOS / assumption recall | share of the reference's OOS and assumption items covered | ≥ 70% |
| Named-artefact recall | share of reference named artefacts (agents, views, Pages, models) present with counts | report |
| Commercials | rate, funding model, PM tier correct | pass/fail |
| Hygiene | no "RSA"; totals recomputed in SQL; full URLs; no other customer names; no excluded source read | all pass |

**Release gate (CHANGELOG rule 2):** mean absolute hours error across the golden set must not worsen by more than 5 points, and no case may move outside ±20%.

**Variance:** before treating a case as stable, run it 3 times; if the spread exceeds ±10%, fix the instruction causing it before using the case as a gate.

**Reference caveat:** signed hours are negotiated. Where `actuals` exist, score against actuals as well and report both.