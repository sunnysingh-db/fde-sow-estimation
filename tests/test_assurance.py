import copy, json, os, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "render"))
import validate_estimate as ve  # noqa: E402
import review_card as rc  # noqa: E402
import ledger  # noqa: E402

EX = json.load(open(os.path.join(ROOT, "render", "example-estimate.json"), encoding="utf-8"))


def rules(m, sev=None):
    return [x["rule_id"] for x in ve.run(m, skill_dir=ROOT) if sev is None or x["severity"] == sev]


class TestLayers(unittest.TestCase):
    def test_derived_layers_example(self):
        L = ve.derive_layers(EX)
        self.assertEqual((L["technical"]["FDE"], L["risk"]["FDE"], L["technical"]["PM"]), (170, 26, 30))

    def test_declared_layers_must_reconcile(self):
        m = copy.deepcopy(EX); m["layers"] = {"technical": {"FDE": 160}}
        self.assertIn("EST-LAYER", rules(m, "ERROR"))
        m["layers"] = {"technical": {"FDE": 170, "PM": 30}, "risk": {"FDE": 26}}
        self.assertNotIn("EST-LAYER", rules(m, "ERROR"))

    def test_floor_row_needs_rationale(self):
        m = copy.deepcopy(EX); r = copy.deepcopy(m["rows"][0]); r.update(layer="floor", sub_activities="")
        m["rows"].append(r)
        self.assertIn("EST-LAYER", rules(m, "WARNING"))


class TestOverridesAndGate(unittest.TestCase):
    def test_override_needs_provenance(self):
        m = copy.deepcopy(EX); m["overrides"] = [{"target": "rows[5]", "before": 48, "after": 40}]
        self.assertIn("EST-OVR", rules(m, "ERROR"))

    def test_material_override_needs_review(self):
        m = copy.deepcopy(EX)
        m["overrides"] = [{"target": "rows[5]", "before": 48, "after": 30, "reason_code": "reuse", "rationale": "agent template reused"}]
        self.assertIn("EST-OVR", rules(m, "WARNING")); self.assertNotIn("EST-OVR", rules(m, "ERROR"))
        m["overrides"][0]["reason_code"] = "because"
        self.assertIn("EST-OVR", rules(m, "ERROR"))

    def test_gate_hash(self):
        m = rc.approve(copy.deepcopy(EX), "Reviewer")
        self.assertNotIn("EST-GATE", rules(m, "ERROR"))
        m["rows"][0]["weeks"][0] += 4
        self.assertIn("EST-GATE", rules(m, "ERROR"))

    def test_gate_revision(self):
        m = rc.approve(copy.deepcopy(EX), "Reviewer"); m["approval"]["revision"] = 0
        self.assertIn("EST-GATE", rules(m, "ERROR"))


class TestContentRules(unittest.TestCase):
    def test_example_has_no_errors(self):
        self.assertEqual(rules(EX, "ERROR"), [])

    def test_capability_and_exit(self):
        m = copy.deepcopy(EX); m["rows"][2].pop("capability"); m["rows"][2]["deliverable"] = "5 certified metric views"
        r = rules(m, "WARNING")
        self.assertIn("DELIV-CAP", r); self.assertIn("DELIV-EXIT", r)
        m = copy.deepcopy(EX); m["rows"][2]["capability"] = "Magic Platform"
        self.assertIn("DELIV-CAP", rules(m, "WARNING"))

    def test_percentile_and_guarantee(self):
        m = copy.deepcopy(EX); m["objective"] = "We guarantee P80 delivery."
        r = rules(m, "WARNING")
        self.assertIn("EST-EVID", r); self.assertIn("EST-SAFE", r)

    def test_assumption_fields(self):
        m = copy.deepcopy(EX); m["key_assumptions"] = [{"id": "KA-9", "text": "x"}]
        self.assertIn("EST-ASSUME", rules(m, "WARNING"))

    def test_tier_edge(self):
        self.assertIn("EST-TIER-EDGE", rules(EX, "INFO"))


class TestCard(unittest.TestCase):
    def test_card_numbers(self):
        md = rc.card(EX, skill_dir=ROOT)
        self.assertIn("196 FDE h + 30 PM h = 226 h over 6 weeks", md)
        self.assertIn("| Technical estimate | 170 | 30 | 200 |", md)
        self.assertIn("| Headroom | 10 | 8 | 8 | 8 | 8 | 2 |", md)
        self.assertIn("6 views instead of 5", md)
        self.assertNotIn("P80", md)

    def test_scenarios_bracket_working(self):
        lo, wk, hi = rc.scenarios(EX, ve.load_policy(ROOT))
        self.assertTrue(lo < wk < hi); self.assertEqual(wk, 170)

    def test_delta_only_changes(self):
        new = copy.deepcopy(EX); new["meta"]["revision"] = 2; new["rows"][4]["weeks"][3] += 8
        md = rc.card(new, prev=EX, skill_dir=ROOT)
        self.assertIn("| 48 | 56 | +8 |", md); self.assertIn("Total 226 → 234 h (+8)", md)
        self.assertNotIn("Build and certify 5 metric views", md)

    def test_cli_approve_refuses_on_error(self):
        import tempfile
        m = copy.deepcopy(EX); m["layers"] = {"technical": {"FDE": 1}}
        p = os.path.join(tempfile.mkdtemp(), "e.json")
        with open(p, "w") as fh:
            json.dump(m, fh)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "render", "review_card.py"), p, "--approve", "X", "--skill-dir", ROOT], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        with open(p) as fh:
            self.assertNotIn("approval", json.load(fh))


class TestLedger(unittest.TestCase):
    def test_record_has_layers_no_names(self):
        rec = ledger.ledger_record(EX, "estimated")
        self.assertEqual((rec["technical_fde_hours"], rec["risk_fde_hours"], rec["total_hours"]), (170, 26, 226))
        self.assertNotIn("Example Bank", json.dumps(rec))

    def test_closeout_checks(self):
        ok = {"engagement_key": "k", "record_type": "closeout", "as_of": "2027-02-01", "fde_hours": 210, "evidence_grade": "B",
              "scope_change": "added", "main_variance_reason": "scope_change"}
        self.assertEqual(ledger.check_closeout(ok), [])
        bad = dict(ok, evidence_grade="E", allocated_by_estimate_share=True, misestimated_activities=[{"activity": "a", "direction": "under"}] * 3)
        self.assertEqual(len(ledger.check_closeout(bad)), 3)


if __name__ == "__main__":
    unittest.main()
