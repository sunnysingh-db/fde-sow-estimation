# Domain packs

A pack applies when a requirement matches its trigger. For each applicable pack: include its **mandatory rows** (rule ID in the Estimation `Trace` column), size units with its **anatomy**, add its **interview prompts**, and check its **limitations**. Hours: hands-on baseline from `references/hour-heuristics.md`, then the archetype factor (A1/A2 advisory 40–60%). A mandatory row may be dropped only if marked customer-owned with a reason.

**Sizing rule for every pack (v3.2):** rows are a *structure*, not a size. "Minimum advisory rows" (MLOPS, GENIE, AGENT) say which rows must exist; each row's hours still come from its unit count via `references/hour-heuristics.md` §1b (tables, streams, formats, products, views, reports, jobs, models, agents, providers). Repeated waves get their own `*-WAVE` rows. A multi-month programme also gets the §1c duration rows (A6).

## GENIE — Genie agents, Genie Ontology, semantic layer
**Trigger:** natural-language analytics, Genie, "ask questions of data", ontology, metric views, Pages/glossary, semantic layer.

| Rule ID | Mandatory row | Anatomy / unit of work |
|---|---|---|
| `GENIE-DISC` | Discovery: KPI inventory from BI / Excel / MIS; persona workshops capturing 40+ real user questions | Named KPIs and personas |
| `GENIE-READY` | Pre-flight readiness: prod catalog, serverless SQL, Genie, Pages/Glossary previews, region | Checklist |
| `GENIE-MV` | Metric views: KPI-to-view mapping, relationships on the key entity, reconciliation against existing reports | Per view (2–6 h hands-on) |
| `GENIE-PAGES` | Pages / glossary built from the KPI inventory, each named after a customer term, each with an owner who signs it off | Per Page / entry |
| `GENIE-DOMAIN` | Domains: one per business function (not one domain with subdomains) | Per domain |
| `GENIE-AGENT` | Genie agent: persona, ≤5 assets, question taxonomy, guardrails, N SQL expressions, N example SQL, entity matching; second agent reuses the first's patterns | Agent 1 full; later agents on the decreasing curve |
| `GENIE-BENCH` | Benchmark gate: 30+ questions per agent, 40/20/20/10/10 mix (aggregation/trend/segmentation/comparison/top-N), up to 3 diagnose-and-fix cycles, accuracy target, SME sign-off | Per agent |
| `GENIE-KT` | KT and ontology governance playbook | Sessions |

**Minimum advisory rows (A1/A2, SKILL.md rule 1.27) — own workstream "Genie agents", FDE profile: Genie/semantic:** (1) Genie readiness & semantic mapping (`GENIE-READY`, `GENIE-DISC`, `GENIE-MV`) → space design per agent, KPI-to-metric-view map, question taxonomy; (2) Agent build pattern (`GENIE-AGENT`) → agent 1 full, rest on the curve, instructions/SQL expressions/example SQL reviewed; (3) Benchmark & governance (`GENIE-BENCH`, `GENIE-KT`) → 30+ questions per agent, fix cycles, accuracy sign-off, governance playbook.

**Interview prompts:** named KPIs and their owners; personas and 20–30 real questions; number of agents and which functions; prod catalog availability date; who certifies definitions; Preview eligibility (Pages, inferred snippets).
**Limitations to check:** Pages/Glossary/ontology preview status and region; inferred snippets eligibility; Genie table limits per space; metric-view feature status.
**Typical OOS:** more than N agents; write-back / workflow / Lakebase; MDM or identity changes; production promotion.

## AGENT — GenAI agents (custom / Agent Bricks / Supervisor / RAG)
**Trigger:** agent, assistant, chatbot, copilot, RAG, multi-agent, text-to-SQL, Knowledge Assistant.

