# Discovery Question Bank (topic checklist)

Tailor every question to the customer's domain, requirements and current assumptions. Plain business language, ≤15–20 words, one question per line, numbered continuously under lettered headers. In the interview, ask one at a time. In a question bank, close with the 5–6 blocking questions to ask first.

### 0. Blocking (ask first; skip any answered in the setup step)
- How many [models / use cases / agents / sources] are in scope, and which ones by name?
- Should Databricks advise and review, build hands-on, or a mix — per workstream?
- How many hours per week can the FDE spend, and how many FDEs?
- Do you need a Databricks project manager, part-time or full-time, or will you run it?
- Who owns infrastructure, and how many environments (Dev / Test / Prod) are involved?
- What funding applies: Success Credits, prepaid hours, or customer-paid — and any cap?
- Are there hard dates, start constraints or resource lead times?
- Has anything already been agreed as out of scope in earlier meetings?

### A. Business goals and users
- Which decisions should this platform help your team make faster or better?
- How will you measure success after six months?
- Who are the users, by team and role?
- How many users in total, and how many at the same time at peak?
- Which current reports or spreadsheets should this replace first?
- Who owns the platform on the business side and signs off deliverables?
- Is go-live tied to a business milestone or date?

### B. Domain entities and metrics
- Please confirm every product, entity or segment to track.
- Which metrics matter most, and how is each calculated today?
- Do documented metric definitions and data sources already exist?
- Which units, currencies or bases should figures show?

### C. Data sources
- Please list every source, its owner and how often it updates.
- Which sources are already in the lakehouse, partly available or not onboarded?
- For websites: name, login needed, publish frequency, and permission for automated collection?
- For email: mailbox, senders, daily volume and attachment formats?
- For files: formats, years of history, total size, and layout changes over time?
- When two sources disagree, which should be treated as correct?

### D. Freshness and timeliness
- How quickly must new information appear after the source publishes it?
- What does "real time" mean for you, in minutes?
- Which data can refresh every few hours, daily or weekly?

### E. AI, news and documents
- Which topics or events matter most, and which are urgent?
- Which languages and regions must be covered?
- Are any documents scanned, image-based or complex tables?

### F. Forecasting and analysis
- What needs forecasting, at what intervals, and how far ahead?
- How accurate is today's forecast, and what accuracy is good enough?
- Which what-if questions should the platform answer?

### G. Experience: app, dashboard, assistant, alerts
- What should users see first when they open the platform?
- Do you need document viewing, chat, alerts inbox or watchlists?
- Which alerts matter, and which channel: email, Teams or other?
- Please share 20–30 real questions your team asks today.

### H. Technical environment
- Which cloud, region and workspace will host the platform?
- How do users sign in, and can they be grouped by role?
- Can the platform reach external websites through your firewall?
- Do you have a code repository and release process to follow?
- Are any AI models or providers restricted by policy?
- Must data and AI processing stay within the country?

### I. Security, governance and compliance
- Which security or compliance standards apply?
- Should different groups see different data?
- How long must data and documents be kept?
- Do you need an audit trail of who viewed or changed information?

### J. Non-functional
- Required availability: business hours or 24×7?
- Monthly run-cost budget after go-live?
- Expected user and data growth over the next 12 months?

### K. Delivery and ownership
- Should the FDE advise your team, or build hands-on alongside them?
- Which team members can join weekly reviews, and for how long?
- Who maintains the solution after handover?
- How many people need knowledge transfer, and in which roles?

### L. Migration (only when legacy code or ETL migration is in scope)
- Which source systems and versions are being migrated, and to which Databricks target?
- Roughly how many tables, procedures, scripts, queries, ETL mappings and scheduled jobs per source?
- Do you have a Genie Migrate Analyzer or Profiler report, or your own inventory?
- How is complexity spread: mostly simple objects, or many large, custom-code ones?
- Are there BTEQ, DataStage, IICS, shell wrappers or load utilities in the estate?
- Which scheduler runs the jobs today: Airflow, Control-M, Autosys, SQL Agent or other?
- Who converts the code: Databricks hands-on, a partner, or your team?
- Has a pilot already been run? If so, how many objects matched the source data?
- How will migrated data be signed off: row counts, aggregates or full column comparison?
- Is performance tuning, parallel run or cutover support in scope?

## Blocking questions (always surface first)
The §0 questions, plus: data or collection permissions, environment and region readiness, AI model policy, residency, identity and access approvals, and the definition of "real time". When migration is in scope, also: source system per estate and a rough object count. Add each applicable domain pack's interview prompts (`packs/domain-packs.md`).