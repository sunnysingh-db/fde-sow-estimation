# Benchmarks — how to use and extend

Anonymised past engagements used for the calibration check (SKILL.md 10.6). **No customer names, fees or deal values in the batch files.** The ENG-ID → customer/source mapping is in `benchmarks/mapping-internal.md` (internal only; never copied into customer-facing artefacts).

## Fields
`id`, `archetype` (A1–A6), `domain` (pack keys: GENIE, AGENT, MLOPS, DSPORT, DE, PLAT, OPT, APPS, MIG, FOUND), `workstreams` (optional, v3.2: number of Estimation workstreams; the validator falls back to the number of domains), `units` (what was repeated, with counts), `fde_hours`, `other_delivery_hours` (non-FDE Databricks delivery roles, optional), `pm_hours`, `weeks`, `pace` (FDE h/week = fde_hours ÷ weeks; null for multi-role teams), `source_type` (`scoping-sheet` = first/near-final estimate; `signed-sow` = contracted; `actuals` = hours used, from a closure/engagement report), `period` (half-year), `notes`.

Current batches: `2026-12-seed.yaml` (ENG-01…13: Genie, GenAI agents, MLOps, assessments, DS porting) and `2026-12-migration-optimisation.yaml` (ENG-14…19: migrations from 32 h advisory MVPs to multi-role cross-cloud programmes; optimisation; two rows with actuals).

## Using them
1. Filter by archetype; then domain; then similar units.
2. Prefer `actuals` > `signed-sow` > `scoping-sheet`. **Quality (v3.3):** `source_type` is the quality flag — `actuals` = delivery evidence, `signed-sow` = commercial commitment, `scoping-sheet` = first draft. They answer different questions: a signed SOW shows what was sold, actuals show what delivery took. Never treat a scoping sheet as delivery evidence; when every comparable is a scoping sheet, the validator reports `CAL-QUALITY` (WARNING) and the band is indicative only.
3. In SQL, compute low / median / high FDE hours (and per-unit hours where units match) for the 3–5 nearest rows; report where the estimate falls.
4. Outside ±30% of the median → stop and explain or re-size.

## Adding a benchmark
- New file per batch: `benchmarks/<yyyy-mm>-<initials>.yaml`, so co-editors never edit the same file.
- Next free ID = highest existing ENG number + 1 (check all batch files).
- Add the mapping row to the private sheet; never put the customer name here.
- When an engagement closes, add an `actuals` row with the same ID suffix (e.g. `ENG-12A`).

## Coverage gaps (to fill)
A4 migration with signed hours, A5 retainers, **A6 programme advisory (≥ 3 workstreams, ≥ 12 weeks) — none yet; add the first signed one with `workstreams` and `weeks` set**, DE builds, APPS/Lakebase builds, and any `actuals` rows. Step 4 applies only to scale-matched comparables (same archetype, ≥ half the workstreams and weeks); with fewer than 3, explain the basis instead of re-sizing toward smaller engagements.
