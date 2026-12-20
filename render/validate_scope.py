"""Scope-completeness checks for fde-sow-estimation (v3.5.0). Stdlib only.

Called by validate_estimate.run() when this file sits next to it; can also be run alone:
  python validate_scope.py estimate.json [--scope scope.json] [--skill-dir DIR] [--mode A|D|E|F|T]
Scope model = estimate.json["scope"] or a separate scope.json (render/scope.schema.json, modules/scope-model.md).
Tier and duration data: references/volume-tiers.yaml (copy of references/hour-heuristics.md §1b/§1c).

Rules (Modes A/D/E/T; Mode F downgrades every SCOPE-* ERROR to WARNING):
  SCOPE-SETUP  no scope model (WARNING for A3/A4/A6, INFO otherwise)
  SCOPE-CORE   a Core requirement maps to no Estimation row                                     ERROR
  SCOPE-OWNER  a customer-owned / partner-owned requirement carries FDE hours                    ERROR
  SCOPE-COUNT  a tiered driver has no count, or an Assumed count has no matching assumption       WARNING
  SCOPE-TIER   rows linked to a counted driver are below 80% of the volume-tier minimum          ERROR
  SCOPE-WAVE   a declared wave has no row; A6 gate hours below waves x 6 h                       ERROR / WARNING
  SCOPE-DUR    A2/A4/A6 >= 12 weeks with design-authority rows below 90% of §1c hours           ERROR (A6) / WARNING
  ADV-DOUBLE   two advisory discounts on one row, or a §1c / wave / KT row discounted            WARNING
  CAL-QUALITY  comparables are all first-draft scoping sheets (no signed SOW or actuals)          WARNING / INFO
Overrides (ERROR -> WARNING): driver.override_reason, scope.tier_override_reason, scope.duration_override_reason.
"""
import json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCOPE_RULES = {"SCOPE-CORE", "SCOPE-OWNER", "SCOPE-COUNT", "SCOPE-TIER", "SCOPE-WAVE", "SCOPE-DUR", "ADV-DOUBLE", "SCOPE-SETUP"}
FULL_VALUE = re.compile(r"^(A6-DA|A6-GATE|A6-GOLIVE|A3-HYPER|[A-Z0-9]+-WAVE(?:-[A-Z0-9]+)*|[A-Z0-9]+-KT)$")
QUALITY = {"actuals": 3, "signed-sow": 2, "scoping-sheet": 1}


def _f(sev, rule, loc, msg, hint):
    return {"severity": sev, "rule_id": rule, "location": loc, "message": msg, "fix_hint": hint}


def _val(v):
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        return [x.strip() for x in v[1:-1].split(",") if x.strip()]
    if v in ("null", "~", ""):
        return None
    try:
        return float(v) if "." in v else int(v)
    except ValueError:
        return v.strip("'").strip('"')


def load_yaml(path):
    """Loader for volume-tiers.yaml: top-level keys, each a list of flat dicts or one flat dict."""
    out, top, cur = {}, None, None
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.lstrip().startswith("#"):
                continue
            s = line.split(" #", 1)[0].rstrip()
            if not s.strip():
                continue
            m = re.match(r"^(\w+):\s*$", s)
            if m:
                top = m.group(1); out[top] = None; continue
            m = re.match(r"^-\s+(\w+):\s*(.*)$", s)
            if m and top:
                if out[top] is None:
                    out[top] = []
                cur = {m.group(1): _val(m.group(2))}; out[top].append(cur); continue
            m = re.match(r"^\s+(\w+):\s*(.*)$", s)
            if m and top:
                if isinstance(out[top], list):
                    cur[m.group(1)] = _val(m.group(2))
                else:
                    out[top] = out[top] or {}
                    out[top][m.group(1)] = _val(m.group(2))
    return out


def load_tiers(skill_dir):
    p = os.path.join(skill_dir, "references", "volume-tiers.yaml")
    return load_yaml(p) if os.path.exists(p) else None


def tier_hours(t, count, advisory):
    """base + per_block x ceil(extra units / block); None when the column is not tiered."""
    base = t.get("advisory_base" if advisory else "handson_base")
    per = t.get("advisory_per_block" if advisory else "handson_per_block")
    if base is None:
        return None
    extra = max(0.0, float(count) - float(t["base_covers"]))
    return float(base) + float(per or 0) * math.ceil(extra / float(t["block"]))


def _traces(r):
    return [x.strip() for x in re.split(r"[;,/ ]+", str(r.get("trace", ""))) if x.strip()]


def _fde_rows(m):
    return [r for r in m.get("rows", []) if r.get("resource") == "FDE" and r.get("effort") not in ("Buffer", "Conditional")]


def _hours(r):
    return float(sum((x or 0) for x in r.get("weeks", [])))


def _weeks(m, scope):
    w = scope.get("duration_weeks") or m.get("meta", {}).get("duration_weeks")
    if w:
        return float(w)
    rows = m.get("rows", [])
    n = len(rows[0].get("weeks", [])) if rows else 0
    return float(max((k + 1 for k in range(n) if any((r["weeks"][k] or 0) for r in rows)), default=0))


