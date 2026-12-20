# fde-sow-estimation

A Genie Code skill that scopes a Databricks FDE engagement and produces its SOW: customer and reference research, Top-5 triage, solution and delivery approach, a sizing review card and approval gate, a scoping document (.docx), an Estimates workbook (.xlsx) and, on request, a formal SOW (.docx). It also records estimates and engagement close-outs for calibration.

* **Source:** Unity Catalog skill `sunny_uc.skills.fde-sow-estimation`, version 3.7.2
* **Exported:** from Databricks on 20 Dec 2026
* **Entry point:** [`SKILL.md`](SKILL.md) (see section 19 for the file map). Version history is in [`CHANGELOG.md`](CHANGELOG.md).

Note: the YAML frontmatter (`name`, `description`) at the top of `SKILL.md` was reconstructed from the Unity Catalog skill description, because the skill API returns the body without frontmatter. All other files are verbatim copies, except two internal-only files that are deliberately not published: `benchmarks/mapping-internal.md` (benchmark-to-customer mapping) and `migration/reference/conversion_factors.md`. The skill still works without them; the tests skip the checks that need them.

## Running the tests

```
pip install openpyxl
python -m unittest tests.test_validate_scope tests.test_validate_estimate tests.test_assurance -v
```
