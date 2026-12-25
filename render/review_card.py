"""Sizing and commercial review card (v3.7; v3.9 adds a "partner hands-on (not FDE)" layer line) — fde-sow-estimation, SKILL.md §9.1.

Deterministic Markdown card rendered from estimate.json BEFORE any .xlsx / .docx. The assistant shows it,
the user changes drivers (not hours), and the approved revision is the only one the renderers accept (EST-GATE).

Usage:
  python review_card.py estimate.json [--prev previous.json] [--skill-dir DIR] [--out card.md]
  python review_card.py estimate.json --approve "<name>"      # writes approval{revision, snapshot_sha256} in place
  --prev: delta review (changed rows, totals impact, new findings only).
Stdlib only. Import: card(m, prev=None, skill_dir=None) -> str; approve(m, by) -> m.
"""
import datetime, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import validate_estimate as ve  # noqa: E402


def _h(x):
    return f"{x:,.0f}" if abs(x - round(x)) < 0.05 else f"{x:,.1f}"


def _rowh(r):
    return float(sum((x or 0) for x in r.get("weeks", [])))


def _weeks(m):
    rows = m.get("rows", [])
    n = len(rows[0].get("weeks", [])) if rows else 0
    return max((k + 1 for k in range(n) if any((r["weeks"][k] or 0) for r in rows)), default=0)


def scenarios(m, pol):
    """Favourable / working / adverse technical FDE hours: rows[].range when given, else policy factors."""
    fac = pol.get("scenario_factors") or {}
    lo = wk = hi = 0.0
    for r in m.get("rows", []):
        if r.get("resource") != "FDE" or ve.row_layer(r) != "technical" or r.get("effort") == "Conditional":
            continue
        h = _rowh(r)
        rg = r.get("range") or {}
        f = fac.get(r.get("effort"), [1.0, 1.0])
        lo += float(rg.get("low", h * f[0])); wk += h; hi += float(rg.get("high", h * f[1]))
    return math.floor(lo), wk, math.ceil(hi)


def sensitivity(m, skill_dir):
    """One-at-a-time swings: tier next-unit cliffs, row ranges, and assumption impacts; top 5."""
    out = []
    try:
        import validate_scope as vs
        tiers = {t["key"]: t for t in (vs.load_tiers(skill_dir).get("tiers") or [])}
    except Exception:
        vs, tiers = None, {}
    for r in m.get("rows", []):
        sz = r.get("sizing") or {}
        t = tiers.get(sz.get("tier"))
        if t and sz.get("count") is not None:
            adv = sz.get("basis") == "advisory"
            c = float(sz["count"]); h0 = vs.tier_hours(t, c, adv); h1 = vs.tier_hours(t, c + 1, adv)
            if h0 is not None and h1 is not None and h1 > h0:
                out.append((h1 - h0, f"{r['activity']}: {c + 1:g} {t.get('unit', 'units')} instead of {c:g}", f"+{_h(h1 - h0)} FDE h (tier boundary)"))
        rg = r.get("range")
        if rg:
            out.append((float(rg["high"]) - float(rg["low"]), f"{r['activity']}: adverse vs favourable", f"{_h(rg['low'])}–{_h(rg['high'])} FDE h"))
    for a in m.get("key_assumptions") or []:
        if a.get("status") != "confirmed" and a.get("hours_impact"):
            out.append((float(a["hours_impact"]), f"{a.get('id')} false: {a.get('text')}", a.get("if_false", f"+{a['hours_impact']} h")))
    return sorted(out, key=lambda x: -x[0])[:5]


def _status(f):
    if any(x["severity"] == "ERROR" for x in f):
        return "RED — fix the errors before approval"
    if any(x["severity"] == "WARNING" for x in f):
        return "AMBER — review the flagged items"
    return "GREEN"