def check_requirements(m, scope):
    out = []
    all_tr = {t for r in m.get("rows", []) for t in _traces(r)}
    for q in scope.get("requirements", []) or []:
        rid, cls = q.get("id"), str(q.get("class", "")).lower()
        linked = set(q.get("rows") or [])
        if cls == "core" and rid not in all_tr and not (linked & all_tr):
            out.append(_f("ERROR", "SCOPE-CORE", f"scope.requirements[{rid}]", f"Core requirement {rid} maps to no Estimation row",
                          "Add a row traced to it (or list its row trace IDs in requirement.rows), or reclassify with the user."))
        if cls in ("customer-owned", "partner-owned"):
            hrs = sum(_hours(r) for r in _fde_rows(m) if rid in _traces(r))
            if hrs > 0:
                out.append(_f("ERROR", "SCOPE-OWNER", f"scope.requirements[{rid}]", f"{cls} requirement {rid} carries {hrs:g} FDE h",
                              "Remove the FDE hours, or reclassify it as Guidance (advisory) with the user."))
    return out


def check_drivers(m, scope, tiers, archetype):
    out = []
    tmap = {t["key"]: t for t in (tiers or {}).get("tiers", []) or []}
    asm = " ".join(m.get("assumptions", []) or []).lower()
    fde = _fde_rows(m)
    for d in scope.get("drivers", []) or []:
        did, key = str(d.get("id", "?")), d.get("tier")
        if not key:
            continue
        loc = f"scope.drivers[{did}]"
        t = tmap.get(key)
        if t is None:
            out.append(_f("WARNING", "SCOPE-COUNT", loc, f"unknown tier '{key}'", "Use a key from references/volume-tiers.yaml."))
            continue
        cnt = d.get("count")
        if cnt is None:
            out.append(_f("WARNING", "SCOPE-COUNT", loc, f"{d.get('name', key)}: no count for a volume-tiered unit ({t['unit']})",
                          "Ask it in the 8.2 table; size from the Assumed default and record it as an assumption."))
            continue
        if str(d.get("status", "")).lower() == "assumed":
            name = str(d.get("name", "")).lower()
            if did.lower() not in asm and not (name and name in asm):
                out.append(_f("WARNING", "SCOPE-COUNT", loc, f"assumed count {cnt} {t['unit']} has no matching assumption",
                              "Add a [Volumes] assumption naming the driver and its count."))
        traces = set(d.get("rows") or t.get("traces") or [])
        linked = [r for r in fde if traces & set(_traces(r))]
        if not linked:
            continue
        if d.get("basis") in ("advisory", "hands-on"):
            advisory = d["basis"] == "advisory"
        else:
            advisory = archetype in ("A1", "A2", "A6") or all(r.get("effort") == "Advisory" for r in linked)
        need = tier_hours(t, cnt, advisory)
        if need is None:
            need = tier_hours(t, cnt, True); advisory = True
        have = sum(_hours(r) for r in linked)
        if have + 1e-6 < 0.8 * need:
            used = sorted(traces & {x for r in linked for x in _traces(r)})
            msg = (f"{d.get('name', key)}: {cnt:g} {t['unit']} -> volume-tier minimum {need:g} h "
                   f"({'advisory' if advisory else 'hands-on'}); linked rows {used} carry {have:g} h")
            reason = str(d.get("override_reason") or scope.get("tier_override_reason") or "").strip()
            out.append(_f("WARNING" if reason else "ERROR", "SCOPE-TIER", loc, msg + (f"; override: {reason}" if reason else ""),
                          "Size the row from its count (hour-heuristics.md §1b) and state the tier in Sub-activities, or set driver.override_reason."))
    return out


def check_waves(m, scope, tiers, archetype):
    out, waves = [], scope.get("waves", []) or []
    if not waves:
        return out
    fde = _fde_rows(m)
    tr = {t for r in fde for t in _traces(r)}
    for wv in waves:
        want = wv.get("trace")
        ok = (want in tr) if want else any("-WAVE" in t for t in tr)
        if not ok:
            out.append(_f("ERROR", "SCOPE-WAVE", f"scope.waves[{wv.get('id')}]", f"wave '{wv.get('name', wv.get('id'))}' has no row ({want or '*-WAVE'})",
                          "Give each wave its own *-WAVE row (rule 30b); apply the decreasing curve across waves."))
    if archetype == "A6":
        gate_h = float(((tiers or {}).get("duration") or {}).get("gate_hours") or 6)
        have = sum(_hours(r) for r in fde if "A6-GATE" in _traces(r))
        if have + 1e-6 < gate_h * len(waves):
            out.append(_f("WARNING", "SCOPE-WAVE", "rows[A6-GATE]", f"{have:g} gate-review h for {len(waves)} waves (minimum {gate_h * len(waves):g})",
                          "One A6-GATE review per wave (hour-heuristics.md §1c)."))
    return out