| Rule ID | Mandatory row |
|---|---|
| `AGENT-DISC` | Discovery, architecture and framework choice (LLM, agent framework), success metrics |
| `AGENT-DATA` | Intent / evaluation data set with ground truth |
| `AGENT-SEM` | Semantic layer / tools the agent depends on (in scope at least as guidance) |
| `AGENT-BUILD` | Orchestration with tools; prompting per node incl. intent classification and text-to-SQL |
| `AGENT-MEM` | Memory (session context; Lakebase only if the pack trigger in SKILL.md 1.10 applies) |
| `AGENT-EVAL` | MLflow evaluation, LLM judges / custom scorers, iteration cycles |
| `AGENT-TRACE` | Tracing and production monitoring |
| `AGENT-DEPLOY` | Deployment as an endpoint; environment onboarding |
| `AGENT-CICD` | CI/CD / LLMOps (A3 mandatory; A2 guidance) |
| `AGENT-DOC` | Architecture and best-practice documentation |
| `AGENT-GW` | AI Gateway / model provider services: external and on-prem (OpenAI-compatible) providers, rate limits, budgets, kill switch, usage tracking, payload logging, region residency |
| `AGENT-TOOLS` | Tool and MCP server registration (UC functions, managed/custom MCP), permissions, credential vending |

**Minimum advisory rows (A1/A2, SKILL.md rule 1.27) — own workstream "GenAI agents & LLM platform", FDE profile: GenAI:** (1) AI Gateway & model providers (`AGENT-GW`); (2) Agent build, tools & MCP (`AGENT-BUILD`, `AGENT-TOOLS`, `AGENT-SEM`); (3) Evaluation, tracing & guardrails (`AGENT-EVAL`, `AGENT-TRACE`). Genie agents belong to the GENIE workstream, not here.

**Interview prompts:** number of agents/tools; channels (App, Teams, API); model policy; evaluation set ownership; latency and cost targets; fine-tuning needed (→ Conditional row).
**Limitations:** model availability in region, Agent Bricks / Supervisor preview status, AI Gateway limits, serving quotas.
**Typical OOS:** front-end beyond Databricks Apps, LLMOps beyond overview (A2), other product lines.

## MLOPS — classical ML lifecycle
**Trigger:** models, MLOps, feature store, model serving, monitoring, retraining.

| Rule ID | Mandatory row |
|---|---|
| `MLOPS-TPL` | MLOps template overview and target architecture |
| `MLOPS-FE` | Feature engineering / Feature Store registration (EDA itself is customer-owned unless stated) |
| `MLOPS-TRAIN` | Training, logging, registry in UC, champion/challenger |
| `MLOPS-DEPLOY` | Batch / real-time serving and promotion Dev → Test → Prod |
| `MLOPS-MON` | Monitoring dashboard (drift, performance), retraining trigger |
| `MLOPS-CICD` | CI/CD with Asset Bundles and Git across environments |
| `MLOPS-DOC` | Best-practice guide |

**Anatomy:** model 1 full, later models on the decreasing curve; long tails as one passive-advisory row.
**Minimum advisory rows (A1/A2, SKILL.md rule 1.27) — own workstream "Machine learning", FDE profile: ML:** (1) Features & data readiness (`MLOPS-FE`) → feature tables, labels/ground truth; (2) Model build & evaluation (`MLOPS-TRAIN`) — one row per materially different model family (e.g. forecasting vs failure prediction); (3) Deployment, monitoring & MLOps (`MLOPS-DEPLOY`, `MLOPS-MON`, `MLOPS-CICD`). Two model families may share row 3.
**Interview prompts:** number of models and complexity; environments (Dev/Test/Prod) and who owns infra; real-time vs batch; frameworks (TensorFlow, Ray, XGBoost, solvers) and runtime support.
**Limitations:** ML Runtime framework support changes, serverless GPU availability, online tables / feature serving status.
**Typical OOS:** feature engineering/EDA, model accuracy commitments, front-end integration, DBR upgrades.

## DSPORT — porting existing data-science workloads (build)
**Trigger:** "move our notebooks/models/solvers to Databricks", POC of existing DS code.
**Mandatory rows per use case:** `DSPORT-DISC` discovery → `DSPORT-PORT` port → `DSPORT-PARITY` parity vs current output on named historical scenarios → `DSPORT-SCALE` scale/performance → `DSPORT-MLOPS` → `DSPORT-UAT` UAT and handover → `DSPORT-SUPPORT` post-launch support.
**Interview prompts:** infra ownership and environments (largest hour driver); licences (e.g. solvers) and GPU needs; parity tolerance.

