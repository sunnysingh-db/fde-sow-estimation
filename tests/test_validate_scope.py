"""Regression tests for render/validate_scope.py (v3.5.0) and its hook in validate_estimate.run().
Run from the skill root (or a working copy with the same layout):  python -m unittest tests.test_validate_scope -v
"""
import copy, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "render"))
import validate_scope as vs  # noqa: E402
import validate_estimate as ve  # noqa: E402

with open(os.path.join(ROOT, "render", "example-estimate.json"), encoding="utf-8") as _fh:
    EXAMPLE = json.load(_fh)

SCOPE = {
    "version": 1,
    "requirements": [
        {"id": "R1", "text": "Governed metric views for retail KPIs", "class": "Core", "rows": ["GENIE-MV"]},
        {"id": "R2", "text": "Two Genie agents with benchmarks", "class": "Core", "rows": ["GENIE-AGENT", "GENIE-BENCH"]},
        {"id": "R3", "text": "Power BI retirement", "class": "Optional"},
        {"id": "R4", "text": "Workspace networking", "class": "Customer-owned"},
    ],
    "drivers": [
        {"id": "D1", "name": "metric views", "tier": "metric_views", "count": 5, "status": "Evidenced", "source": "RFP p.2"},
        {"id": "D2", "name": "genie agents", "tier": "genie_agents", "count": 2, "status": "Evidenced", "source": "RFP p.3"},
    ],
}


def ids(findings, sev="ERROR"):
    return {f["rule_id"] for f in findings if f["severity"] == sev}


def run(m, **kw):
    return vs.run(m, skill_dir=ROOT, **kw)


class TestScope(unittest.TestCase):
    def setUp(self):
        self.m = copy.deepcopy(EXAMPLE)
        self.m["scope"] = copy.deepcopy(SCOPE)

    def test_example_with_scope_passes(self):
        self.assertEqual(ids(run(self.m)), set())
        self.assertNotIn("SCOPE-SETUP", ids(run(self.m), "WARNING"))

    def test_full_validator_still_clean(self):
        self.assertEqual(ids(ve.run(self.m, skill_dir=ROOT)), set())

    def test_no_scope_warns_for_a3(self):
        self.m.pop("scope")
        self.assertIn("SCOPE-SETUP", ids(run(self.m), "WARNING"))

    def test_core_unmapped(self):
        self.m["scope"]["requirements"].append({"id": "R9", "text": "Row-level security", "class": "Core"})
        self.assertIn("SCOPE-CORE", ids(run(self.m)))

    def test_core_by_r_number_trace(self):
        self.m["scope"]["requirements"].append({"id": "R9", "text": "Row-level security", "class": "Core"})
        self.m["rows"][2]["trace"] = "GENIE-MV R9"
        self.assertNotIn("SCOPE-CORE", ids(run(self.m)))

    def test_customer_owned_with_hours(self):
        self.m["rows"][1]["trace"] = "GENIE-READY R4"
        self.assertIn("SCOPE-OWNER", ids(run(self.m)))

    def test_tier_undersized(self):
        self.m["scope"]["drivers"][0]["count"] = 40          # 16 + 8 x ceil(35/10) = 48 h minimum; row carries 32 h
        f = run(self.m)
        self.assertIn("SCOPE-TIER", ids(f))
        self.assertTrue(any("48" in x["message"] for x in f if x["rule_id"] == "SCOPE-TIER"))

    def test_tier_override(self):
        self.m["scope"]["drivers"][0].update({"count": 40, "override_reason": "views generated from a template"})
        self.assertNotIn("SCOPE-TIER", ids(run(self.m)))
        self.assertIn("SCOPE-TIER", ids(run(self.m), "WARNING"))

    def test_count_missing(self):
        self.m["scope"]["drivers"][0]["count"] = None
        self.assertIn("SCOPE-COUNT", ids(run(self.m), "WARNING"))

    def test_assumed_count_needs_assumption(self):
        self.m["scope"]["drivers"][1].update({"status": "Assumed", "name": "zz-agents"})
        self.assertIn("SCOPE-COUNT", ids(run(self.m), "WARNING"))

    def test_wave_without_row(self):
        self.m["scope"]["waves"] = [{"id": "W1", "name": "Retail", "trace": "GENIE-WAVE-1"}]
        self.assertIn("SCOPE-WAVE", ids(run(self.m)))

    def test_advisory_double_discount(self):
        self.m["rows"][1]["sizing"] = {"basis": "advisory", "factor": 0.5}
        self.assertIn("ADV-DOUBLE", ids(run(self.m), "WARNING"))

    def test_full_value_row_discounted(self):
        self.m["rows"][6]["sizing"] = {"basis": "hands-on", "factor": 0.5}   # GENIE-KT
        self.assertIn("ADV-DOUBLE", ids(run(self.m), "WARNING"))

    def test_mode_f_downgrades(self):
        self.m["scope"]["requirements"].append({"id": "R9", "text": "x", "class": "Core"})
        f = run(self.m, mode="F")
        self.assertNotIn("SCOPE-CORE", ids(f)); self.assertIn("SCOPE-CORE", ids(f, "WARNING"))

    def test_benchmark_quality(self):
        bench = [{"id": "ENG-90", "archetype": "A3", "domain": ["GENIE"], "fde_hours": 200, "source_type": "scoping-sheet"}]
        self.assertIn("CAL-QUALITY", ids(run(self.m, bench=bench), "WARNING"))
        bench.append({"id": "ENG-91", "archetype": "A3", "domain": ["GENIE"], "fde_hours": 210, "source_type": "actuals"})
        self.assertNotIn("CAL-QUALITY", ids(run(self.m, bench=bench), "WARNING"))


