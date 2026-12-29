# 📐 fde-sow-estimation

## Start here — guidance 4.0.2, installer 4.1.0
Use a fresh checkout and a private writable UC volume. Install dependencies listed below on Python 3.10+ compute. From the checkout first run `python install.py /Volumes/catalog/schema/volume --name my-fde-estimator` with your actual volume root. This stages a fictional smoke test without registration. Verify PERSONAL.md and the generated profile, then ask Genie Code to register PERSONAL.md as a new personal skill. No access to the originating workspace is needed. Do not use the legacy deployment paths below. Optional video and slide generation require separately available models, fonts and media tools. For production supply approved private inputs as described below. If the test fails, do not register; check package availability and volume read/write permissions.

## Conversational setup
Ask Genie Code to create a personal skill named `fde-install-wizard` using the following instructions, then invoke it to install, upgrade or roll back your personal FDE estimator:

> Ask once for action, existing private catalog, schema (fde), volume (assets), personal skill name (my-fde-estimator), history (off), and rollback folder if needed. Check inherited access, names and missing packages; confirm changes first. Never grant access. Use a clean reviewed clone of https://github.com/sunnysingh-db/fde-sow-estimation. On a UC notebook with the checkout as working directory import setup_personal and call `setup_personal.prepare(catalog, schema, volume, name, spark.sql, history=history, rollback=folder_or_empty_string)` using validated variables. This provisions the schema and volume, optionally creates two feedback tables, installs missing notebook dependencies and stages a tested release, or verifies an existing rollback candidate. Existing settings persist; disabling history requires reviewing existing settings. Stop on errors. Inspect the returned PERSONAL.md and profile, verify destinations and compare rollback digest with a trusted earlier record. Use skill-authoring to register the candidate as a personal skill. Never overwrite a shared skill. Read existing personal instructions and confirm before replacing on upgrade or rollback. Verify skill readback and report the release path and manifest digest. Fictional use only until required private inputs are configured.

## 4.1.0 portable installer preview (4.0 methodology)

Use a clean trusted Git clone on Databricks compute with Python 3.10+, UC file access, openpyxl, python-docx, pytest, PyYAML and databricks-sdk installed. Create or choose a private writable UC volume; only trusted maintainers should have write access. From the checkout run `python install.py /Volumes/catalog/schema/volume --name my-fde-estimator --register` replacing the volume path and name. Omit `--register` to stage only. Registration uses the personal skill endpoint where available; otherwise ask Genie Code to create a personal skill using the generated PERSONAL.md verbatim. Never register the raw root SKILL.md for this mode.

The installer builds and checks a local archive, runs a fictional three-document test and copies the release to the selected volume. No private mapping ships. Supply an approved `private/mapping-internal.md` under the installation name (Markdown rows with ENG-ID then blocked organisation name) before real use. Do not use demo data for production. Provide approved private migration factors when needed. No grants or tables are created. Feedback defaults to JSON. Edit `settings/profile.yaml` under the installation name and rerun to stage configuration changes. Review the new PERSONAL.md and explicitly update your personal skill through Genie Code; restore an older PERSONAL.md to roll back. Documents and settings stay outside releases. The sections below describe the original deployment, not portable installation requirements.

> **From a customer email to a reviewable SOW draft, with every hour traceable.**
> A Databricks Genie skill that scopes Forward Deployed Engineering (FDE) engagements, sizes them from benchmarks and rules (not gut feel), and produces customer-ready files.

| | |
|---|---|
| 👥 **For** | Any FDE, PM or EM in India scoping a Databricks engagement |
| 🤖 **Runs in** | Genie One, Genie Code, Genie Agents |
| 📦 **Source of truth** | Unity Catalog skill `<catalog>.skills.fde-sow-estimation` |
| 🏷️ **This repo** | 4.0.2 guidance (29 Dec 2026) · see Versions below |
| 📄 **Produces** | Scoping doc `.docx` · Estimates workbook `.xlsx` · SOW `.docx` |

---

## ⚡ Quick start

1. 💬 Open **Genie One** (recommended, files appear as downloads in the chat) or Genie Code.
2. Say **`fde sow`**, **`scope this`** or **`ps sow`** and paste or attach the customer email, notes, RFP or Drive link.
3. ✅ Review the requirements, delivery model and sizing assumptions extracted from the evidence.
4. 🎯 Resolve material gaps in groups of up to five questions. No version prompt is needed.
5. 👍 Approve the solution and delivery approach, then review the sizing snapshot. Ask for the SOW in the same request or later.
6. 📥 Download `<Customer>_<UseCase>_FDE_Scoping_v1.docx` and `<Customer>_<UseCase>_FDE_Estimates_v1.xlsx`.
7. 📝 Later: edit the workbook if needed, re-upload it and say **`generate SOW`**.