def card(m, prev=None, skill_dir=None, findings=None):
    skill_dir = skill_dir or os.path.dirname(HERE)
    pol = ve.load_policy(skill_dir)
    f = findings if findings is not None else ve.run(m, skill_dir=skill_dir)
    meta, rows = m.get("meta", {}), m.get("rows", [])
    lay = ve.derive_layers(m)
    nweeks = _weeks(m) or 1
    rev = meta.get("revision", meta.get("version", 1))
    if prev is not None:
        return delta(prev, m, f, skill_dir)
    tot = {r: sum(lay[l][r] for l in lay) for r in ("FDE", "PM")}
    L = [f"### Sizing and commercial review — {meta.get('customer', '')} {meta.get('use_case', '')} · revision {rev}", "",
         f"**Proposed allocation: {_h(tot['FDE'])} FDE h + {_h(tot['PM'])} PM h = {_h(tot['FDE'] + tot['PM'])} h over {nweeks} weeks.** "
         f"Archetype {meta.get('archetype', '?')}, {meta.get('funding', '')}. Status: {_status(f)}.", "",
         "**1. Estimate layers** (each layer kept separately; calibration uses the technical layer only)", "",
         "| Layer | FDE h | PM h | Total h |", "|---|---|---|---|"]
    names = {"technical": "Technical estimate", "risk": "Risk allowance (buffer)", "floor": "Commercial minimum uplift", "negotiated": "Negotiated adjustment"}
    for k in ve.LAYERS:
        if k in ("technical", "risk") or lay[k]["FDE"] or lay[k]["PM"]:
            L.append(f"| {names[k]} | {_h(lay[k]['FDE'])} | {_h(lay[k]['PM'])} | {_h(lay[k]['FDE'] + lay[k]['PM'])} |")
    L.append(f"| **Proposed allocation** | **{_h(tot['FDE'])}** | **{_h(tot['PM'])}** | **{_h(tot['FDE'] + tot['PM'])}** |")
    ptot = sum(_rowh(r) for r in rows if r.get("resource") == "Partner" and r.get("effort") != "Conditional")
    if ptot:  # v3.9: own layer line; never in FDE totals, scenarios or buffer
        sold = bool(meta.get("partner_sold_by_databricks"))
        L.append(f"| Partner hands-on (not FDE){' — sold by Databricks' if sold else ' — outside the Databricks fee'} | — | — | {_h(ptot)} |")
    lo, wk, hi = scenarios(m, pol)
    alloc = lay["technical"]["FDE"] + lay["risk"]["FDE"]
    L += ["", f"Engineering scenarios for technical FDE hours (not probabilities): favourable {_h(lo)} · working {_h(wk)} · adverse {_h(hi)}. "
          + (f"Adverse exceeds technical + risk ({_h(alloc)} h) by {_h(hi - alloc)} h." if hi > alloc else f"Adverse fits within technical + risk ({_h(alloc)} h)."), "",
          "**2. What is being estimated**", "", "| Workstream | Activity | Capability | Basis | FDE h |", "|---|---|---|---|---|"]
    for r in rows:
        if r.get("resource") == "FDE" and ve.row_layer(r) == "technical" and r.get("effort") != "Conditional":
            sz = r.get("sizing") or {}
            basis = " ".join(str(x) for x in (sz.get("basis") or r.get("effort"), f"{sz['count']:g} × {sz['tier']}" if sz.get("tier") and sz.get("count") is not None else "") if x)
            L.append(f"| {r.get('workstream', '')} | {r['activity']} | {r.get('capability', '—')} | {basis} | {_h(_rowh(r))} |")
    oos = m.get("out_of_scope") or []
    if oos:
        L += ["", "Excluded: " + "; ".join(str(x).rstrip(". ") for x in oos[:6]) + (" …" if len(oos) > 6 else "")]
    ka = m.get("key_assumptions") or []
    L += ["", "**3. Assumptions that move the hours**", ""]
    if ka:
        L += ["| ID | Assumption | Owner | Status | If false |", "|---|---|---|---|---|"]
        L += [f"| {a.get('id', '')} | {a.get('text', '')} | {a.get('owner', '—')} | {a.get('status', '—')} | {a.get('if_false', '—')} |" for a in ka]
    else:
        L.append("No key_assumptions recorded — name owner, status and consequence for each material assumption (EST-ASSUME).")
    sens = sensitivity(m, skill_dir)
    L += ["", "**4. What moves the estimate most** (one change at a time)", ""]
    L += [f"{k}. {d} → {v}" for k, (_, d, v) in enumerate(sens, 1)] or ["No tiered counts, ranges or unconfirmed assumptions to rank."]
    prof = pol.get("phase_profile") or {}
    tech = lay["technical"]["FDE"] or 1
    ph = {}
    for r in rows:
        if r.get("resource") == "FDE" and ve.row_layer(r) == "technical" and r.get("effort") != "Conditional":
            ph[r.get("phase", "")] = ph.get(r.get("phase", ""), 0) + _rowh(r)
    L += ["", "**5. Phase shape** (diagnostic only, never a target)", ""]
    parts = []
    for p, h in ph.items():
        pct = 100 * h / tech; rg = prof.get(p)
        flag = "" if not rg or rg[0] <= pct <= rg[1] else f" (outside {rg[0]}–{rg[1]}%)"
        parts.append(f"{p} {pct:.0f}%{flag}")
    L.append("; ".join(parts))
    cap = float(meta.get("pace_hpw") or 0) * float(meta.get("fde_count") or 1)
    wf = [sum((r["weeks"][k] or 0) for r in rows if r.get("resource") == "FDE" and r.get("effort") != "Conditional") for k in range(nweeks)]
    wp = [sum((r["weeks"][k] or 0) for r in rows if r.get("resource") == "PM") for k in range(nweeks)]
    L += ["", "**6. Weekly load vs capacity**", "", "| Week | " + " | ".join(f"W{k + 1}" for k in range(nweeks)) + " |", "|---|" + "---|" * nweeks,
          "| FDE h | " + " | ".join(_h(x) for x in wf) + " |", "| PM h | " + " | ".join(_h(x) for x in wp) + " |"]
    wpa = [sum((r["weeks"][k] or 0) for r in rows if r.get("resource") == "Partner" and r.get("effort") != "Conditional") for k in range(nweeks)]
    if any(wpa):
        L.append("| Partner h (not FDE) | " + " | ".join(_h(x) for x in wpa) + " |")
    if cap:
        L.append("| Headroom | " + " | ".join(("**" + _h(cap - x) + "**") if x > cap else _h(cap - x) for x in wf) + " |")
    L += ["", "**7. Checks**", ""]
    sev = {s: sum(1 for x in f if x["severity"] == s) for s in ("ERROR", "WARNING", "INFO")}
    L.append(f"Validator: {sev['ERROR']} error, {sev['WARNING']} warning, {sev['INFO']} info.")
    L += [f"* [{x['severity']}] {x['rule_id']}: {x['message']}" for x in f if x["severity"] != "INFO" or x["rule_id"] in ("EST-TIER-EDGE", "CAL-QUALITY")][:10]
    ov = [o for o in (m.get("overrides") or []) if o.get("revision", rev) == rev]
    if ov:
        L += ["", "**Overrides in this revision**", "", "| Target | Before | After | Reason | Rationale |", "|---|---|---|---|---|"]
        L += [f"| {o.get('target')} | {o.get('before')} | {o.get('after')} | {o.get('reason_code')} | {o.get('rationale')} |" for o in ov]
    L += ["", "**8. Decision required**", "",
          f"Reply **approve revision {rev}**, or change a lever: " + "; ".join(pol.get("editable_levers") or []) + ". "
          "Hours are not edited directly; a justified technical adjustment needs a reason code."]
    return "\n".join(L) + "\n"


