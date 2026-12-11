# Deliverable pattern library (SKILL.md rule 1.26)

Every Estimation row's **Deliverables** cell = `count × artefact` + `named scope / volume` + `acceptance or exit criterion`. Never write "review", "guidance", "support" or "best practices" on their own.

| Row type | Quantitative pattern |
|---|---|
| Discovery | 1 discovery report covering [N] work packages; 1 source inventory ([N] systems, [N] tables/streams); 1 report migration map ([N] dashboards/reports); 1 KPI register draft ([N] KPIs); exit: customer sign-off of scope baseline |
| Architecture | 1 validated target architecture document ([N] layers, [N] design decisions with alternatives); 1 feature readiness checklist ([N] features × region); exit: architecture sign-off |
| Governance / platform | 1 UC design ([N] catalogs, [N] schemas, [N] row-filter/mask policies); 1 CI/CD pattern ([N] environments); [N] review findings logged with severity; exit: findings closed or accepted |
| Framework / pipelines | 1 framework design review ([N] control tables); code review of [N] named pipelines with findings report; exit: P1 findings closed |
| Real-time / serving | 1 serving design ([tables], retention); 1 load-test plan and result review at [N]× peak; exit: latency ≤ [target] at p95 |
| Vertical / domain | 1 reference pattern per domain; [N] Gold products reviewed out of [total]; [N] KPIs parity-tested; 1 go-live gate checklist; exit: gate passed |
| Metric views / semantic | Standards for [N] metric views; certification of [N] sample views; exit: [N] views certified |
| ML – features & data readiness | [N] feature tables reviewed (named); 1 label/ground-truth readiness assessment per model; exit: training set signed off |
| ML – model (per model) | 1 model design + back-test review per grain ([N] grains); UC registry + champion/challenger pattern; 1 batch/real-time scoring review; exit: model in production with [metric] ≥ [target] |
| ML – monitoring & MLOps | 1 monitoring design ([N] drift/performance metrics, inference tables); 1 retraining trigger; 1 CI/CD promotion review ([N] environments) |
| Genie – readiness & semantic mapping | [N] Genie space designs; KPI-to-metric-view map ([N] KPIs); question taxonomy ([N] questions per agent) |
| Genie – agent build | Agent 1 full review + [N] further agents on the curve (named); [N] SQL expressions / example SQL reviewed per agent |
| Genie – benchmark & governance | Benchmark of [30+] questions × [N] agents; ≤3 fix cycles; accuracy ≥ [target] signed off by owner; 1 governance playbook |
| GenAI – AI Gateway & model providers | [N] providers (named, e.g. on-prem GPU models) registered; rate limits, budgets, kill switch, usage tracking, payload logging configured and reviewed; exit: [N] providers live in [region] |
| GenAI – tools & MCP | [N] UC function tools and [N] MCP servers registered with permissions; credential vending pattern; exit: tool-call audit verified |
| GenAI – evaluation & observability | 1 eval set per agent ([N] cases); [N] LLM judges/scorers; tracing + alerting design; exit: eval pass rate ≥ [target] |
| Migration – inventory & pilot | 1 inventory per source ([N] objects, S/M/L/VH); 1 pilot report on [10–20] objects; 1 re-baselined estimate |
| Migration – code | Review of [N] converted objects per source family; 1 conversion pattern guide ([N] patterns) |
| Migration – jobs | 1 Lakeflow Jobs template ([retries, alerts, SLAs]); job mapping for [N] schedules/pipelines; review of [N] jobs; exit: dependency graph validated |
| Validation – historical | 1 reconciliation framework design ([N] check types); review of [N] named tables; 1 sign-off report per domain ([N]) |
| Validation – incremental | 1 dual-run plan per wave ([N] waves, ≥[2] weeks each); daily comparison dashboard spec; [N] wave exit reviews |
| Cutover | 1 cutover/rollback runbook review per component family ([N]); 1 decommission checklist ([N] components) |
| ML | 1 MLOps template; [N] model reviews (named); 1 monitoring design ([N] metrics); exit: model 1 in production with monitoring |
| Agents / Genie | [N] agent designs reviewed; benchmark of [30+] questions per agent for [N] agents; exit: accuracy ≥ [target] on benchmark |
| Gates / operations | [N] gate checklists (named gates); 1 observability/cost review ([N] dashboards, alerts) |
| KT / documentation | 1 best-practice document ([N] chapters); [N] KT sessions × [N] h; recordings and runbook review |