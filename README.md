# fde-sow-estimation

A Genie Code skill that scopes a Databricks FDE engagement and produces its SOW: customer and reference research, Top-5 triage, solution and delivery approach, a scoping document (.docx), an Estimates workbook (.xlsx) and, on request, a formal SOW (.docx).

* **Source:** Unity Catalog skill `sunny_uc.skills.fde-sow-estimation`, version 3.1.0
* **Exported:** from Databricks on 11 Dec 2026
* **Entry point:** [`SKILL.md`](SKILL.md) (see section 19 for the file map). Version history is in [`CHANGELOG.md`](CHANGELOG.md).

Note: the YAML frontmatter (`name`, `description`) at the top of `SKILL.md` was reconstructed from the Unity Catalog skill description, because the skill API returns the body without frontmatter. All other files are verbatim copies.

## Running the tests

```
pip install openpyxl
python -m unittest tests.test_validate_estimate -v
```
