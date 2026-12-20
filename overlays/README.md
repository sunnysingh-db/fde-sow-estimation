# Approved baselines — not stored in this skill

This skill is shared by every FDE and PM, so it holds **no customer-specific estimates, rates or wording**.

* Revisions (Modes D/E): the baseline is the approved previous version of the same engagement, supplied by the user for that run (the `.xlsx` read with `render/read_estimates_xlsx.py`, or a file or path they name). Record it in `meta.baseline_source`.
* Engagement-specific choices in that baseline that differ from SKILL.md rules (resource labels, rates, missing buffer, partner wording) are kept only for that engagement, after the user re-confirms each one; never carry them to another customer.
* Learnings that should apply to everyone go into `benchmarks/` as an anonymised `ENG-xx` row (`benchmarks/README.md`) or into the method files via `CHANGELOG.md`, never as a named customer file.

This folder is kept only so links from older versions resolve; do not add files to it.
