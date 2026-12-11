# Assumption clause library

Select clauses by **archetype** and **trigger**, fill the `[slots]`, keep each bullet ≤15 words in the Sheet (the SOW may use the long form). List the selected IDs and why in the Doc's Estimation basis. Label each assumption *evidenced* (stated in the inputs) or *inferred*; inferred ones from other engagements are marked **unconfirmed**. Add engagement-specific assumptions as needed.

| ID | Archetypes | Trigger | Customer-safe wording |
|---|---|---|---|
| ASM-TM | all | T&M or prepaid T&M | Time-and-materials engagement; best efforts, no guarantee of outcome, time or cost. |
| ASM-ACCESS | all | always | Customer provides workspace, data and artefact access by Week [1]. |
| ASM-ADMIN | A2, A3, A4 | FDE builds objects | FDE receives rights to create and manage the objects it builds. |
| ASM-PRODDATA | A3, A4, GENIE | build on customer data | Data is available in the [prod/UAT] catalog by Week [N]. |
| ASM-DQ | A3, A4, GENIE | data quality risk | Data-quality fixes are completed by Week [N]; later fixes go to change control. |
| ASM-PREVIEW | all | any Preview/Beta feature | [Feature] is in [Preview/Beta]; if unusable, [fallback deliverable] is delivered instead. |
| ASM-INFERRED | GENIE | inferred ontology snippets | Inferred ontology snippets are used only if the workspace is eligible. |
| ASM-KPI-OWNER | GENIE, A3 | KPIs / definitions | Named Customer owners sign off each KPI definition within [N] business days. |
| ASM-CHAMPIONS | A2, A3, GENIE, AGENT | always for builds | [2–3] Customer champions take part throughout and attend KT. |
| ASM-SME | all | always | Customer SMEs are available for workshops and reviews as scheduled. |
| ASM-LEADTIME | all | Databricks resources | About [4] weeks' lead time to staff Databricks resources after signature. |
| ASM-REMOTE | all | default delivery | Delivery is remote; on-site visits by mutual agreement. |
| ASM-DEPLOY | all | default | Customer performs all deployments and promotions to production. |
| ASM-SAMPLE | A1, A2, PLAT | code or model review | Reviews cover up to [N] representative [pipelines/models/objects] across complexity tiers. |
| ASM-ADVISORY | A1, A2 | advisory work | Hands-on implementation is the Customer's responsibility; FDE advises and reviews. |
| ASM-PACE | A1, A2 | part-time pace | FDE works about [N] hours per week across [W] weeks. |
| ASM-ENV | A3, MLOPS, DSPORT | multiple environments | [N] environments ([Dev/Test/Prod]) exist; infrastructure is owned by [Customer/Databricks]. |
| ASM-LICENCE | DSPORT | third-party licences | Customer provides [solver/library] licences usable on Databricks compute. |
| ASM-PARITY | DSPORT, A3 | replacing a workload | Parity is measured on [N] named historical scenarios within agreed tolerance. |
| ASM-PARTNER | A2, A4 | partner-led build | [Partner] builds; Databricks reviews and advises within the stated hours. |
| ASM-UNREAD | all | unread input | [Source] could not be read; scope assumes [assumption]; confirm before signature. |
| ASM-PROFILE | all | data profiling finding | [Finding, e.g. duplicate rows] is resolved by the Customer before Week [N]. |
| ASM-FUNDING | all | Success Credits / prepaid | Funded by [N Success Credits / prepaid T&M]; hours capped at [H]. |
| ASM-CHANGE | all | always | Scope or hour changes follow written change control. |
| ASM-ENDWEEK | all | always | Engagement ends in Week [N] or when hours are consumed, whichever is first. |
| ASM-MIG-* | A4 | migration | Use the customer-safe wording in `migration/reference/guardrails.md` and `templates/sow-template.md`. |

## B. Technical assumption categories (mandatory sweep — SKILL.md rule 1.25)

