"""Tests for v3.9 Partner rows (validator, workbook round trip, SOW, assemble_estimate). Fictional names only.
Run from the skill root (or a working copy with the same layout):
    python -m unittest tests.test_partner_rows -v
"""
import copy, importlib.util, json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "render"))
import validate_estimate as ve  # noqa: E402

ve.load_customer_names = lambda skill_dir: {"Northwind Traders", "Fabrikam"}  # fictional blocklist (as in test_validate_estimate)


def _load(name):
    with open(os.path.join(ROOT, "render", name), encoding="utf-8") as fh:
        return json.load(fh)


EXAMPLE, PARTNER = _load("example-estimate.json"), _load("example-estimate-partner.json")
HAS_XL = importlib.util.find_spec("openpyxl") is not None
HAS_DOCX = importlib.util.find_spec("docx") is not None and importlib.util.find_spec("matplotlib") is not None


def run(m):
    return ve.run(m, skill_dir=ROOT)


def rules(f, sev=None):
    return {x["rule_id"] for x in f if sev is None or x["severity"] == sev}


def sold(m):
    m = copy.deepcopy(m)
    m["meta"]["partner_sold_by_databricks"] = True
    m["rates"]["Partner"] = 60
    for r in m["rows"]:
        if r["resource"] == "Partner":
            r["sold_by"] = "databricks"
    return m


