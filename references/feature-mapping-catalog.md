# Requirement → Databricks Capability Catalog

Use this to map each numbered requirement and to sweep every layer for recommended additions. Verify current status (GA / preview / region) in docs and Slack before committing.

## 1. Mapping catalog

| Requirement pattern | Databricks capability |
|---|---|
| Web or portal extraction, no API | Custom Python extractors on Lakeflow Jobs; metadata-driven source registry with For Each fan-out; secret scopes; raw files in UC Volumes; regression harness; drift detection |
| REST or API feeds | Lakeflow Jobs / Python data sources; Auto Loader for file drops |
| SaaS or database ingestion | Lakeflow Connect (Salesforce, SQL Server, SharePoint, Workday, etc.); CDC |
| High-frequency or event feeds | Structured Streaming; Zerobus / CDC |
| Email ingestion | Microsoft Graph API (Entra ID app) → UC Volume → document processing |
| Shared documents | Lakeflow Connect SharePoint connector; UC Volume drop zone |
| Licensed third-party data | Databricks Marketplace / Delta Sharing |
| Pipelines, dedup, quality rules | Lakeflow Declarative Pipelines + expectations; Delta MERGE with source priority |
| Document parsing | `ai_parse_document` |
| Field extraction | Agent Bricks Information Extraction / `ai_extract` |
| Classification and tagging | `ai_classify`; categories as configuration with confidence bands |
| Reasoning, summaries, impact | `ai_query` with Foundation Model APIs |
| Retrieval, dedup over text | Vector Search; Knowledge Assistant |
| Semantic layer and ontology | Genie Ontology: UC comments, Pages/glossary, domains, certification, tags; UC Metric Views |
| Talk to data | Genie agents (instructions, trusted assets, benchmarks); Genie Conversation API |
| Multi-agent orchestration | Agent Bricks / custom orchestrator; UC function tools; managed MCP (check Supervisor Agent limitations) |
| Forecasting | `ai_forecast` baseline; MLflow models; Feature Engineering in UC; batch scoring / Model Serving |
| What-if and calculators | UC SQL/Python functions exposed as agent tools |
| Real-time dashboards, unified live view, app state | Lakebase synced tables + App transactional tables + gated write-back |
| Agent memory and sessions | Lakebase |
| User interface | Databricks Apps (OBO auth); AI/BI Dashboards; embedded Genie |
| Alerts and notifications | Lakeflow Jobs / SQL alerts + email; alert agent |
| Evaluation and continuous learning | MLflow Tracing, LLM-judge scorers, evaluation datasets from human-review edits |
| AI governance | AI Gateway (limits, usage logging, guardrails, budgets) |
| Data governance | UC grants, tags, ABAC (row filters, column masks), group ownership |
| Data reliability | Data quality monitoring (anomaly detection + profiling) |
| Cost visibility | System-table cost dashboards, budget alerts |
| CI/CD | Declarative Automation Bundles + GitHub Actions / Azure DevOps |
| ML lifecycle | MLflow, UC model registry, champion/challenger, monitoring |
| Security | Secrets, egress allow-lists, service-principal runs, private connectivity |
| Legacy warehouse, ETL or code migration (SQL Server, Synapse, Teradata, Oracle, Snowflake, Redshift, BigQuery, Informatica PowerCenter, SSIS, Alteryx, DataStage, BTEQ, dbt, schedulers) | Genie Migrate (Profilers, SQL/ETL Analyzer, AI-assisted conversion) to Databricks SQL, PySpark, SDP or Lakeflow Jobs; manual conversion for unsupported pieces; Lakeflow Jobs for orchestration rebuild; a reconciliation framework for data validation. Check the source → target stage in `migration/reference/coverage.md`, never from memory |

## 2. Always consider (include if it fits)

- Pre-flight readiness check (region, previews, workspace tier, egress, identities)
- Metadata-driven source registry
- Marketplace / Delta Sharing as an alternative to scraping
- SharePoint connector for internal documents
- Hybrid document routing
- Confidence bands + human review queue
- Human-review edits → evaluation loop
- Genie Ontology (comments, Pages, domains, certification)
- UC function tools + managed MCP for reuse
- Lakebase serving + App state when live views exist
- ABAC for licensed or restricted content
- AI Gateway + cost dashboard backstop
- Data quality monitoring
- Business-hours compute schedules
- Usage tracking
- Decision register
- Hypercare

## 3. Architecture layers to sweep

1. Sources
2. Ingestion
3. Processing (bronze → silver → gold)
4. Document and news intelligence
5. Analytics and ML
6. Semantic layer
7. Agents
8. Serving (Lakebase)
9. Experience (App, dashboards, email)
10. Governance and operations
11. Migration (only if in scope): source estates, conversion path per source, data validation, orchestration rebuild, cutover