> 💡 In a hurry? Say **`ballpark`** or **`rough hours`** for a low / likely / high band with no files.

---

## 🧭 Modes (what you can ask for)

| Mode | Say… | You get |
|---|---|---|
| 📋 **A · Full scoping** | `scope this`, `fde sow`, `ps sow` + email/notes | Research → strawman → approval → `.docx` + `.xlsx` |
| ❓ **B · Discovery questions** | `questions to ask the customer` | Tailored question bank by domain |
| ✨ **C · Polish questions** | paste your draft questions | Sharper, grouped, prioritised questions |
| 📥 **D · Customer inputs** | paste customer answers / new requirements | Re-sized **v2** with a "What Changed" table |
| ✏️ **E · Targeted revision** | `add X`, `remove Y`, `rewrite Z` | New version, recomputed |
| 📝 **F · SOW** | `generate SOW` (+ latest workbook) | Formal SOW `.docx` built from the workbook |
| ⚡ **Q · Quick estimate** | `ballpark`, `rough hours` | Strawman card only, no files |
| 🎯 **T · Blind test** | `blind test`, `backtest` | Estimate vs. actuals on a past engagement |

---

## 🔄 End-to-end flow (Mode A)

```mermaid
flowchart TD
    A[📨 Inputs<br/>email · notes · RFP · Drive · Slack] --> B[⚙️ 0. Setup<br/>scope mode · PM · FDE count · pace · budget · dates]
    B --> C[🔌 1. Connector check<br/>Drive · Gmail · Slack · Confluence · code]
    C --> D[📋 2-3. Requirements R1..Rn<br/>Core / Guidance / Customer-owned / Optional]
    D --> E[🏗️ 3b. Platform readiness<br/>workspace + Unity Catalog set up?]
    E --> F[🧩 4. Archetype + domain packs]
    F --> G[📚 5-6. History + benchmarks + research]
    G --> H[🗺️ 7. Features · architecture · limitations]
    H --> I[🎯 8. Strawman + adaptive questions]
    I --> J{👍 9. Solution and delivery<br/>approved?}
    J -- no, iterate --> H
    J -- yes --> K[🧮 10. Estimate in SQL<br/>rows · buffer · PM · weeks · scenarios · calibration]
    K --> L[🛡️ 11. Validator<br/>0 ERROR required]
    L --> M[📄 12. Render files<br/>Scoping .docx + Estimates .xlsx]
    M --> N[🔁 Iterate: v2, v3…<br/>Mode D / E]
    N --> O[📝 Mode F: SOW .docx]
```

**🚦 Review gates:** Confirm the solution and delivery model, then review effort, assumptions and weekly capacity. The renderer ties the workbook and requested documents to the same approved snapshot. Revisions require a fresh review. See §9.1 for direct file requests.

---

## 🏛️ Architecture

```mermaid
flowchart LR
    subgraph M[🧠 Method]
        S[SKILL.md<br/>flow · rules · gates]
        MOD[modules/<br/>loaded only when needed]
    end
    subgraph D[📊 Sizing data]
        P[profiles/ archetypes]
        PK[packs/ domain rows]
        BM[benchmarks/ past engagements]
        HH[references/ hour heuristics]
        CL[clauses/ assumptions · OOS · deliverables]
        PR[pricing/ India rate card]
        MG[migration/ Genie Migrate method]
    end
    subgraph C[⚙️ Code]
        V[validate_estimate.py<br/>rule checks]
        R[renderers<br/>xlsx · docx]
    end
    S --> MOD
    S --> D
    D --> J[(estimate.json)]
    J --> V --> R --> F[📥 .xlsx · .docx]
```

**Design principle:** *method* (judgment) is separate from *data* (numbers) and *code* (mechanical checks).
* 🧠 **The model decides:** scope, archetype, architecture, trade-offs.
* 📊 **Data files decide the numbers:** never sized from memory.
* ⚙️ **Code enforces the rules and renders files:** totals are computed in SQL, checked by the validator and rendered by fixed scripts.

---

## 🧩 How sizing works

### 1️⃣ Archetype → sizing model, pace, PM

| Archetype | When | Typical FDE h | Pace h/wk |
|---|---|---|---|
| 🗣️ **A1** Office hours / assessment | review, WAF, best practices | 40–200 | 10–16 |
| 🤝 **A2** Advisory + guided build | customer builds, FDE pairs | 80–320 | 20–25 |
| 🛠️ **A3** Hands-on POC / build | build, MVP, implement | 90–1,000+ | 40 |
| 🚚 **A4** Migration | legacy code / ETL / cross-cloud | per `migration/` | 17–40 |
| 🔁 **A5** Subscription / retainer | N months, days per week, squad | per contract | per contract |
| **A6** Programme advisory | Partner-led design authority across waves | duration and workstreams | per programme |

