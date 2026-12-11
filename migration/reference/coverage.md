# Genie Migrate coverage: source → target, with release stage

Source: go/geniemigrate (Confluence UN/6995673301, **version 29, last updated 2026-11-24**), docs.databricks.com/aws/en/migration/genie-migrate/.
⚠ Stages change about once a quarter. If this file is more than ~30 days old, or the engagement starts next quarter, **re-read go/geniemigrate** before you use a row, and tell the user the date of the version you used.

## Conversion targets

| Category | Source | Databricks SQL | PySpark notebooks | Spark Declarative Pipelines (SDP) | Lakeflow Designer | Lakeflow Jobs |
|---|---|---|---|---|---|---|
| Cloud warehouse | Azure Synapse | **GA** | **GA** | Beta | – | – |
| Cloud warehouse | Amazon Redshift | **GA** | **GA** | Beta (FY27 Q4) | – | – |
| Cloud warehouse | Snowflake | **GA** | **GA** | Beta (FY27 Q4) | – | – |
| Cloud warehouse | Google BigQuery | **GA** | **GA** | Beta (FY27 Q4) | – | – |
| On-prem warehouse | SQL Server (T-SQL) | **GA** | **GA** | Beta | – | – |
| On-prem warehouse | Teradata | **GA** | **GA** | Beta (FY27 Q4) | – | – |
| On-prem warehouse | Oracle | **GA** | **GA** | Beta (FY27 Q4) | – | – |
| ETL platform | Informatica PowerCenter | – | Beta (GA planned FY27 Q4) | TBD | – | Beta |
| ETL platform | SSIS | – | Private Preview | Beta (FY27 Q4) | – | Private Preview |
| ETL platform | Alteryx | – | – | – | Beta (November) | – |
| Transformation | dbt | TBD | TBD | TBD | – | – |

"–" = not applicable. "(FY27 Q4)" = planned or in progress this quarter, so **treat it as not yet available** until the page shows it as shipped.

## Things that matter for estimates
- **Informatica PowerCenter converts to PySpark notebooks + Lakeflow Jobs, NOT to Databricks SQL.** If someone asks for "Informatica to SQL", correct this. The target is PySpark (Beta). Input = PowerCenter XML exports.
- **Informatica IICS / Cloud Data Integration is NOT supported.** Only PowerCenter is.
- **Confirmed not supported (manual conversion):** IBM DataStage, Teradata BTEQ scripts, and scheduler/orchestration definitions (Airflow, Control-M, Autosys).
- **Not in the coverage table, so treat as manual unless go/geniemigrate says otherwise:** Ab Initio, Talend, Pentaho, ODI, SAS, other schedulers (Tidal, cron), shell wrappers, and source-specific load utilities (Teradata FastLoad/MultiLoad/TPT, Oracle SQL*Loader, SQL Server Agent jobs).
- **dbt** = TBD in Genie Migrate. dbt projects can be moved today with the Databricks Data Engineering Agent (not Genie Migrate). Estimate dbt as a separate line.
- **Data validation inside Genie Migrate** = **SQL Server and Synapse only**. Its stage isn't settled: go/geniemigrate's roadmap lists it as Beta, the EPL deck (11-12) says Private Preview starting November. Treat it as **not available** unless the customer is enrolled. For every other source, data validation is your own effort (scripts / reconciliation queries / a validation framework). Estimate it in full.
- **Profilers** (source system profiling) = GA from the desktop app. **SQL Analyzer** in the migration project = GA for T-SQL, Snowflake, Redshift, BigQuery, Teradata, Oracle. **ETL Analyzer** (Informatica / SSIS / Alteryx) = in progress to GA. Use the analyzer output to count and grade objects (see `effort_model.md`).
- Lakebridge Analyzer / BladeBridge / Reconcile are being replaced by Genie Migrate. Don't plan new work on them; Profilers stay.
- Genie Migrate is a **UI product** built on Genie Code. There is no REST API or MCP yet, so it can't be called from this skill. The skill estimates the effort; people run the tool.

## Release stage → how to treat it in an estimate
| Stage | Treat as |
|---|---|
| **GA** | Use the automation share from `conversion_factors.md`. |
| **Beta** | Use the Beta (lower) automation share. Add a **bold** assumption that the feature is in Beta and results can change. Never put it on the critical path without a fallback plan (manual conversion hours as a contingency line or a stated risk). |
| **Private Preview** | Plan as **manual**. Mention Genie Migrate only as a possible accelerator **if** the customer is enrolled. Never assume it in hours. |
| **TBD / not supported** | Fully manual. |