## DE — data engineering / lakehouse build
**Trigger:** ingestion, pipelines, medallion, streaming, Lakeflow, CDC.
**Mandatory rows:** `DE-SRC` source inventory and tiering; `DE-INGEST` ingestion per source tier (sized from `hour-heuristics` §1b by tables, streams and formats); `DE-WAVE` one row per technology / business-line / site wave (canonical model per distinct source layout, KPI parity, wave gate) with the decreasing curve across waves (v3.2); `DE-VAL-HIST` historical backfill validation and `DE-VAL-INCR` incremental-load validation as two separate rows whenever history is backfilled; `DE-PIPE` declarative pipelines with expectations; `DE-ORCH` orchestration; `DE-DQ` data-quality monitoring; `DE-FRESH` freshness SLA and alerts (when real-time); `DE-CICD` CI/CD (A3).
**Limitations:** Lakeflow Connect connector status, Zerobus/streaming preview, region availability.

## FOUND — platform foundation (workspace and Unity Catalog setup)
**Trigger:** SKILL.md 5.5 readiness check finds `meta.platform_ready.workspace` or `.unity_catalog` = `false` (new to Databricks, POC-only workspace, new cloud/region, new business unit), or a legacy Hive metastore. Sequence these rows **first**; every other workstream depends on them. A1/A2 → advisory review of the customer's setup (≈40–60% of hands-on); A3/A4 → hands-on.

| Rule ID | Mandatory row | Anatomy / unit of work |
|---|---|---|
| `FOUND-WS` | Account & workspace provisioning: workspaces per environment, VPC/VNet injection, PrivateLink / IP access lists, IdP SSO + SCIM, compute and serverless policies, budget policies | Workspace 1 full; further workspaces on the curve (`hour-heuristics` §1) |
| `FOUND-UC` | Unity Catalog setup: metastore assignment, catalog/schema design per environment, storage credentials, external locations, groups & grants model, system tables, audit/lineage enablement | 1 metastore; catalogs per env; credentials/locations per 5 |
| `FOUND-IAC` | Terraform / Asset Bundles baseline so environments are repeatable (A3 mandatory when ≥2 environments or regulated; A2 guidance) | Per environment set |
| `FOUND-HMS` | HMS → UC upgrade: UCX assessment, table/view/grant migration, DBFS mount replacement, job repointing | Assessment + per 100 tables |

**Interview prompts:** do workspaces exist per environment, in which cloud/region? Is UC enabled and the metastore assigned? Who owns cloud networking and IdP? Any `hive_metastore` tables or DBFS mounts in use? Terraform in use? Security review gates?
**Limitations to check:** region availability of serverless, PrivateLink and UC features; account-level admin access for the FDE; cloud quota lead times.
**Typical OOS:** cloud landing-zone build outside Databricks, IdP configuration in the customer's identity platform, network appliances/firewalls, ongoing platform administration.

## PLAT — platform assessment / Well-Architected / governance / UC
**Trigger:** WAF, architecture review, optimisation, cost, UC migration, governance, security review.
**Mandatory rows:** `PLAT-DISC` discovery and architecture map; one row per pillar reviewed (sized by sample: pipelines, jobs, workspaces); `PLAT-GAP` gap assessment and recommendations report; `PLAT-READOUT` readout.
**Anatomy:** ≈5 h per sampled pipeline/notebook in code review; 10 h per pillar architecture review; 5 h per governance topic.
**Typical OOS:** implementing the recommendations, network/infra changes.

## APPS — Databricks Apps, Lakebase, real-time serving
**Trigger:** app, UI, live view, approvals, watchlists, human review, millisecond reads (SKILL.md 1.10).
**Mandatory rows:** `APPS-UX` screens and auth (on-behalf-of); `APPS-LB` Lakebase schema + synced tables + incremental feed; `APPS-WRITE` transactional writes (if needed); `APPS-DEPLOY` deployment.
**Limitations:** Lakebase region availability and limits; Apps compute limits.

