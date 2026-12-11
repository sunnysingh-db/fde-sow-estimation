# Benchmark and golden-set mapping — INTERNAL (Databricks only)

**Use:** lets a run open the source SOW/sheet behind an `ENG-xx` benchmark (e.g. to reuse clause wording or check units). **Never** copy customer names from this file into a customer-facing Doc, Sheet or SOW — reference benchmarks by `ENG-xx` and by pattern/industry only (SKILL.md rule 1.20). Source links are Drive file IDs; access follows each file's own sharing.

## Benchmarks

| ID | Customer | Engagement | Source file (Drive ID) | Type |
|---|---|---|---|---|
| ENG-01 | Freshworks | Lumina GenAI agent advisory (Nov 2025) | Freshworks Lumina Scoping Nov 04 (`1Me-0N00m1xmvPYt6701ltO6xi-zcvmbK3O3vFZ__sXw`); Lumina Advisory SOW 04 Nov 2025 (`1Vhk_jnCYCB_VLaKwHwFuJ6Iy7W00Qe4BIbAD-LsgoSU`) | signed-sow |
| ENG-02 | Freshworks | ML / MLOps advisory (Aug 2025) | Freshworks ML Scoping 27 Aug (`12cb7DORQjGIl8qm7XzgsssGvsCXShVLlNvVolC_VQUg`) | scoping-sheet |
| ENG-03 | Swiggy | LLM / ChatBot advisory (Oct 2024) | Swiggy LLM Scoping 11 Oct 2024 (`1Z3-WmnZ5DiBDd_gw6BPrbjqmSvH1_ODrwexJzfIM7MY`) | scoping-sheet |
| ENG-04 | ICICI Lombard | Well-Architected review (May 2025) | ICICI Lombard WAF Estimates 21 May 2025 (`15jE1SylMdF6I5oHZi0wtwwKeDeSMbGaa_1VvEuWl0po`) | scoping-sheet |
| ENG-05 | UPL | Well-Architected review (Feb 2025) | UPL Well Arch Rev Scoping (`1262ose589nyql0I8zrYi-UhW7y1GHbinW9Xahi9YsXg`) | scoping-sheet |
| ENG-06 | Niva Bupa | MLOps advisory (Jan 2026) | NivaBupa MLOPS Scoping - 8 Jan (`1_9aLH3dhiWdGaFpZc53FOBSIowqcKpL6HJnGMlFNVcc`) | scoping-sheet |
| ENG-07 | TVS Motor | MLOps & UC POC (2024) | TVS MLOPS & UC POC Scoping (`14I07Ro9rljMngfMXQCdRgpSXya8KMawSusZETdlsnQA`) | scoping-sheet |
| ENG-08 | ICICI Prudential | ML model migration (Jan 2025) | ICICIPRU ML Migration Scoping 20 Jan (`10WVKWSLK7GglpTyNLmBhHqM1-9sWdnQ4tx2rC5Ge9og`) | scoping-sheet |
| ENG-09 | Adani Power | ML Phase 2 (Jun 2026) | Adani Power ML & Gen AI-Scoping 08 Jun (`1x5U2Lnc2cpIP4IuTnqFmjoyA7O0xKflfA_4UTk_Ng_4`) | scoping-sheet |
| ENG-10 | Adani Power | ML Phase 3 + agentic use case (Jun 2026) | same as ENG-09 | scoping-sheet |
| ENG-11 | ABSLI | Genie Ontology Sales Coach (Oct 2026) | ABSLI Genie Ontology Scoping - 21 Oct (`1k8aOjcV6NiSgitFOyjxwJWuxgjJkDI618goK4jl5uQI`) | scoping-sheet |
| ENG-12 | Aditya Birla Capital | Genie Ontology Customer 360 | ABCL Genie Ontology Scoping - 16 Nov (`1WiU-HWB3RyYc8TQ2_ZU6sGHLl3KVlAphZgQzDr4sFfM`) + final SOW | signed-sow |
| ENG-13 | Flipkart | DS & ML POC on GCP | Flipkart DS & ML POC FDE Scoping 27 Oct (`1bC9jrqf_SSluBk1_X0ud04AEANJxWnzVnHXeWnXJgAw`) + reference SOW | signed-sow |
| ENG-14 | Myntra | Azure → GCP migration (May 2026) | Myntra - GCP Migration SoW 4 May 2026 (`1KDTDVaWFldvNDvpChAiCXD5gaqrAQDJBOjIvJYglj6A`) | signed-sow |
| ENG-15 | CoinSwitch | Snowflake migration + GCP setup advisory (Jun 2026) | CoinSwitch Advisory SOW 30 Jun 2026 (`1USgnUP7w_QsHO_nAOzvOLmdeovIFQ_ySHqC2hFrdSVc`) | signed-sow |
| ENG-16 | Dream11 | Redshift migration MVP (Jul 2025) | Dream11 SOW Redshift Migration MVP 25 Jul 2025 (`1ycxPPENhJYgi783Oxrbo-TLcYxf9Y3E_54Gl2uhvid0`) | signed-sow |
| ENG-17 | Dream11 | ETL migration advisory (Jul 2025) | Dream11 SOW ETL Migration 18 Jul 2025 (`15Iux9VzcDzeb7Sf-aGra3Xsairs8ijqsSa7nLFSA21o`) | signed-sow |
| ENG-18 | Myntra | Jobs cost & performance optimisation (Mar 2026) | Myntra Optimization SoW 4 Mar 2026 (`1DYBapAWPsdu572EgLKCIr5UVnaU-U895p_5l9u_i7Sc`); engagement report (`1ZD_nE5WGHeKVrnyDGX29alLhFt_kvHoJ`) | signed-sow + actuals |
| ENG-19 | Aditya Birla Sun Life AMC | Optimisation & governance advisory (Jul 2026) | Advisory SOW 3 Jul 2026 (`1vxKwall5Tvfmu0Wh0u5SrYwQtMKFLOr93iXoOFQRDj4`, body text carries another customer's name from template reuse); engagement report (`1NfDOlrmvb91JzFYVp_Dc2X1mY_sVCqAhhJWNAVkEr_o`) | actuals |

## Golden-set regression cases

| Case | Customer | Notes |
|---|---|---|
| GS-01 | Aditya Birla Capital (Genie Ontology C360) | Blind-tested |
| GS-02 | Freshworks (Lumina) | Blind-tested |
| GS-03 | Swiggy (DS/ML advisory) | Blind-tested |
| GS-04 | Flipkart (DS & ML POC) | Blind-tested |
| GS-05 | TVS Motor (AI maturity) | Blind-tested |