class TestProgramme(unittest.TestCase):
    """Synthetic A6 regression for the v3.2 under-sizing pattern (10-month, 9-wave programme first sized at ~520 h)."""
    def _programme(self, da=0, waves_with_rows=9, gate=54):
        weeks = 40
        def row(ws, tr, h):
            wk = [0] * weeks
            per, k = h, 0
            while per > 0:
                wk[k % weeks] += min(4, per); per -= min(4, per); k += 1
            return {"workstream": ws, "phase": "Advisory", "activity": tr, "sub_activities": "x", "deliverable": "1 review note",
                    "effort": "Advisory", "resource": "FDE", "trace": tr, "weeks": wk}
        rows = [row("Design authority", "A6-DA", da)] if da else []
        rows += [row(f"Wave {i}", f"DE-WAVE-{i}", 40) for i in range(1, waves_with_rows + 1)]
        rows.append(row("Gates", "A6-GATE", gate))
        m = {"meta": {"archetype": "A6", "packs": ["DE"], "mode": "A", "duration_weeks": weeks}, "rows": rows,
             "scope": {"duration_weeks": weeks, "waves": [{"id": f"W{i}", "trace": f"DE-WAVE-{i}"} for i in range(1, 10)]}}
        return m

    def test_missing_design_authority_and_waves(self):
        f = vs.run(self._programme(da=0, waves_with_rows=6), skill_dir=ROOT)
        self.assertIn("SCOPE-DUR", ids(f)); self.assertIn("SCOPE-WAVE", ids(f))

    def test_sized_programme_passes(self):
        f = vs.run(self._programme(da=120), skill_dir=ROOT)
        self.assertNotIn("SCOPE-DUR", ids(f)); self.assertNotIn("SCOPE-WAVE", ids(f))

    def test_gate_hours_per_wave(self):
        self.assertIn("SCOPE-WAVE", ids(vs.run(self._programme(da=120, gate=12), skill_dir=ROOT), "WARNING"))


class TestTierFileInSync(unittest.TestCase):
    """volume-tiers.yaml must match references/hour-heuristics.md §1b for the rows with a plain numeric pattern."""
    def test_sync(self):
        with open(os.path.join(ROOT, "references", "hour-heuristics.md"), encoding="utf-8") as fh:
            md = fh.read()
        tiers = {t["key"]: t for t in vs.load_tiers(ROOT)["tiers"]}
        checked = 0
        for key, label in (("cdc_tables", "CDC / ERP source tables"), ("metric_views", "Metric views (GENIE-MV)"),
                           ("control_tables", "Metadata framework control tables"), ("gold_products", "Gold data products"),
                           ("outbound_exports", "Outbound exports"), ("streaming_feeds", "Streaming feeds")):
            line = next(l for l in md.splitlines() if l.startswith("| " + label))
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            t = tiers[key]
            self.assertEqual(int(re.match(r"\d+", c[1]).group()), t["base_covers"], key)
            self.assertEqual(int(c[2]), t["handson_base"], key)
            self.assertEqual([int(x) for x in re.findall(r"\d+", c[3])[:2]], [t["handson_per_block"], t["block"]], key)
            self.assertEqual([int(x) for x in re.findall(r"\d+", c[4])[:2]], [t["advisory_base"], t["advisory_per_block"]], key)
            checked += 1
        self.assertEqual(checked, 6)

    def test_formula(self):
        t = {x["key"]: x for x in vs.load_tiers(ROOT)["tiers"]}["cdc_tables"]
        self.assertEqual(vs.tier_hours(t, 153, False), 60)    # 24 + 12 x ceil(128 / 50)
        self.assertEqual(vs.tier_hours(t, 15, False), 24)
        self.assertEqual(vs.tier_hours(t, 153, True), 25)     # 10 + 5 x 3


if __name__ == "__main__":
    unittest.main()