Walk every category; write each assumption as `[Category] statement` naming the feature, volume, owner and week. Target ≥30 for A2–A4. Slot examples below; adapt, don't copy blindly.

| Category | ID | Example wording (fill slots) |
|---|---|---|
| Platform & features | ASM-T-PLAT | Databricks [tier] workspace(s) with Unity Catalog, serverless SQL/jobs and [features] enabled by Week [N]. |
| Platform & features | ASM-T-FOUND | Workspace(s) [names/envs] and Unity Catalog (metastore assigned, catalogs [list]) are [already set up / set up by Databricks in Weeks 1–N under FOUND-WS/FOUND-UC / set up by Customer by Week N]. |
| Platform & features | ASM-T-PREVIEW | [Feature] is [Preview/Beta] in [region]; enrolment by Week [N]; else [fallback]. |
| Region & residency | ASM-T-REGION | All data, logs, model inference and AI features stay in [region]; any feature unavailable there is deferred. |
| Environments & IaC | ASM-T-ENV | [N] environments ([dev/uat/prod]) and catalogs exist; [owner] provisions via [Terraform/Asset Bundles]. |
| Environments & IaC | ASM-T-CICD | [Git platform] repo and CI runners available by Week [N]; promotion via Asset Bundles with approval gates. |
| Network | ASM-T-NET | PrivateLink/VPC, [Direct Connect/VPN] to [on-prem sources] and egress rules are in place by Week [N] ([owner]). |
| Identity & security | ASM-T-IAM | [IdP] SCIM sync, groups and service principals per workload exist; no PATs in prod; OAuth M2M. |
| Identity & security | ASM-T-SECREVIEW | [Customer CISO] completes security review/sign-off in [N] business days per gate. |
| Sources & connectivity | ASM-T-SRC | Source access (credentials, APIs, CDC logs, file drops) for [N sources] granted by Week [N]. |
| Sources & connectivity | ASM-T-SRCVOL | Volumes as stated: [GB/day, streams, tables]; >20% change triggers re-sizing. |
| Data history | ASM-T-HIST | [N years] history in [format/location] is complete and readable; gaps are documented by the customer. |
| Data quality | ASM-T-DQ | Data owners agree DQ rules/tolerances per domain within [N] days; source-side fixes are customer-owned. |
| Migration | ASM-T-MIG-INV | Legacy inventory ([objects]) confirmed by Genie Migrate Analyzer/Profiler in discovery; estimate re-baselined after pilot. |
| Migration | ASM-T-MIG-GM | Genie Migrate is used for supported sources; unsupported objects ([list]) are converted manually by [owner]. |
| Validation | ASM-T-VAL-HIST | Historical validation uses counts, aggregates and key hashes on [N] tables per domain; tolerance [X]; sign-off by [owner]. |
| Validation | ASM-T-VAL-INCR | Incremental validation runs daily through a ≥[2]-week dual-run per wave; legacy stays live until sign-off. |
| Real-time & serving | ASM-T-RT | Latency target [X] measured source→[app]; load test at 3× peak ([N] users/tags) before go-live. |
| BI & consumption | ASM-T-BI | [BI tool] capacity, gateways and workspaces are provisioned by [owner]; report rebuild is [owner]'s. |
| AI/ML | ASM-T-AI | Labelled data/ground truth for [models/agents] is provided by [owner]; accuracy targets agreed in discovery. |
| Partner | ASM-T-PARTNER | [Partner] staffs build squads, PM and SMEs and owns build quality; Databricks advises and gates. |
| Customer responsibilities & readiness | ASM-T-CUST | Customer provides design pack, POC code, SMEs, data owners, UAT users and approvers per domain by Week [N]. |
| Customer responsibilities & readiness | ASM-T-READY | Environment & access readiness checklist items are closed before each build wave starts. |
| Engagement & commercial | ASM-T-COMM | Hours are drawn down across [W] weeks at ~[N] h/week; unused hours expire at term end. |