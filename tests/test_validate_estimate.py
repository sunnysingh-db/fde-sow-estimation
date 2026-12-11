"""Regression tests for render/validate_estimate.py and the xlsx round trip.
Run from the skill root (or a working copy with the same layout: render/, benchmarks/, clauses/, migration/reference/, tests/):
    python -m unittest tests.test_validate_estimate -v
"""
import copy, json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "render"))
import validate_estimate as ve  # noqa: E402

with open(os.path.join(ROOT, "render", "example-estimate.json"), encoding="utf-8") as _fh:
    EXAMPLE = json.load(_fh)


def ids(findings, sev="ERROR"):
    return {f["rule_id"] for f in findings if f["severity"] == sev}


def run(m, **kw):
    return ve.run(m, skill_dir=ROOT, **kw)


class TestValidator(unittest.TestCase):
    def setUp(self):
        self.m = copy.deepcopy(EXAMPLE)

    def test_example_passes(self):
        self.assertEqual(ids(run(self.m)), set())

    def test_rsa_term(self):
        self.m["rows"][0]["sub_activities"] += " RSA hours included"
        self.assertIn("GUARD-TERM", ids(run(self.m)))

    def test_devin_term(self):
        self.m["assumptions"][0] += " Devin assists."
        self.assertIn("GUARD-TERM", ids(run(self.m)))

    def test_customer_leak(self):
        self.m["background"] = "Same pattern as Swiggy."
        self.assertIn("GUARD-LEAK", ids(run(self.m)))

    def test_own_group_not_leak(self):
        self.m["meta"]["customer"] = "Aditya Birla Capital"
        self.m["background"] = "Aditya Birla Capital and Aditya Birla Sun Life AMC share a group platform."
        self.assertNotIn("GUARD-LEAK", ids(run(self.m)))

    def test_markdown_leak(self):
        self.assertIn("GUARD-LEAK", ids(run(self.m, md_texts={"scoping_md": "Reference: Freshworks agent."})))

    def _mig(self):
        rows = self.m["rows"]
        base = rows[0]
        for rid in ve.MIG_REQUIRED:
            r = copy.deepcopy(base); r.update({"workstream": "05 Migration – Redshift", "activity": rid, "trace": rid,
                                               "sub_activities": "Conversion accelerated with Genie Migrate", "weeks": [0] * 6})
            rows.insert(-2, r)
        self.m["meta"]["migration_sources"] = ["Amazon Redshift"]

    def test_mig_complete_passes(self):
        self._mig()
        self.assertNotIn("GUARD-MIG", ids(run(self.m)))

    def test_mig_percentage(self):
        self._mig()
        self.m["rows"][-3]["sub_activities"] = "Genie Migrate converts about 80% automatically"
        self.assertIn("GUARD-MIG", ids(run(self.m)))

    def test_mig_missing_row_and_collapse(self):
        self._mig()
        self.m["rows"] = [r for r in self.m["rows"] if r["trace"] != "MIG-VAL-INCR"]
        for r in self.m["rows"]:
            if r["trace"] == "MIG-VAL-HIST":
                r["trace"] = "MIG-VAL-HIST, MIG-VAL-INCR"
        f = run(self.m)
        self.assertTrue(any("collapsed" in x["message"] for x in f if x["rule_id"] == "GUARD-MIG"))

    def test_mig_genie_migrate_not_named(self):
        self._mig()
        for r in self.m["rows"]:
            r["sub_activities"] = r["sub_activities"].replace("Genie Migrate", "SQL conversion")
        self.assertTrue(any("not named" in x["message"] for x in run(self.m) if x["rule_id"] == "GUARD-MIG"))

    def test_trace_missing(self):
        self.m["rows"][1]["trace"] = ""
        self.assertIn("STRUCT-TRACE", ids(run(self.m)))

    def test_combined_ai_ml_row(self):
        self.m["meta"]["packs"] = ["GENIE", "MLOPS"]
        self.m["rows"][4]["workstream"] = "AI/ML"
        self.assertIn("STRUCT-AI", ids(run(self.m)))

    def test_capacity_breach(self):
        self.m["rows"][0]["weeks"][0] = 45
        self.assertIn("MATH-CAP", ids(run(self.m)))

    def test_buffer_wrong(self):
        self.m["rows"][7]["weeks"] = [0, 0, 0, 0, 8, 8]
        self.assertIn("MATH-BUF", ids(run(self.m)))

    def test_buffer_mode_f_downgraded(self):
        self.m["rows"][7]["weeks"] = [0, 0, 0, 0, 8, 8]
        f = run(self.m, mode="F")
        self.assertNotIn("MATH-BUF", ids(f)); self.assertIn("MATH-BUF", ids(f, "WARNING"))

    def test_missing_category(self):
        self.m["assumptions"] = [a for a in self.m["assumptions"] if not a.startswith("[Network]")]
        self.assertIn("CLAUSE-ASM", ids(run(self.m)))

    def test_benchmark_outlier(self):
        saved = ve.load_benchmarks
        ve.load_benchmarks = lambda d: [{"id": "ENG-9%d" % i, "archetype": "A3", "domain": ["GENIE"], "fde_hours": 100} for i in range(3)]
        try:
            self.assertIn("CAL-BENCH", ids(run(self.m)))
            self.m["meta"]["calibration_override_reason"] = "3 environments, hands-on"
            f = run(self.m)
            self.assertNotIn("CAL-BENCH", ids(f))
            self.assertIn("CAL-BENCH", ids(f, "WARNING"))
        finally:
            ve.load_benchmarks = saved

    def test_scenario_mismatch(self):
        self.m["scenarios"][0]["fde_hours"] += 40
        self.assertIn("SCEN-SUM", ids(run(self.m)))

    def test_platform_not_ready_requires_found_rows(self):
        self.m["meta"]["platform_ready"] = {"workspace": False, "unity_catalog": False}
        self.assertIn("STRUCT-FOUND", ids(run(self.m)))
        f = run(self.m, mode="F")
        self.assertIn("STRUCT-FOUND", ids(f, "WARNING"))

    def test_platform_unknown_and_missing_warns(self):
        self.m["meta"]["platform_ready"] = {"workspace": "unknown", "unity_catalog": True}
        self.assertIn("STRUCT-FOUND", ids(run(self.m), "WARNING"))
        self.m["meta"].pop("platform_ready")
        self.assertIn("STRUCT-FOUND", ids(run(self.m), "WARNING"))

    def test_hms_legacy_requires_upgrade_row(self):
        self.m["meta"]["platform_ready"]["hms_legacy"] = True
        self.assertIn("STRUCT-FOUND", ids(run(self.m)))

    def test_coverage_yaml_supported_sources(self):
        sup = ve.load_supported_sources(ROOT)
        self.assertIn("amazon redshift", sup)
        self.assertIn("informatica powercenter", sup)   # PySpark Beta
        self.assertNotIn("ssis", sup)                     # Private Preview / Planned only
        self.assertNotIn("dbt", sup)                      # TBD

    def test_volumetrics_missing_warns(self):
        self.m["volumetric"] = []
        self.assertIn("VOL-CONFIRM", ids(run(self.m), "WARNING"))