### 2️⃣ Domain packs → mandatory rows (each with a rule ID)

`GENIE` Genie & semantic layer · `AGENT` GenAI agents / AI Gateway / MCP · `MLOPS` classical ML · `DSPORT` porting DS code · `DE` data engineering · `FOUND` workspace + Unity Catalog setup · `PLAT` assessment / WAF · `APPS` Apps & Lakebase · `MIG` migration · `OPT` cost/performance

### 3️⃣ The maths (always in SQL)

```
Row hours   = component quantity × unit effort + fixed effort when linear; otherwise use the applicable tier or specialist method
Partner     = separate hours and capacity, not FDE effort
Buffer      = one row, 15% of sized FDE rows (+ migration Beta contingency)
PM          = separate role row (none / partial / full)
Weeks       = (FDE rows + buffer) ÷ (pace × FDE count), ≤ 40 h per FDE per week
Calibration = within ±30% of the median of ≥ 3 comparable benchmarks, or explain why
Scenarios   = A Guardrailed MVP · B Recommended (drives workbook) · C Full scope (acceleration is a staffing variant)
```

---

## 🛡️ Guardrails (non-negotiables)

⚙️ = enforced in code by `render/validate_estimate.py` (rule ID shown)

| | Rule | Check |
|---|---|---|
| 🏷️ | "FDE" only, never "RSA" | ⚙️ `GUARD-TERM` |
| 🙈 | Never name other customers; benchmarks as `ENG-xx` | ⚙️ `GUARD-LEAK` |
| 🔗 | Every row traces to a requirement (R-n) or a rule ID | ⚙️ `STRUCT-TRACE` |
| 🧮 | One 15% buffer row · ≤ 40 h/FDE/week · weeks match pace | ⚙️ `MATH-BUF` `MATH-CAP` `MATH-WEEKS` `MATH-SUM` |
| 📏 | Calibrated against benchmarks | ⚙️ `CAL-BENCH` |
| 🤖 | ML, Genie and GenAI are separate workstreams | ⚙️ `STRUCT-AI` |
| 🏗️ | Workspace / UC not set up → FOUND rows in scope | ⚙️ `STRUCT-FOUND` |
| 🚚 | Migration: Genie Migrate named, 7 MIG rows, no conversion % | ⚙️ `GUARD-MIG` |
| 📜 | ≥ 30 categorised assumptions (A2–A4), short OOS, quantitative deliverables | ⚙️ `CLAUSE-ASM` `CLAUSE-OOS` `STRUCT-DELIV` |
| 🔢 | Every number found is tabled for confirmation | ⚙️ `VOL-CONFIRM` |
| ⚖️ | Never trade requirements for time; infeasible → OOS / Risks | judgment |
| 🔍 | Limitations researched per feature (docs + Slack, dated); Preview → fallback | judgment |
| 💵 | India pricing only; elsewhere `[regional rate card needed]` | judgment |
| 🗂️ | Version, never overwrite (v1, v2… + "What Changed") | judgment |

---

## 📄 Outputs

| File | Contents |
|---|---|
| 📘 **Scoping doc** `.docx` | Context, requirements, architecture, delivery approach, scenarios, quantified details, assumptions, OOS, risks, internal estimation basis (remove before sharing) |
| 📗 **Estimates workbook** `.xlsx` | Seven visible tabs: Overview · Assumptions & OOS · Estimation · Gantt Chart · Volumetric · Pricing · RFP capability map. Hidden `_meta` and live formulas. Single-line body rows use 17 pt, headers start at 21 pt and longer text wraps. **System of record:** edit and re-upload it |
| 📕 **SOW** `.docx` | Databricks standard structure, logo, Gantt and roadmap figure, conditional rows; built from the (edited) workbook |

🔁 **Round trip:** reconcile the workbook with its private model, review changes and approve the new snapshot. `render/adaptive.py` coordinates validation, delivery and readback. SOWs are working drafts, not ready for signature.

---

## 🗂️ Repository map

```
📐 fde-sow-estimation/
├── SKILL.md                 🧠 entry point: rules, modes, flow, gates (sections 1–19)
├── CHANGELOG.md             🗒️ owners, change rules, version log
├── modules/                 🧩 loaded on demand
│   ├── migration-genie.md      migration in scope
│   ├── sheet-spec.md           building estimate.json
│   ├── sow-builder.md          Mode F
│   └── discovery-bank.md       Modes B/C, "deep interview"
├── profiles/archetypes.md   🎭 A1–A6 sizing models, pace, PM defaults
├── packs/domain-packs.md    📦 mandatory rows per domain (rule IDs)
├── benchmarks/              📏 past engagements (*.yaml) · mapping-internal.md (🔒 internal, not published here)
├── references/              📚 hour heuristics · feature catalog · research playbook · questions
├── clauses/                 📜 assumptions · out-of-scope · deliverables
├── pricing/rate-card-india.md 💵 FDE / PM rates
├── migration/               🚚 Genie Migrate procedure · coverage · effort model · guardrails
├── templates/               📝 scoping-doc and SOW templates
├── render/                  ⚙️ validator · schema · example · xlsx/docx builders · README
├── tests/                   🧪 validator + round-trip tests
├── eval/                    🎯 golden set · blind-test mode · scoring · results
└── config/profile.example.yaml ⚙️ team defaults (no personal values)
```