def check_duration(m, scope, tiers, archetype):
    d = (tiers or {}).get("duration") or {}
    weeks = _weeks(m, scope)
    if archetype not in ("A2", "A4", "A6") or weeks < float(d.get("min_weeks") or 12):
        return []
    fde = _fde_rows(m)
    single = len({r.get("workstream", "") for r in fde}) <= 1
    hpw = float(d.get("da_hpw_single_workstream") or 2) if single else float(d.get("da_hpw") or 3)
    need = hpw * weeks
    have = sum(_hours(r) for r in fde if "A6-DA" in _traces(r))
    if have + 1e-6 >= 0.9 * need:
        return []
    msg = f"{weeks:g}-week programme: design-authority rows (A6-DA) carry {have:g} h; §1c gives {need:g} h ({hpw:g} h/week)"
    reason = str(scope.get("duration_override_reason") or "").strip()
    sev = "ERROR" if (archetype == "A6" and not reason) else "WARNING"
    return [_f(sev, "SCOPE-DUR", "rows[A6-DA]", msg + (f"; override: {reason}" if reason else ""),
               "Size §1c duration rows first (SKILL.md 10.3), or set scope.duration_override_reason.")]


def check_advisory(m):
    out = []
    for i, r in enumerate(m.get("rows", []), 1):
        sz = r.get("sizing") or {}
        f = sz.get("factor")
        if f is None or float(f) >= 1:
            continue
        if sz.get("basis") == "advisory":
            out.append(_f("WARNING", "ADV-DOUBLE", f"rows[{i}].sizing", f"advisory factor {f} applied to an advisory-column base",
                          "Apply exactly one advisory method: the §1b advisory column OR the 40-60% factor on a hands-on base."))
        if any(FULL_VALUE.match(t) for t in _traces(r)):
            out.append(_f("WARNING", "ADV-DOUBLE", f"rows[{i}].sizing", f"design-authority / gate / wave / KT row discounted by factor {f}",
                          "Size §1c and wave rows at full value (hour-heuristics.md §2)."))
    return out


def check_benchmark_quality(m, bench):
    meta = m.get("meta", {})
    arch, packs = meta.get("archetype"), set(meta.get("packs", []) or [])
    comps = [b for b in bench if b.get("archetype") == arch and (not packs or packs & set(b.get("domain") or []))]
    if not comps:
        return []
    mix = {}
    for b in comps:
        k = b.get("source_type") or "unknown"
        mix[k] = mix.get(k, 0) + 1
    msg = f"comparable source types for {arch} {sorted(packs)}: " + ", ".join(f"{k}={v}" for k, v in sorted(mix.items()))
    if max(QUALITY.get(b.get("source_type"), 0) for b in comps) <= 1:
        return [_f("WARNING", "CAL-QUALITY", "benchmarks", msg + " (no signed SOW or actuals)",
                   "Treat the benchmark band as indicative; say so in the Estimation basis.")]
    return [_f("INFO", "CAL-QUALITY", "benchmarks", msg, "")]


def run(m, skill_dir=None, mode=None, scope=None, bench=None):
    skill_dir = skill_dir or os.path.dirname(HERE)
    meta = m.get("meta", {})
    mode = (mode or meta.get("mode") or "A").upper()
    arch = meta.get("archetype", "")
    scope = scope if scope is not None else m.get("scope")
    f = []
    if bench is not None:
        f += check_benchmark_quality(m, bench)
    f += check_advisory(m)
    tiers = load_tiers(skill_dir)
    if tiers is None:
        f.append(_f("WARNING", "SETUP", "references/volume-tiers.yaml", "volume-tiers.yaml not found; SCOPE-TIER skipped, SCOPE-DUR uses defaults",
                    "Copy references/volume-tiers.yaml next to render/ (render/README.md)."))
    if not isinstance(scope, dict):
        f.append(_f("WARNING" if arch in ("A3", "A4", "A6") else "INFO", "SCOPE-SETUP", "scope",
                    "no scope model; Core-requirement, volume-tier and wave completeness not checked",
                    "Add estimate.json.scope (modules/scope-model.md)."))
    else:
        f += check_requirements(m, scope)
        f += check_drivers(m, scope, tiers, arch)
        f += check_waves(m, scope, tiers, arch)
        f += check_duration(m, scope, tiers, arch)
    if mode == "F":
        for x in f:
            if x["rule_id"] in SCOPE_RULES and x["severity"] == "ERROR":
                x["severity"] = "WARNING"; x["message"] += " (Mode F: workbook is the system of record)"
    return f


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("estimate"); ap.add_argument("--scope"); ap.add_argument("--skill-dir"); ap.add_argument("--mode")
    a = ap.parse_args(argv)
    with open(a.estimate, encoding="utf-8") as fh:
        m = json.load(fh)
    sc = None
    if a.scope:
        with open(a.scope, encoding="utf-8") as fh:
            sc = json.load(fh)
    f = run(m, a.skill_dir, a.mode, sc)
    e = sum(1 for x in f if x["severity"] == "ERROR")
    print(json.dumps({"errors": e, "warnings": sum(1 for x in f if x["severity"] == "WARNING"), "findings": f}, indent=2))
    return 1 if e else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