def delta(prev, cur, findings=None, skill_dir=None):
    skill_dir = skill_dir or os.path.dirname(HERE)
    f = findings if findings is not None else ve.run(cur, skill_dir=skill_dir)
    fp = ve.run(prev, skill_dir=skill_dir)
    key = lambda r: (r.get("workstream"), r.get("activity"), r.get("resource"))
    a, b = {key(r): _rowh(r) for r in prev.get("rows", [])}, {key(r): _rowh(r) for r in cur.get("rows", [])}
    L = [f"### Sizing review — changes in revision {cur.get('meta', {}).get('revision', '?')} (from {prev.get('meta', {}).get('revision', '?')})", "",
         "| Row | Before h | After h | Change |", "|---|---|---|---|"]
    for k in list(a) + [k for k in b if k not in a]:
        x, y = a.get(k, 0.0), b.get(k, 0.0)
        if abs(x - y) > 0.01:
            L.append(f"| {k[1]} ({k[2]}) | {_h(x)} | {_h(y)} | {'+' if y > x else ''}{_h(y - x)} |")
    la, lb = ve.derive_layers(prev), ve.derive_layers(cur)
    for l in ve.LAYERS:
        for r in ("FDE", "PM", "Partner"):
            x_, y_ = la[l].get(r, 0.0), lb[l].get(r, 0.0)
            if abs(x_ - y_) > 0.01:
                L.append(f"| Layer {l} ({r}) | {_h(x_)} | {_h(y_)} | {'+' if y_ > x_ else ''}{_h(y_ - x_)} |")
    old = {(x["rule_id"], x["location"], x["message"]) for x in fp}
    new = [x for x in f if (x["rule_id"], x["location"], x["message"]) not in old and x["severity"] != "INFO"]
    ta, tb = sum(a.values()), sum(b.values())
    L += ["", f"Total {_h(ta)} → {_h(tb)} h ({'+' if tb >= ta else ''}{_h(tb - ta)}). Status: {_status(f)}."]
    L += [f"* new [{x['severity']}] {x['rule_id']}: {x['message']}" for x in new] or ["No new findings."]
    L += ["", f"Reply **approve revision {cur.get('meta', {}).get('revision', '?')}** or change a lever."]
    return "\n".join(L) + "\n"


def approve(m, by):
    m = dict(m)
    m.pop("approval", None)
    rev = m.get("meta", {}).get("revision", m.get("meta", {}).get("version", 1))
    m["approval"] = {"revision": rev, "approved_by": by, "approved_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "snapshot_sha256": ve.snapshot_hash(m)}
    return m


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("estimate"); ap.add_argument("--prev"); ap.add_argument("--skill-dir"); ap.add_argument("--out"); ap.add_argument("--approve")
    a = ap.parse_args(argv)
    with open(a.estimate, encoding="utf-8") as fh:
        m = json.load(fh)
    if a.approve:
        errs = [x for x in ve.run(m, skill_dir=a.skill_dir) if x["severity"] == "ERROR"]
        if errs:
            print(f"not approved: {len(errs)} ERROR finding(s); fix them first"); return 1
        m = approve(m, a.approve)
        with open(a.estimate, "w", encoding="utf-8") as fh:
            json.dump(m, fh, indent=2, ensure_ascii=False)
        print(json.dumps(m["approval"])); return 0
    prev = None
    if a.prev:
        with open(a.prev, encoding="utf-8") as fh:
            prev = json.load(fh)
    md = card(m, prev=prev, skill_dir=a.skill_dir)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
