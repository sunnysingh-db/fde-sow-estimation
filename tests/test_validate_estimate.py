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


# Leak tests use a fictional blocklist so no real customer name is hard-coded in tests; the real list is data
# (benchmarks/mapping-internal.md), checked separately by test_mapping_names_load.
FICTIONAL_NAMES = {"Northwind Traders", "Contoso Group Insurance", "Fabrikam"}
_real_loader = ve.load_customer_names
ve.load_customer_names = lambda skill_dir: set(FICTIONAL_NAMES)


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
        self.m["background"] = "Same pattern as Northwind Traders."
        self.assertIn("GUARD-LEAK", ids(run(self.m)))

    def test_own_group_not_leak(self):
        self.m["meta"]["customer"] = "Contoso Group Capital"
        self.m["background"] = "Contoso Group Capital and Contoso Group Insurance share a group platform."
        self.assertNotIn("GUARD-LEAK", ids(run(self.m)))

    def test_markdown_leak(self):
        self.assertIn("GUARD-LEAK", ids(run(self.m, md_texts={"scoping_md": "Reference: Northwind Traders agent."})))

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
        ve.load_benchmarks = lambda d: [{"id": "ENG-9%d" % i, "archetype": "A3", "domain": ["GENIE"], "workstreams": 4, "weeks": 6, "fde_hours": 100} for i in range(3)]
        try:
            self.assertIn("CAL-BENCH", ids(run(self.m)))
            self.m["meta"]["calibration_override_reason"] = "3 environments, hands-on"
            f = run(self.m)
            self.assertNotIn("CAL-BENCH", ids(f))
            self.assertIn("CAL-BENCH", ids(f, "WARNING"))
        finally:
            ve.load_benchmarks = saved

    def test_benchmark_smaller_scale_excluded(self):
        # v3.2: same-archetype benchmarks with fewer than half the workstreams (or under half the weeks) are not comparables
        saved = ve.load_benchmarks
        ve.load_benchmarks = lambda d: [{"id": "ENG-9%d" % i, "archetype": "A3", "domain": ["GENIE"], "workstreams": 1, "weeks": 2, "fde_hours": 100} for i in range(3)]
        try:
            f = run(self.m)
            self.assertNotIn("CAL-BENCH", ids(f))
            self.assertTrue(any("excluded as smaller scale" in x["message"] for x in f if x["rule_id"] == "CAL-BENCH"))
        finally:
            ve.load_benchmarks = saved

    def _programme(self, hpw):
        # 20-week A6 programme: every FDE row spread evenly; buffer kept at 15% of sized
        self.m["meta"]["archetype"] = "A6"
        self.m["meta"]["pace_hpw"] = 40
        for r in self.m["rows"]:
            r["weeks"] = [0] * 20
        fde_rows = [r for r in self.m["rows"] if r["resource"] == "FDE" and r["effort"] != "Buffer"]
        per_row = max(1, round(hpw * 20 / 1.15 / len(fde_rows) / 20))
        for r in fde_rows:
            r["weeks"] = [per_row] * 20
        sized = per_row * 20 * len(fde_rows)
        buf = next(r for r in self.m["rows"] if r["effort"] == "Buffer")
        b = round(sized * 0.15); buf["weeks"] = [b // 20 + (1 if k < b % 20 else 0) for k in range(20)]
        for r in self.m["rows"]:
            if r["resource"] == "PM":
                r["weeks"] = [2] * 20
        self.m.pop("scenarios", None)
        for r in self.m["rows"]:
            r.pop("scenarios", None)

    def test_duration_floor_a6_error(self):
        self._programme(hpw=8)
        self.assertIn("MATH-FLOOR", ids(run(self.m)))

    def test_duration_floor_passes_at_sustained_pace(self):
        self._programme(hpw=24)
        f = run(self.m)
        self.assertNotIn("MATH-FLOOR", ids(f)); self.assertNotIn("MATH-FLOOR", ids(f, "WARNING"))

    def test_duration_floor_override_and_mode_f(self):
        self._programme(hpw=8)
        self.assertIn("MATH-FLOOR", ids(run(self.m, mode="F"), "WARNING"))
        self.m["meta"]["floor_override_reason"] = "Customer funds office hours only"
        f = run(self.m)
        self.assertNotIn("MATH-FLOOR", ids(f)); self.assertIn("MATH-FLOOR", ids(f, "WARNING"))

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

class TestLeakData(unittest.TestCase):
    def test_mapping_names_load(self):
        names = _real_loader(ROOT)
        if not os.path.exists(os.path.join(ROOT, "benchmarks", "mapping-internal.md")):
            self.skipTest("mapping-internal.md not present (render bundle): leak blocklist not loaded")
        self.assertTrue(names, "mapping-internal.md present but no customer names parsed")


class TestLayout36(unittest.TestCase):
    """v3.6 workbook: Overview first, Gantt linked to Estimation, Hands-on by column, layout marker; legacy-safe reads."""
    def _build(self, m):
        from openpyxl import load_workbook
        import build_estimates_xlsx as bx
        x = os.path.join(tempfile.mkdtemp(), "e.xlsx")
        bx.build(m, x)
        return x, load_workbook(x)

    def test_tabs_and_marker(self):
        x, wb = self._build(copy.deepcopy(EXAMPLE))
        self.assertEqual(wb.sheetnames[:6], ["Overview", "Assumptions & OOS", "Estimation", "Gantt Chart", "Volumetric", "Pricing"])
        self.assertEqual(json.loads(wb["_meta"].cell(1, 1).value)["layout_version"], "3.6")

    def test_gantt_linked(self):
        x, wb = self._build(copy.deepcopy(EXAMPLE))
        v = wb["Gantt Chart"].cell(4, 4).value
        self.assertTrue(str(v).startswith("=IF(Estimation!"), v)

    def test_rate_single_source(self):
        x, wb = self._build(copy.deepcopy(EXAMPLE))
        es = wb["Estimation"]
        heads = [es.cell(3, c).value for c in range(1, es.max_column + 1)]
        self.assertNotIn("Totals", heads)
        self.assertEqual(es.cell(4, heads.index("Rate") + 1).value, "=Pricing!$B$2")

    def test_hands_on_by_default_and_round_trip(self):
        import read_estimates_xlsx as rx
        m = copy.deepcopy(EXAMPLE); m["meta"]["partner"] = "Example Partner"
        m["rows"][0]["hands_on_by"] = "Customer"
        x, _ = self._build(m)
        back, _w = rx.read(x)
        by = [r.get("hands_on_by") for r in back["rows"]]
        self.assertEqual(by[0], "Customer")
        adv = [r.get("hands_on_by") for r, o in zip(back["rows"], m["rows"]) if o["effort"] == "Advisory" and o["resource"] == "FDE"]
        self.assertTrue(adv and all(a == "Example Partner" for a in adv), adv)
        self.assertEqual(sum(sum(r["weeks"]) for r in back["rows"]), sum(sum(r["weeks"]) for r in m["rows"]))
        self.assertNotIn("layout_version", back)


if __name__ == "__main__":
    unittest.main()
