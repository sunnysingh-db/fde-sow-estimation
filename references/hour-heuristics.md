# Hour Heuristics (FDE hours, 1 FDE)

Baselines only. Override with reference-engagement evidence and cite it. Always compute totals in SQL. Never label hours as "RSA".

**Code migration is not sized here.** Conversion, review, unit testing, data validation, pilot, orchestration rebuild and Beta contingency hours for legacy code or ETL migration come from the bundled migration method in `migration/` (SKILL.md Section 17). Beta contingency is added into the single Buffer row. Don't add the generic "Orchestration" or "Data quality monitoring" rows below for the same migrated objects. That would count them twice.

## 1. Baseline table

| Activity | Low | Recommended | High |
|---|---|---|---|
| Kickoff + discovery workshops (3) | 6 | 8 | 12 |
| Architecture design (end to end) | 8 | 12 | 16 |
| Data model / canonical schema | 4 | 8 | 12 |
| Success metrics | 2 | 4 | 6 |
| Pre-flight readiness check | 4 | 6 | 8 |
| Workspace provisioning (FOUND-WS): first / each further workspace | 12 / 4 | 16 / 6 | 24 / 8 |
| Network: VPC/VNet injection + PrivateLink (per cloud account) | 8 | 12 | 20 |
| IdP SSO + SCIM + groups model | 4 | 6 | 8 |
| Unity Catalog setup (FOUND-UC): metastore + catalog/schema design per env | 8 | 12 | 16 |
| Storage credentials + external locations (per 5) | 2 | 4 | 6 |
| Grants model + system tables / audit enablement | 4 | 6 | 8 |
| Terraform / Asset Bundles platform baseline (FOUND-IAC) | 12 | 16 | 24 |
| HMS → UC (FOUND-HMS): UCX assessment / per 100 tables migrated | 6 / 8 | 8 / 12 | 12 / 20 |
| Business glossary workshop | 4 | 6 | 8 |
| Source inventory and complexity tiering (per 30 sources) | 2 | 4 | 6 |
| Metadata-driven source registry | 6 | 8 | 12 |
| Complex extractor (login, JavaScript, MFA): first / subsequent | 12 / 4 | 14 / 6–12 | 20 / 12 |
| Medium extractor (static HTML, tables, PDFs) | 3 | 4 | 6 |
| Simple extractor (RSS, simple page, download) | 1.5 | 2 | 3 |
| REST API source | 4 | 6–12 | 16 |
| Near-real-time polling feed | 6 | 10 | 14 |
| Email (Graph) ingestion | 8 | 12 | 16 |
| Lakeflow Connect source | 4 | 6 | 10 |
| Manual upload path | 4 | 6 | 8 |
| Structured history backfill (multi-layout) | 8 | 14–16 | 24 |
| PDF history extraction | 6 | 10 | 14 |
| History reconciliation | 4 | 6 | 10 |
| Drift detection (per 30 sources) | 6 | 10 | 14 |
| Extractor regression harness | 4 | 6 | 8 |
| Freshness SLA + alerts | 4 | 6 | 8 |
| Declarative pipelines + dedup + expectations | 8 | 12–14 | 16 |
| Orchestration | 6 | 8 | 12 |
| Hybrid document routing | 10 | 16 | 20 |
| Field extraction schema + validation | 8 | 10 | 14 |
| Classification taxonomy (with holdout sets) | 8 | 12 | 16 |
| Streaming per-item classification | 4 | 6 | 10 |
| Categories as configuration + confidence bands | 6 | 8 | 12 |
| Entity resolution | 6 | 8 | 12 |
| Vector Search dedup / retrieval index | 6 | 10 | 14 |
| Metric view (per view, incl. test) | 2 | 4 | 6 |
| `ai_forecast` baseline (per grain) | 4 | 6–8 | 10 |
| Custom forecast model (one grain / three grains) | 12 / 18 | 16 / 24 | 32 / 36 |
| Back-testing (per grain) | 3 | 4 | 6 |
| What-if / calculator UC function | 6 | 10–12 | 16 |
| Genie agent: first / subsequent | 12 / 6 | 16 / 8–12 | 24 / 16 |
| Genie Ontology (per ~20 tables) | 6 | 8 | 12 |
| Knowledge Assistant | 8 | 12 | 16 |
| UC function tools (per 2) | 4 | 6 | 8 |
| Managed MCP exposure | 4 | 8 | 10 |
| Orchestrator agent (Supervisor / custom) | 16 / 24 | 24 / 32 | 40 / 44 |
| Alert agent (daily / real-time) | 12 / 16 | 16 / 20 | 24 / 28 |
| Lakebase serving (schema + synced tables + incremental feed) | 20 | 28–36 | 44 |
| Lakebase memory | 6 | 8–12 | 16 |
| Databricks App with live views | 16 | 24–32 | 40 |
| Human review queue | 6 | 8 | 12 |
| AI/BI dashboard | 6 | 10 | 16 |
| Email notifications | 8 | 12 | 16 |
| AI Gateway | 8 | 10–16 | 24 |
| ABAC policies | 4 | 8–10 | 12 |
| Data quality monitoring | 6 | 10 | 14 |
| Cost observability | 4 | 6 | 8 |
| Security review | 4 | 6 | 8 |
| MLflow tracing + evaluation | 8 | 12–16 | 20 |
| Benchmark suite (per agent, 30+ questions) | 4 | 6–8 | 12 |
| CI/CD (Automation Bundles) | 12 | 16–24 | 32 |
| UAT (per week) | 4 | 6–8 | 12 |
| KT session (incl. prep) | 2 | 3–4 | 6 |
| Documentation (per major document) | 4 | 4–6 | 8 |
| Hypercare (per week) | 4 | 8 | 12 |