## MIG — legacy and cross-cloud migration
**Trigger:** see SKILL.md 17.1. Object-level hours come from `migration/` only.
**Advisory migrations (A4 advisory, customer converts):** size by named sample — ≈3 h per dashboard query incl. setup, ≈10–12 h per ETL job reviewed, plus strategy (deployment, code conversion, testing) and UAT reconciliation support. Typical 30–100 FDE hours.
**Cross-cloud / platform migrations (hands-on):** mandatory rows `MIG-PLAN` inventory and execution plan; `MIG-PLATFORM` account, network, external locations; `MIG-WS` workspace migration utility and runs; `MIG-CODE` code amendments and DBR upgrade; `MIG-UTIL` data copy, data validation (hash, shallow/deep) and stats utilities; `MIG-DATA` historical + incremental data migration support; `MIG-UC` HMS → UC refactoring; `MIG-JOBS` job migration and CI/CD; `MIG-ML` model registry sync; `MIG-HYPER` cutover, hypercare and extended support; `A3-GOV` governance with a RACI appendix when a cloud provider or partner shares delivery.
**Mandatory rows for EVERY migration — advisory or hands-on (SKILL.md rules 1.23–1.24).** Each is its own Estimation row; in partner/customer-led work the hours are the Databricks advisory share only, the conversion effort stays with the partner/customer.

| Rule ID | Mandatory row | Anatomy / unit of work (advisory → hands-on per `migration/`) |
|---|---|---|
| `MIG-INV` | Inventory & complexity grading with Genie Migrate Analyzer/Profiler (per source family) | 1 inventory per source; S/M/L/VH split; advisory ≈ 4–6 h per source |
| `MIG-GM` | Genie Migrate project setup + pilot/calibration sprint (10–20 objects) + re-baseline | Advisory ≈ 8–12 h per GA/Beta source; hands-on per `effort_model.md` §4 |
| `MIG-CODE` | Conversion review per source family (Genie Migrate-converted vs manual) | Named sample: up to 10 objects across S/M/L per family; ≈1 h per object reviewed + pattern guide |
| `MIG-JOBS` | Jobs & orchestration migration: scheduler definitions (EventBridge, Airflow, Control-M, cron, Lambda triggers…) → Lakeflow Jobs; dependency graph, retries, alerts, SLAs, Asset Bundle job definitions, parallel-run scheduling | Size by count: advisory ≈ 6 h base + 1 h per 10 jobs (job template + review of up to 10 jobs); hands-on 1 h (S) / 3 h (M/L) per job. Never a sentence inside another row |
| `MIG-VAL-HIST` | **Historical data validation** (one-time backfill/history): reconciliation framework (row counts, partition/day aggregates, key hashes, column profiles), tolerance per table class, exceptions log, sign-off per domain | Advisory ≈ 8 h framework + 0.5 h per sampled table (sample ≥10); hands-on per V in `effort_model.md` |
| `MIG-VAL-INCR` | **Incremental data validation** (ongoing loads / CDC / dual-run): daily old-vs-new comparison, late/duplicate/missing-record checks, CDC lag, freshness SLA, KPI parity during ≥2-week dual-run per wave | Advisory ≈ 6 h design + 2 h per wave reviewed |
| `MIG-CUTOVER` | Cutover readiness, rollback plan, decommission checklist per legacy component (warehouse, functions, schedulers, databases) | Advisory ≈ 2 h per component family |

**Interview prompts (add):** job/schedule count and trigger types; dual-run length; validation tolerance by table class; who signs off history vs incremental; decommission dates.

**Typical OOS:** production deployment and execution, business-logic changes, data cleansing, third-party scheduler development, performance tuning beyond jobs missing their baseline, post-cutover workspace migrations.

## OPT — platform cost / performance optimisation
**Trigger:** cost above burn rate, "optimise top N jobs", procurement cost challenge, serverless spend.
**Mandatory rows:** `OPT-BASE` agreed baseline window and metrics (exclude event/sale peaks); `OPT-PROFILE` spend-mix profiling (serverless vs classic first); `OPT-JOBS` per-job pipeline (DBR upgrade → OPTIMIZE → right-size → Spark tuning), validated against unchanged output; `OPT-GUARD` guardrails (cluster/serverless policies, budget alerts, service-principal ownership); `OPT-ROI` savings report gross and net of discounts; `OPT-RUNBOOK` runbook and tracker handover.
**Anatomy:** advisory ≈ 12–25 h per sampled job/pipeline; hands-on ≈ 25–30 delivery hours per job.
**Lessons:** prototype guardrails in production even in advisory scope; never share optimisation staff with a parallel migration track.