---

## 🔌 What it connects to

| Source | Used for |
|---|---|
| 📁 Google Drive | Inputs, past scoping sheets, edited workbooks (read only) |
| 📧 Gmail | Scoping emails and attachments |
| 💬 Slack | Scoping channels, feature limitations (last 6–9 months) |
| 📘 Confluence / Glean | PS scoping, FDE playbook, scoped projects |
| 🐍 Code execution | SQL maths, validator, renderers |

The run starts with a status line, e.g. `Connectors: Drive ✅ · Gmail ✅ · Slack ✅ · Confluence ⚠️ · Code ✅`. Unread sources become assumptions (`ASM-UNREAD`), never silently skipped.

---

## 🧪 Quality and testing

* ✅ **Every run:** the validator must show **0 ERROR** before files are rendered (Mode F: guardrails 0 ERROR, sizing issues as WARNING), plus a judgment checklist (SKILL.md §15).
* 🎯 **Golden set** (`eval/`): any change to archetypes, packs, benchmarks or heuristics re-runs Mode T. The change is blocked if the mean error worsens by more than 5 points.
* 🧪 **Unit tests:**

```bash
python -m pip install pytest openpyxl python-docx PyYAML
python -m pytest -q -rs tests
```

---

## 🤝 Contributing

1. 📖 Read [`CHANGELOG.md`](CHANGELOG.md) first (owners per area).
2. 💡 **Propose, don't push:** name the file, section, text and evidence.
3. 🎯 Sizing changes → re-run the golden set (Mode T).
4. 🗒️ Add one line to the log: version, date, author, files, summary, eval delta.
5. 🔢 Versioning: **major** = archetype / Sheet layout / schema · **minor** = pack rows, clauses, benchmarks · **patch** = wording.
6. ☁️ Edit the **Unity Catalog skill** (source of truth), then export to this repo.

---

## 🏷️ Versions

| Version | Highlights |
|---|---|
| **4.0.0** *(this repo)* | Adaptive estimates and SOWs by default, component sizing, linked revisions, one capability map and compact seven-tab layout |
| 3.9.x | Separate partner hours, commercial ownership and workbook round trips |
| 3.8.x | Same-pattern research, takeover checks and migration delivery models |
| 3.7.2 | Sizing review card + approval snapshot, technical / risk / floor / negotiated hour layers, assurance rules (EST-*, DELIV-CAP/EXIT), estimate ledger and close-out records in `<catalog>.skills`, Databricks capability column |
| 3.6.0 | Reusable for any customer (no hardcoded estimates), new Overview tab layout, row-writing standard |
| 3.5.0 / 3.3.0 | Scope model and scope validator, volume tiers, render bundle |
| 3.2.1 | A6 Programme advisory archetype, `MATH-FLOOR`, scale-matched benchmarks, offline python-docx install |
| 3.1.0 | Quantified-details table, workspace / UC readiness check, FOUND pack |
| 3.0.0 | Lean orchestrator + modules, stdlib validator, strawman + Top-5 triage, Good/Better/Best scenarios |
| 2.x | Files only (no Google Docs), renderers, benchmarks, clause library, India rate card |

> ℹ️ This is a public source export, not a standalone deployment. The installed skill uses the pinned production archive and requires an authorized private mapping for delivery. `benchmarks/mapping-internal.md`, `migration/reference/conversion_factors.md`, private evaluation inputs and the latest engagement records are not distributed. Tests requiring private data skip when it is absent. Deployment does not certify estimation accuracy.

---

## ❓ FAQ

* **Where do my files appear?** In Genie One they appear as downloads in the chat (Files). Nothing is written to Google Docs or Sheets.
* **Can I edit the numbers?** Yes. Edit the `.xlsx` and re-upload it (or share a Drive link). It's the system of record for the SOW.
* **Is the internal appendix safe to send?** No. Remove the internal estimation-basis section. The internal benchmark mapping is never shared and is not in this repo.
* **Non-India engagement?** Hours work as usual; rates show `[regional rate card needed]`.

> ℹ️ The production renderer and tests come from the verified 4.0.0 bundle. For production routing and prerequisites, see [SKILL.md](SKILL.md) and [the profile](config/profile.example.yaml).
