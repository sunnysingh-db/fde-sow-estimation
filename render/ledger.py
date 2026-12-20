"""Estimate ledger and close-out records (v3.7) — fde-sow-estimation, modules/feedback-loop.md.

Builds flat, customer-name-free records the assistant appends to the shared Unity Catalog tables named in
config (feedback.ledger_table, feedback.actuals_table). This script never writes to a table itself.

Usage:
  python ledger.py estimate.json --stage estimated|approved|offered|signed      -> one estimate_ledger JSON line
  python ledger.py --closeout closeout.json                                     -> validated actuals JSON line
Stdlib only. Import: ledger_record(m, stage), check_closeout(c) -> list of problems.
"""
import datetime, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import validate_estimate as ve  # noqa: E402

STAGES = ("estimated", "approved", "offered", "signed")


def engagement_key(meta):
    raw = f"{meta.get('customer', '')}|{meta.get('use_case', '')}".strip().lower()
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def ledger_record(m, stage, recorded_by=None):
    if stage not in STAGES:
        raise ValueError(f"stage must be one of {STAGES}")
    meta = m.get("meta", {})
    lay = ve.derive_layers(m)
    rec = {"engagement_key": engagement_key(meta), "salesforce_project_id": meta.get("salesforce_project_id"),
           "stage": stage, "revision": meta.get("revision", meta.get("version", 1)), "recorded_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "recorded_by": recorded_by, "archetype": meta.get("archetype"), "packs": ",".join(meta.get("packs") or []),
           "region": meta.get("region"), "funding": meta.get("funding"), "fde_count": meta.get("fde_count"),
           "weeks": max((k + 1 for r in m.get("rows", []) for k, x in enumerate(r.get("weeks", [])) if x), default=0),
           "snapshot_sha256": ve.snapshot_hash(m), "approved": bool(m.get("approval")),
           "overrides": len(m.get("overrides") or []), "unconfirmed_assumptions": sum(1 for a in (m.get("key_assumptions") or []) if a.get("status") != "confirmed")}
    for l in ve.LAYERS:
        for role in ("FDE", "PM"):
            rec[f"{l}_{role.lower()}_hours"] = lay[l][role]
    rec["total_hours"] = sum(lay[l][r] for l in ve.LAYERS for r in ("FDE", "PM"))
    return rec


def check_closeout(c):
    with open(os.path.join(HERE, "closeout.schema.json"), encoding="utf-8") as fh:
        sch = json.load(fh)
    p = []
    for k in sch["required"]:
        if c.get(k) in (None, ""):
            p.append(f"missing {k}")
    for k, spec in sch["properties"].items():
        if k in c and "enum" in spec and c[k] not in spec["enum"]:
            p.append(f"{k}={c[k]!r} not in {spec['enum']}")
    if len(c.get("misestimated_activities") or []) > 2:
        p.append("at most 2 misestimated_activities")
    if c.get("evidence_grade") == "E":
        p.append("grade E (signed SOW hours) is a commercial reference, not actuals")
    if c.get("allocated_by_estimate_share"):
        p.append("actuals allocated to workstreams by estimate shares are not evidence")
    return p


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("estimate", nargs="?"); ap.add_argument("--stage"); ap.add_argument("--closeout"); ap.add_argument("--by")
    a = ap.parse_args(argv)
    if a.closeout:
        with open(a.closeout, encoding="utf-8") as fh:
            c = json.load(fh)
        p = check_closeout(c)
        if p:
            print("invalid close-out: " + "; ".join(p)); return 1
        print(json.dumps(c)); return 0
    with open(a.estimate, encoding="utf-8") as fh:
        m = json.load(fh)
    print(json.dumps(ledger_record(m, a.stage or "estimated", a.by)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