class TestPartnerRows(unittest.TestCase):
    def setUp(self):
        self.m = copy.deepcopy(PARTNER)

    def test_1_partner_example_validates_buffer_and_capacity_fde_only(self):
        f = run(self.m)
        self.assertEqual(rules(f, "ERROR"), set())
        self.assertFalse(rules(f) & {"PARTNER-ROW", "PARTNER-LEAK", "MATH-BUF", "MATH-CAP"})
        sized, buf, pm, partner = ve._sizes(self.m, with_partner=True)
        self.assertEqual((sized, buf, pm, partner), (186, 28, 30, 120))
        self.assertEqual(buf, round(0.15 * sized))  # buffer = 15 % of FDE only
        n = len(self.m["rows"][0]["weeks"])
        fde_wk = [sum(r["weeks"][k] for r in self.m["rows"] if r["resource"] == "FDE") for k in range(n)]
        all_wk = [sum(r["weeks"][k] for r in self.m["rows"]) for k in range(n)]
        cap = self.m["meta"]["pace_hpw"] * self.m["meta"].get("fde_count", 1)
        self.assertTrue(all(x <= cap for x in fde_wk))
        self.assertTrue(any(x > cap for x in all_wk))  # would breach capacity if partner hours counted

    def test_2_missing_partner_role_warns(self):
        for r in self.m["rows"]:
            if r["resource"] == "Partner":
                r.pop("partner_role", None)
                break
        f = run(self.m)
        self.assertIn("PARTNER-ROW", rules(f, "WARNING"))
        self.assertNotIn("PARTNER-ROW", rules(f, "ERROR"))

    def test_3_fde_row_describing_partner_build_is_leak(self):
        r = next(r for r in self.m["rows"] if r["resource"] == "FDE" and r["effort"] == "Hands-on")
        r["sub_activities"] = "Partner engineers convert 12 pipelines; partner builds the tests"
        r["hands_on_by"] = "Databricks"
        self.assertIn("PARTNER-LEAK", rules(run(self.m), "ERROR"))

    @unittest.skipUnless(HAS_XL, "openpyxl not installed")
    def test_4_xlsx_round_trip_lossless(self):
        import build_estimates_xlsx as bx, read_estimates_xlsx as rx
        for m in (self.m, sold(self.m)):
            with tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, "p.xlsx")
                bx.build(copy.deepcopy(m), p)
                self.assertEqual(bx.self_check(m, p), [])
                back, _ = rx.read(p)
            self.assertEqual(bx.totals(back), bx.totals(m))
            for k in ("fde_hours", "pm_hours", "partner_hours", "databricks_total_hours", "programme_hours"):
                self.assertEqual(bx.totals(back)[k], bx.totals(m)[k], k)
            a = [(r["activity"], r.get("partner_role"), r.get("sold_by"), r["sub_activities"]) for r in m["rows"] if r["resource"] == "Partner"]
            b = [(r["activity"], r.get("partner_role"), r.get("sold_by"), r["sub_activities"]) for r in back["rows"] if r["resource"] == "Partner"]
            self.assertEqual(a, b)
            self.assertEqual(back["meta"].get("partner_sold_by_databricks"), m["meta"].get("partner_sold_by_databricks"))
            self.assertEqual(back["rates"].get("Partner"), m["rates"].get("Partner"))

    @unittest.skipUnless(HAS_DOCX, "python-docx / matplotlib not installed")
    def test_5_sow_partner_text(self):
        import contextlib, io
        import build_sow_docx as sd
        from docx import Document

        def text(m):
            with tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, "s.docx")
                with contextlib.redirect_stdout(io.StringIO()):
                    sd.to_docx(copy.deepcopy(m), p)
                self.assertEqual(sd.self_check(m, p), [])
                doc = Document(p)
                t = "\n".join(x.text for x in doc.paragraphs)
                for tb in doc.tables:
                    for row in tb.rows:
                        t += "\n" + " | ".join(c.text for c in row.cells)
            return t
        t_not, t_sold = text(self.m), text(sold(self.m))
        self.assertIn("outside the Databricks fee", t_not)
        self.assertNotIn("partner resources under FDE direction", t_not)
        self.assertIn("Data Engineer (partner resources under FDE direction)", t_sold)
        self.assertIn("Partner (sold by Databricks)", t_sold)
        for t in (t_not, t_sold):
            self.assertNotIn("Databricks engineers", t)
            self.assertNotRegex(t, r"\bRSA\b")

    def test_6_old_example_unchanged(self):
        m = copy.deepcopy(EXAMPLE)
        f = run(m)
        self.assertEqual(rules(f, "ERROR"), set())
        self.assertFalse(rules(f) & {"PARTNER-ROW", "PARTNER-LEAK"})
        self.assertEqual(ve.check_partner(m), [])
        sized, buf, pm, partner = ve._sizes(m, with_partner=True)
        self.assertEqual((sized + buf, pm, partner), (196, 30, 0))
        if HAS_XL:
            import build_estimates_xlsx as bx
            t = bx.totals(m)
            self.assertEqual((t["fde_hours"], t["pm_hours"], t["total_hours"], t["cost"]), (196, 30, 226, 35412.5))
            self.assertNotIn("partner_hours", t)

    def test_7_assemble_three_rows_matches_validator(self):
        tool = os.path.join(ROOT, "render", "assemble_estimate.py")

        def call(*a):
            return subprocess.run([sys.executable, tool, *a], capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as d:
            est = os.path.join(d, "est.json")
            self.assertEqual(call("init", est, "--customer", "Example Retail", "--use-case", "Partner test").returncode, 0)
            fde = {"workstream": "01 Build", "phase": "Build", "activity": "Direct and review partner pipelines", "sub_activities": "Pattern and review",
                   "deliverable": "1 pattern", "effort": "Advisory", "resource": "FDE", "trace": "DE-REVIEW", "weeks": [10, 10, 0]}
            par = {"workstream": "01 Build", "phase": "Build", "activity": "Build pipelines", "sub_activities": "Build under FDE direction and review",
                   "deliverable": "4 pipelines", "effort": "Hands-on", "resource": "Partner", "trace": "DE-PIPE", "weeks": [0, 20, 20]}
            buf = {"workstream": "99 Buffer", "phase": "Buffer", "activity": "Risk buffer", "sub_activities": "15% of FDE",
                   "deliverable": "", "effort": "Buffer", "resource": "FDE", "trace": "", "weeks": [0, 0, 3]}
            no_role = call("add-row", est, json.dumps(par))
            self.assertNotEqual(no_role.returncode, 0)
            self.assertIn("partner_role", no_role.stdout + no_role.stderr)
            par["partner_role"] = "Solution Engineer"
            for r in (fde, par, buf):
                self.assertEqual(call("add-row", est, json.dumps(r)).returncode, 0)
            s = json.loads(call("summary", est).stdout)
            with open(est, encoding="utf-8") as fh:
                m = json.load(fh)
        sized, b, pm, partner = ve._sizes(m, with_partner=True)
        self.assertEqual(s["rows"], 3)
        self.assertEqual((s["sized_fde"], s["buffer"], s["pm"], s["partner"]), (sized, b, pm, partner))
        self.assertEqual(s["partner_by_week"], [0, 20, 20])
        self.assertEqual(s["fde_by_week"], [10, 10, 3])
        self.assertEqual(s["databricks_total"], sized + b + pm)
        self.assertEqual(s["buffer_expected_15pct"], b)


if __name__ == "__main__":
    unittest.main()
