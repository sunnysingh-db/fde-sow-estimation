# Guardrails: no overcommitting on Genie Migrate

## Never
1. **Never write a conversion or accuracy percentage in customer-facing text.** That covers the SOW, sheets shared with the customer or partner, decks and emails. That includes the benchmark numbers, our planning shares, and the public "97%" headline.
2. **Never commit to an outcome that depends on Genie Migrate**, e.g. "X% of code will be converted automatically", "migration in N weeks because of Genie Migrate", "no manual rework".
3. **Never assume a Beta or Private Preview capability on the critical path** without a fallback (manual hours as contingency or a stated risk). Private Preview = manual in the hours.
4. **Never cut testing, data validation, orchestration or cutover effort** because conversion is automated.
5. **Never say Genie Migrate converts something it doesn't support** (BTEQ, IICS/IDMC, DataStage, schedulers, Informatica → DBSQL). Check `coverage.md`.
6. **Never name customers** from internal case studies in customer-facing text. Internal case material is often under NDA.
7. **Never promise Devin** or any internal-only accelerator in a SOW. Devin also needs written customer consent.

## Always
1. State the estimate basis as **assumptions**, in **bold**:
   - "**Effort assumes accelerator-assisted conversion (Genie Migrate) for supported objects, with every object reviewed, unit-tested and data-validated by the delivery team.**"
   - "**Objects that the accelerator cannot convert, or that fail review, are converted manually within the estimated hours.**"
   - "**Object counts and complexity are based on [Analyzer report dated … / customer-provided inventory] and will be re-baselined after the pilot.**"
   - "**[Beta feature] is in Beta; if it isn't usable for this estate, the manual-conversion contingency applies.**"
2. Put a **pilot / calibration sprint** early in the plan. Say the estimate is re-baselined after it.
3. Name the **sample** for advisory work (e.g. "up to 10 representative objects across simple / medium / complex") instead of the whole estate.
4. Keep **Databricks effort and partner/customer effort apart**. In partner-led advisory work, Databricks reviews; the partner converts.
5. When asked "what's the conversion rate?" internally, give the number **with its denominator** (per file, benchmark suite, "runs + logic preserved", not "data matches") and the planning share you used.
6. Tell the user when the facts in `coverage.md` / `conversion_factors.md` are older than 30 days.

## Customer-facing wording you can use
- "Genie Migrate, Databricks' AI-assisted migration tooling, will be used to accelerate code conversion for supported sources."
- "The delivery team reviews, tests and validates all converted code against the source before sign-off."
- "Conversion effort will be confirmed after an initial pilot on a representative sample."

## Wording to avoid
"guaranteed", "fully automated", "zero manual effort", "97% accuracy", "X% faster", "lift and shift in days", or any percentage tied to Genie Migrate.