class TestRoundTrip(unittest.TestCase):
    def _rt(self, m):
        d = tempfile.mkdtemp()
        j, x, back = os.path.join(d, "e.json"), os.path.join(d, "e.xlsx"), os.path.join(d, "back.json")
        with open(j, "w") as fh:
            json.dump(m, fh)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "render", "build_estimates_xlsx.py"), j, x], capture_output=True, text=True)
        self.assertIn('"status": "ok"', r.stdout, r.stdout + r.stderr)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "render", "read_estimates_xlsx.py"), x, back], capture_output=True, text=True)
        self.assertIn('"status": "ok"', r.stdout, r.stdout + r.stderr)
        with open(back) as fh:
            return json.load(fh)

    def _same(self, a, b):
        keys = ["workstream", "phase", "activity", "sub_activities", "deliverable", "effort", "resource", "trace", "weeks"]
        self.assertEqual([{k: r[k] for k in keys} for r in a["rows"]], [{k: r[k] for k in keys} for r in b["rows"]])
        self.assertEqual(a["assumptions"], b["assumptions"]); self.assertEqual(a["out_of_scope"], b["out_of_scope"])
        self.assertEqual(a["meta"]["customer"], b["meta"]["customer"])

    def test_round_trip_with_scenarios(self):
        b = self._rt(EXAMPLE)
        self._same(EXAMPLE, b)
        self.assertEqual(EXAMPLE["scenarios"], b["scenarios"])
        self.assertEqual([r.get("scenarios") for r in EXAMPLE["rows"]], [r.get("scenarios") for r in b["rows"]])

    def test_round_trip_without_scenarios(self):
        m = copy.deepcopy(EXAMPLE); m.pop("scenarios")
        for r in m["rows"]:
            r.pop("scenarios", None)
        b = self._rt(m)
        self._same(m, b)
        self.assertFalse(b.get("scenarios"))


if __name__ == "__main__":
    unittest.main()