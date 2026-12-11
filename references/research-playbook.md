# Research Playbook

Run searches **in parallel**. Replace `<customer>`, `<group>`, `<pattern>`, `<feature>`, `<region>` with real values. Always cite what you use. Translate any "RSA" wording in sources to "FDE" in outputs.

## 1. Customer history

- **Drive** (`corpora: allDrives`, then `domain`):
  - `fullText contains '<customer>' and (name contains 'Scoping' or name contains 'SOW' or name contains 'Engagement Report' or name contains 'Advisory')`
  - `mimeType = 'application/vnd.google-apps.folder' and name contains '<customer>'`
- **Gmail:** `subject:(scoping OR SOW OR advisory OR engagement OR FDE) <customer>`; also search the sender chain of the source email.
- **Slack:** `<customer>` keywords; `slack_search_channels` for `acct-<customer>`, `<customer>-*`, ES channels.
- **Confluence:** `"<customer>" engagement OR advisory OR SOW`.
- Read the most recent engagement report for the group in full. Pull business units, stakeholders, partners, products and product issues.

## 2. Reference engagements (per platform pattern)

For each pattern from the decomposition (for example `web scraping`, `ai_parse_document`, `email ingestion`, `Microsoft Graph`, `SharePoint`, `classification`, `forecasting`, `ai_forecast`, `metric views`, `Genie`, `Supervisor`, `Knowledge Assistant`, `MCP`, `Lakebase`, `synced tables`, `Databricks Apps`, `human-in-the-loop`, `ABAC`, `data quality monitoring`, `DABs`):

- **Drive** (`corpora: domain` and `allDrives`):
  - `name contains 'Engagement Report' and fullText contains '<pattern>'`
  - `(name contains 'SOW' or name contains 'Scoping') and fullText contains '<pattern>'`
  - Domain-adjacent: `name contains 'Engagement Report' and (fullText contains '<industry term 1>' or fullText contains '<industry term 2>')`
- **Benchmarks first:** `benchmarks/` (works without any connector).
- **User's scoping folder and reference sheet:** from `config/profile.example.yaml` values the user supplies (SKILL.md 16.1); skip if none.
- **Confluence:** `<pattern> customer engagement`, `<industry> demo`, `<pattern> accelerator`.
- **Slack:** the scoping channels in the config with `<pattern>` keywords; across channels `<pattern>` + `customer` / `built` / `architecture`.
- **Engagement reports and closure reports:** `name contains 'Engagement Report' or name contains 'Closure'` + `<pattern>` — use for actual hours; propose `actuals` benchmark rows.
- **Never** copy another customer's name into a customer-facing artefact; describe references by pattern and industry.
- **Gmail:** `subject:(scoping OR SOW) <pattern keywords>`.

**Reading engagement reports.** Extract:

| Template section | Use it for |
|---|---|
| Implementation Details | Solution patterns and activities |
| Challenges Faced / Resolved | Risks and mitigations |
| Key Learnings | Assumptions and extra activities |
| Product Challenges / Gaps | Feature limitations (ES / Aha IDs) |
| Project Duration, team | Hour calibration |
| Assets Used / Improvement Opportunities | Reusable accelerators |

## 3. Slack known-limitations research (per feature)

1. `slack_search_channels` with keywords such as `apa`, `<feature>`, `sme`, `eng`, `announcements`.
2. Message search over the last 6–9 months in the product channel and across channels: `<feature>` + `limitation` | `not supported` | `rate limit` | `quota` | `max` | `timeout` | `preview` | `deprecat` | `region` | `bug` | `ES-` | `workaround` | `known issue`.
3. Region and cloud: `<region>` + `capacity` | `outage` | `availability`.
4. Read threads for the authoritative answer.
5. Record: limitation · date · source permalink · impact · mitigation.

## 3a. Migration research (only when migration is in scope)

- Run the freshness check in `migration/genie-migrate-procedure.md` step 1 (go/geniemigrate, Genie Migrate docs). Tell the user which date's coverage facts you used.
- Reference engagements: add patterns such as `Genie Migrate`, `<source> migration`, `<source> to Databricks`, `Lakebridge`, `reconciliation`, `cutover` to the Section 2 searches. Read migration engagement reports for real pilot results, data-match rates and effort.
- Slack limitations: search Genie Migrate product channels for the exact source → target pair (`Genie Migrate` + `<source>` + `limitation` | `not supported` | `Beta` | `known issue`).
- Use what you find as inputs to the migration procedure. If it suggests a different automation share or per-object hour, raise it through the procedure's Feedback section (SKILL.md 17.6) rather than changing the reference files yourself.

## 4. Databricks docs

`search_databricks_docs` per feature: capability, prerequisites, preview/GA, limits, region/cloud availability. If docs time out, retry once with a shorter query, then rely on Slack and reports and note it.