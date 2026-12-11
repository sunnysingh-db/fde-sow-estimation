# Golden set (regression cases for Mode T)

**Status (10 Dec 2026):** blind testing is complete for this release; the skill is in production. The five tested cases below are kept as **regression cases** — re-run one or more of them only when hour bands, archetypes, packs or SKILL.md Section 10 change (CHANGELOG rule 2). No new blind tests are required.

Case → customer mapping is in `benchmarks/mapping-internal.md` (internal only).

| Case | Archetype | Domain | Benchmark link | First-run result (pre-2.0) |
|---|---|---|---|---|
| GS-01 | A3 | GENIE | ENG-12 | +26% hours |
| GS-02 | A2 | AGENT | ENG-01 | +36% hours |
| GS-03 | A2 | AGENT / MLOPS | — | ~2× advisory hours |
| GS-04 | A3 | DSPORT | ENG-13 | −33% hours |
| GS-05 | A2 | PLAT / AGENT | — | blind-tested |

Future additions are optional: add a case only when a new archetype or pack is introduced.