# Scoping Doc Template (Markdown → .docx via render/build_scoping_docx.py)

Title (H1): `<Customer> – <Use case> – FDE Scoping v<N>`; file `<Customer>_<Use_case>_FDE_Scoping_v<N>.docx`
First line: "📊 Estimates workbook: <Estimates .xlsx file name>"

**Scenario Comparison** (only when `estimate.json` has `scenarios`): place right after the Efforts summary as a Markdown table, then state which option the workbook carries (B unless the user chose otherwise).

| Option | Label | Scope | FDE hours | PM hours | Weeks | Estimated cost | Key trade-offs |
|---|---|---|---|---|---|---|---|
| A | Guardrailed MVP | Core R-numbers only; deferred: [items] | [h] | [h] | [w] | [USD] | [trade-off] |
| B | Recommended baseline | [scope] | [h] | [h] | [w] | [USD] | [trade-off] |
| C | Full / accelerated | [scope or FDE count] | [h] | [h] | [w] | [USD] | [trade-off] |

**Strawman & triage record** (Section 3 when the triage was used): the Top-5 questions, the answer or accepted default for each, and its hour impact.

**Platform readiness** (in Engagement Header): workspace(s) per environment and Unity Catalog status (ready / set up in scope under FOUND rows / customer-owned by Week N / unknown).

**Quantified details** (after Customer History & Context): the SKILL.md 8.2 table as confirmed — # | Item | Value | Unit | Source | Confidence (Evidenced / Inferred / Assumed / Conflict) | Confirmed by | Hour impact if wrong. Unconfirmed rows are repeated as assumptions.
Subtitle line: total FDE hours (low / likely / high), PM hours, derived weeks (range if pace assumed), archetype, scope mode.

Formatting: markdown headings (H1 title, H2 sections, H3 subsections); plain markdown tables and bullets; no slide or canvas components. Never use the term RSA — use FDE. Never name other customers; describe references by pattern and industry.

## Sections (in order — matches SKILL.md 12.1)

### 1. What Changed from v<N-1> (v2 onward)
| Input / decision | Previous assumption | Impact on scope and hours |

### 2. Engagement Header
| Item | Detail |
Rows: Customer · Industry · Archetype (A1–A5) and domain packs · Scope mode (exhaustive / fit-to-ask) · Duration (derived: hours ÷ (pace × FDE count)) · Pace (h/week) · FDE count · PM (none / partial / full, tier) · Delivery (remote / on-site) · Funding · Platform (cloud, region) · Users · Requested by.
Then a 2–3 sentence summary in domain language.

### 3. Assumed blocking answers (only when the interview was skipped)
| Blocking question | Assumed answer | Hours it could move |
Then the 5+ open questions ranked by hour impact and a short risk register.

### 4. Customer History & Context
| Business unit | Engagement | Key delivery | Relevance |
Then 2–4 bullets: maturity, sensitivities, stakeholders. Prior same-customer hours appear only as a comparison.

### 5. Reference Engagements & Reusable Patterns
| Reference (pattern, industry) | Pattern reused | Lesson applied |

### 6. Target Solution Architecture (as approved)
Numbered layers with concrete counts (named items) and data paths, plus key design decisions with alternatives considered.

#### Migration coverage & approach (only when migration is in scope)
| Source (version) | Target | Treatment (accelerator-assisted / accelerator-assisted, Beta with manual fallback / manual) | Objects (S / M / L / VH) | Converted by (Databricks / partner / customer) |
Then 2–4 bullets: pilot / calibration sprint placement and re-baseline point, data-validation approach, orchestration rebuild, cutover.
Customer-safe only (SKILL.md 17.3): no conversion, accuracy or automation percentages, no benchmark numbers, no savings versus manual, no other customers' names, no Devin or internal-only accelerators.

### 7. Delivery Approach (as approved)
Advisory vs hands-on per workstream, FDE count and pace, workstreams and sequence, milestones, FDE vs customer responsibilities, governance cadence, dependencies.

### 8. Requirement → Databricks Feature Mapping
| R# | Requirement | Class (Core / Guidance / Customer-owned / Optional) | Databricks capability | Status (Stated / Recommended / Next phase) |

### 9. Platform Feature Limitations
| Feature | GA / Preview / Beta | Known limitation (date) | Impact | Mitigation / fallback | Source |

### 10. Efforts Summary
| Workstream | Trace (R# / rule ID) | FDE Hours | (v2+: Previous | Change) |
One row per Estimation workstream, plus the single Buffer row (15%), PM and Total. The Estimation tab in the Sheet is the system of record.

### 11. Conditional rows and Recommended next phase
| Item | Trigger / reason | Indicative FDE hours | Inside total? |

### 12. Indicative Plan (≈<derived> weeks)
| Weeks | Workstream | Exit milestone |
Summarised from the Sheet's Gantt Chart tab.

### 13. Deliverables
Bullets, ≤15 words, one artefact each, with named counts.

### 14. Assumptions
#### Technical (bullets ≤15 words; every sizing driver)
#### Engagement (bullets ≤15 words)
From `clauses/assumptions.md`, slots filled.
#### Migration (only when migration is in scope)
Use the bold customer-safe assumptions from `migration/reference/guardrails.md` word for word (may exceed 15 words).

### 15. Out of Scope
Bullets ≤15 words with boundaries, from `clauses/out-of-scope.md`. Always include product fixes for listed limitations (workarounds only).

### 16. Key Risks & Mitigations
| Risk | Impact | Mitigation |

### 17. Estimation basis (internal appendix — remove before sharing externally)
- Archetype and packs, with the evidence that selected them
- Benchmark IDs used, their low / median / high, and where this estimate falls
- Clause IDs selected and why; each assumption labelled evidenced or inferred
- Sources read / unread; connector status; skill version (from `CHANGELOG.md`)