## 2. Scaling rules

- **Decreasing effort:** first instance full; then about 85% → 60% → 45% → 30% of the first.
- **Tiering:** more than 8 repeated items → complex / medium / simple tiers with their own rates.
- **Archetype first:** read `profiles/archetypes.md`; the archetype sets the factor, pace and mandatory rows. This table is the *hands-on* baseline.
- **Advisory delivery (A1/A2):** size FDE hours for design, review, guidance and certification rather than build; typically 40–60% of the hands-on baseline per activity. A1 topic reviews 2–10 h each; ≈5 h per sampled pipeline/model in code review.
- **Long tails:** beyond the decreasing curve, size remaining units as one capped "passive advisory" row (e.g. 50 h for 100+ models).
- **Concurrency:** load tests at ≥3× expected peak.
- **Freshness:** real-time adds polling or streaming, streaming classification and alert latency work.
- **History depth:** >5 years or multiple layouts adds profiling, layout mapping and reconciliation.
- **Forecast grains:** each extra grain adds a baseline run and back-testing.
- **Buffer:** always 15% of sized FDE rows, single Buffer row (preview risk is handled by `ASM-PREVIEW` fallbacks, not a bigger buffer).
- **Pace:** weeks = (FDE rows + buffer) ÷ (archetype pace × FDE count). Never assume 40 h/week for A1/A2.
- **Calibrate:** after sizing, run the benchmark check (SKILL.md 10.6) against `benchmarks/`.

## 3. SQL pattern

```sql
-- Parameters: pace = FDE h/week from the archetype; fdes = FDE count; pm_pct or pm_hpw from setup
WITH p AS (SELECT 22 AS pace, 1 AS fdes, 0.15 AS pm_pct),
e(sec, item, trace, fde_hours) AS (VALUES
  ('01 Discovery & Architecture','Kickoff and workshops','A2-DISC',8),
  ('02 Agent build','Orchestration with tools','R3',10)
  -- ...
),
t AS (SELECT SUM(fde_hours) sized, ROUND(SUM(fde_hours)*0.15) buffer FROM e)
SELECT sec, SUM(fde_hours) hours FROM e GROUP BY sec
UNION ALL SELECT 'ZZ1 SUBTOTAL', sized FROM t
UNION ALL SELECT 'ZZ2 BUFFER 15%', buffer FROM t
UNION ALL SELECT 'ZZ3 FDE TOTAL', sized+buffer FROM t
UNION ALL SELECT 'ZZ4 PM', ROUND((sized+buffer)*pm_pct) FROM t, p
UNION ALL SELECT 'ZZ5 WEEKS', CEIL((sized+buffer)/(pace*fdes)) FROM t, p
ORDER BY sec
```

Calibration check (SKILL.md 10.6): put the 3–5 nearest benchmark rows in a second `VALUES` list and return `MIN`, `PERCENTILE(fde_hours, 0.5)`, `MAX` and `(estimate − median) / median`.

For revisions, add a row computing the delta versus the previous total. For SOWs, build the `VALUES` list from the Estimates workbook rows as read.

## 4. Scenarios (Good / Better / Best) and triage swings — one SQL pass

Tag each sized row with the scenarios it belongs to (`in_a`, `in_b`, `in_c`); B is the main estimate. Option C may change pace/FDE count instead of scope. `validate_estimate.py` (`SCEN-SUM`) re-derives the same numbers from the row tags in `estimate.json`.

```sql
WITH p AS (SELECT 40 AS pace, 1 AS fdes, 0.20 AS pm_pct, 0 AS beta_contingency, 162.5 AS fde_rate, 118.75 AS pm_rate),
e(sec, item, trace, fde_hours, in_a, in_b, in_c) AS (VALUES
  ('01 Discovery','KPI inventory','GENIE-DISC',16, true, true, true),
  ('02 Semantic','6 Pages + glossary','GENIE-PAGES',16, false, true, true)
  -- ...
),
s AS (
  SELECT 'A' sc, SUM(CASE WHEN in_a THEN fde_hours END) sized, 1 fde_mult FROM e UNION ALL
  SELECT 'B', SUM(CASE WHEN in_b THEN fde_hours END), 1 FROM e UNION ALL
  SELECT 'C', SUM(CASE WHEN in_c THEN fde_hours END), 2 FROM e          -- C: 2 FDEs (accelerated)
)
SELECT sc, sized, ROUND(sized*0.15) + beta_contingency AS buffer,
       sized + ROUND(sized*0.15) + beta_contingency AS fde_hours,
       ROUND((sized + ROUND(sized*0.15)) * pm_pct) AS pm_hours,
       CEIL((sized + ROUND(sized*0.15) + beta_contingency) / (pace * fdes * fde_mult)) AS weeks,
       (sized + ROUND(sized*0.15) + beta_contingency) * fde_rate + ROUND((sized + ROUND(sized*0.15)) * pm_pct) * pm_rate AS estimated_cost
FROM s, p ORDER BY sc
```

**Top-5 triage swings (SKILL.md Section 8):** one row per unresolved driver with the hours at its low and high answer, computed from pack rows × these baselines × the decreasing curve; rank by `high - low` and take the top 5 (always add scope mode and PM if unanswered).

```sql
WITH d(driver, default_answer, low_hours, high_hours) AS (VALUES
  ('Semantic layer delivery: hands-on vs advisory','hands-on', 36, 116),
  ('Environments: 1 / 2 / 3','1', 0, 30)
  -- ...
)
SELECT driver, default_answer, high_hours - low_hours AS swing FROM d ORDER BY swing DESC LIMIT 5
```