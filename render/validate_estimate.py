"""Deterministic linter for estimate.json (and optional scoping/SOW Markdown) — fde-sow-estimation.

Usage:
  python validate_estimate.py <estimate.json> [--scoping-md PATH] [--sow-md PATH] [--skill-dir DIR]
                              [--mode A|D|E|F|T] [--strict]
  --skill-dir: skill root (default: parent of this file). Used to read benchmarks/*.yaml,
               benchmarks/mapping-internal.md, clauses/assumptions.md, migration/reference/coverage.md.
               Copy those files next to render/ with the same layout (render/README.md).
  --mode F:    workbook is the system of record -> sizing rules are downgraded to WARNING
               (guardrails stay ERROR).  --strict: WARNINGs count as failures.
Exit 0 when no ERROR (and no WARNING with --strict), else 1.
Stdlib only. Can also be imported: run(model, md_texts=None, skill_dir=None, mode=None) -> list of findings
(severity ERROR | WARNING | INFO, rule_id, location, message, fix_hint).
"""
import glob, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BANNED = re.compile(r"\bRSA\b|Resident Solutions? Architects?|\bDevin\b", re.I)
PCT = re.compile(r"\b\d{1,3}(?:\.\d+)?\s?%")
MIG_CTX = re.compile(r"migrat|conver|genie migrate|automat|accelerat|manual effort|saving", re.I)
TRACE_OK = re.compile(r"^(R\d+|[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+)$")
MIG_REQUIRED = ["MIG-INV", "MIG-GM", "MIG-CODE", "MIG-JOBS", "MIG-VAL-HIST", "MIG-VAL-INCR", "MIG-CUTOVER"]
AI_FAMILIES = {"MLOPS": "ML", "GENIE": "Genie", "AGENT": "GenAI"}
VAGUE = {"review", "reviews", "guidance", "support", "advisory", "best practices", "best practice", "recommendations",
         "documentation", "consulting", "assistance", "help"}
SIZING_RULES = {"MATH-BUF", "MATH-WEEKS", "CAL-BENCH", "CLAUSE-ASM", "CLAUSE-OOS", "STRUCT-DELIV", "SCEN-SUM", "STRUCT-FOUND"}


def _lines(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read().splitlines(True)


def _f(sev, rule, loc, msg, hint):
    return {"severity": sev, "rule_id": rule, "location": loc, "message": msg, "fix_hint": hint}


def _traces(r):
    return [t.strip() for t in re.split(r"[;,/ ]+", str(r.get("trace", ""))) if t.strip()]


def _strings(obj, path="$"):
    """Yield (path, text) for every string in a JSON-like object."""
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _strings(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _strings(v, f"{path}[{i}]")


def _customer_facing(m):
    """Everything except internal-only meta keys."""
    cf = {k: v for k, v in m.items() if k not in ("meta", "_internal", "estimation_basis")}
    meta = m.get("meta", {})
    cf["meta"] = {k: meta.get(k) for k in ("customer", "use_case", "partner", "funding") if meta.get(k)}
    return cf


# ------------------------------------------------------------------ data loaders (stdlib, tolerant)
def load_benchmarks(skill_dir):
    rows = []
    for path in sorted(glob.glob(os.path.join(skill_dir, "benchmarks", "*.yaml"))):
        cur = None
        for line in _lines(path):
            s = line.rstrip("\n")
            if re.match(r"^\s*#", s) or not s.strip():
                continue
            m = re.match(r"^-\s+(\w+):\s*(.*)$", s)
            if m:
                cur = {}; rows.append(cur); s = "  " + m.group(1) + ": " + m.group(2)
            m = re.match(r"^\s+(\w+):\s*(.*)$", s)
            if m and cur is not None:
                k, v = m.group(1), m.group(2).strip()
                if v.startswith("[") and v.endswith("]"):
                    v = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
                else:
                    v = v.strip("'\"")
                    if v in ("null", "~", ""):
                        v = None
                    else:
                        try:
                            v = float(v) if "." in v else int(v)
                        except ValueError:
                            pass
                cur[k] = v
    return [r for r in rows if r.get("id") and isinstance(r.get("fde_hours"), (int, float))]


def load_customer_names(skill_dir):
    names = set()
    p = os.path.join(skill_dir, "benchmarks", "mapping-internal.md")
    if not os.path.exists(p):
        return names
    for line in _lines(p):
        m = re.match(r"^\|\s*(ENG|GS)-\d+\s*\|\s*([^|]+?)\s*\|", line)
        if m:
            n = re.sub(r"\(.*?\)", "", m.group(2)).strip()
            if n and n.lower() not in ("customer",):
                names.add(n)
    return names


def load_asm_categories(skill_dir):
    cats, in_b = [], False
    p = os.path.join(skill_dir, "clauses", "assumptions.md")
    if not os.path.exists(p):
        return cats
    for line in _lines(p):
        if line.startswith("## B"):
            in_b = True; continue
        if in_b and line.startswith("## "):
            break
        m = re.match(r"^\|\s*([^|]+?)\s*\|\s*ASM-T-", line)
        if in_b and m and m.group(1) not in cats:
            cats.append(m.group(1))
    return cats


def load_coverage_yaml(skill_dir):
    """Parse migration/reference/coverage.yaml (stdlib). Returns (supported set, manual set) or None if absent."""
    p = os.path.join(skill_dir, "migration", "reference", "coverage.yaml")
    if not os.path.exists(p):
        return None
    supported, manual, cur = set(), set(), None
    for line in _lines(p):
        s = line.split("#", 1)[0].rstrip()
        if not s.strip():
            continue
        m = re.match(r"^\s*-\s+source:\s*(.+)$", s)
        if m:
            cur = re.sub(r"\(.*?\)", "", m.group(1)).strip().lower()
            continue
        m = re.match(r"^\s+(databricks_sql|pyspark|sdp|lakeflow_designer|lakeflow_jobs):\s*(.+)$", s)
        if m and cur and m.group(2).strip() in ("GA", "Beta"):
            supported.add(cur)
            continue
        m = re.match(r"^manual_only:\s*\[(.*)\]\s*$", s)
        if m:
            manual = {x.strip().lower() for x in m.group(1).split(",") if x.strip()}
    return supported, manual


def load_supported_sources(skill_dir):
    """Lower-cased source names with a GA or Beta Genie Migrate path: coverage.yaml if present, else coverage.md ('Source' column)."""
    y = load_coverage_yaml(skill_dir)
    if y is not None:
        return y[0]
    out = set()
    p = os.path.join(skill_dir, "migration", "reference", "coverage.md")
    if not os.path.exists(p):
        return out
    src_col = None
    for line in _lines(p):
        if not line.startswith("|"):
            src_col = None if not line.strip() else src_col
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if "Source" in cells:
            src_col = cells.index("Source"); continue
        if src_col is None or set("".join(cells)) <= set("-: "):
            continue
        stages = " ".join(cells[src_col + 1:])
        if re.search(r"\*\*GA\*\*|\bGA\b|\bBeta\b", stages) and src_col < len(cells):
            out.add(re.sub(r"\(.*?\)", "", cells[src_col]).strip().lower())
    return out


# ------------------------------------------------------------------ validators
def check_guards(m, md_texts, names):
    out = []
    for path, s in list(_strings(_customer_facing(m))) + [(k, v) for k, v in md_texts.items()]:
        if BANNED.search(s):
            out.append(_f("ERROR", "GUARD-TERM", path, f"banned term '{BANNED.search(s).group(0)}'",
                          "Use FDE / Forward Deployed Engineer; never name Devin or internal accelerators."))
    meta = m.get("meta", {})
    own = [meta.get("customer", "")] + list(meta.get("customer_group", []) or [])
    own_l = [o.lower() for o in own if o]
    allow = {a.lower() for a in meta.get("leak_allowlist", []) or []}

    def is_own(n):
        nl = n.lower()
        if nl in allow:
            return True
        for o in own_l:
            if nl in o or o in nl:
                return True
            a, b = nl.split(), o.split()
            if len(a) >= 2 and len(b) >= 2 and a[:2] == b[:2]:   # same group, e.g. "Aditya Birla ..."
                return True
        return False
    blocked = [n for n in names if not is_own(n)]
    pats = [(n, re.compile(r"(?<![A-Za-z0-9])" + re.escape(n) + r"(?![A-Za-z0-9])")) for n in blocked]
    for path, s in list(_strings(_customer_facing(m))) + [(k, v) for k, v in md_texts.items()]:
        for n, p in pats:
            if p.search(s):
                out.append(_f("ERROR", "GUARD-LEAK", path, f"other customer's name '{n}' in customer-facing text",
                              "Describe references by pattern/industry or ENG-xx ID; add to meta.leak_allowlist only if it is a generic word here."))
    return out


def check_migration(m, md_texts, supported):
    out, rows = [], m.get("rows", [])
    tr_all = [t for r in rows for t in _traces(r)]
    is_mig = bool(m.get("meta", {}).get("migration")) or any(t.startswith("MIG-") for t in tr_all)
    if not is_mig:
        return out
    for path, s in list(_strings(_customer_facing(m))) + [(k, v) for k, v in md_texts.items()]:
        if "97%" in s or (PCT.search(s) and MIG_CTX.search(s)):
            out.append(_f("ERROR", "GUARD-MIG", path, "percentage tied to conversion/automation/savings in customer-facing text",
                          "Remove the percentage; use guardrails.md customer-safe wording."))
    for rid in MIG_REQUIRED:
        hits = [i for i, r in enumerate(rows, 1) if rid in _traces(r)]
        if not hits:
            out.append(_f("ERROR", "GUARD-MIG", f"rows[{rid}]", f"mandatory migration row {rid} missing",
                          "Add it as its own Estimation row (packs/domain-packs.md MIG table)."))
    for i, r in enumerate(rows, 1):
        mig = [t for t in _traces(r) if t in MIG_REQUIRED]
        if len(mig) > 1:
            out.append(_f("ERROR", "GUARD-MIG", f"rows[{i}]", f"migration rows collapsed into one: {', '.join(mig)}",
                          "Split into separate rows (history vs incremental validation are always two rows)."))
    sources = [s.lower() for s in m.get("meta", {}).get("migration_sources", []) or []]
    if sources and supported:
        sup = [s for s in sources if any(s in x or x in s for x in supported)]
        text = " ".join(str(r.get("sub_activities", "")) + " " + str(r.get("activity", "")) for r in rows)
        if sup and "genie migrate" not in text.lower():
            out.append(_f("ERROR", "GUARD-MIG", "rows[*].sub_activities",
                          f"Genie Migrate not named although supported sources are in scope: {', '.join(sup)}",
                          "Say conversion is accelerated with Genie Migrate (Analyzer/Profiler inventory + pilot) in the MIG rows."))
    elif not sources:
        out.append(_f("WARNING", "GUARD-MIG", "meta.migration_sources", "migration_sources not set; Genie Migrate naming not verified",
                      "List source systems in meta.migration_sources."))
    return out


def check_structure(m):
    out, rows = [], m.get("rows", [])
    packs = set(m.get("meta", {}).get("packs", []) or [])
    fam_ws = {}
    for i, r in enumerate(rows, 1):
        tr = _traces(r)
        if r.get("effort") != "Buffer" and r.get("resource") == "FDE":
            if not tr:
                out.append(_f("ERROR", "STRUCT-TRACE", f"rows[{i}].trace", "no R-number or rule ID", "Trace to R<n> or a pack/profile rule ID, else move to Recommended next phase."))
            for t in tr:
                if not TRACE_OK.match(t):
                    out.append(_f("ERROR", "STRUCT-TRACE", f"rows[{i}].trace", f"invalid trace '{t}'", "Use R<n> or an ID like GENIE-MV / A3-GOV."))
        for t in tr:
            fam = t.split("-")[0]
            if fam in AI_FAMILIES:
                fam_ws.setdefault(fam, set()).add(r.get("workstream", ""))
        txt = f"{r.get('workstream','')} {r.get('activity','')}"
        if re.search(r"\bAI\s*/\s*ML\b|\bAI\s*&\s*ML\b|\bAI and ML\b", txt, re.I):
            needed = len((packs & set(AI_FAMILIES)) | set(fam_ws))
            out.append(_f("ERROR" if needed >= 2 else "WARNING", "STRUCT-AI", f"rows[{i}]", "combined 'AI/ML' row",
                          "Split into ML (MLOPS), Genie (GENIE) and GenAI (AGENT) workstreams, 2-3 rows each (rule 1.27)."))
        if r.get("effort") != "Buffer" and r.get("resource") == "FDE":
            d = str(r.get("deliverable", "")).strip()
            words = re.findall(r"[a-z]+", d.lower())
            if not re.search(r"\d", d) or (words and set(" ".join(words).split()) <= set(" ".join(VAGUE).split())):
                out.append(_f("WARNING", "STRUCT-DELIV", f"rows[{i}].deliverable", f"deliverable not quantitative: '{d[:60]}'",
                              "count x artefact + named scope + exit criterion (clauses/deliverables.md)."))
    fams = list(fam_ws)
    for a in range(len(fams)):
        for b in range(a + 1, len(fams)):
            shared = fam_ws[fams[a]] & fam_ws[fams[b]]
            if shared:
                out.append(_f("ERROR", "STRUCT-AI", f"workstream {sorted(shared)}",
                              f"{AI_FAMILIES[fams[a]]} and {AI_FAMILIES[fams[b]]} rows share a workstream",
                              "Give each AI capability family its own workstream."))
    return out


def _sizes(m, rows=None):
    rows = m.get("rows", []) if rows is None else rows
    sized = sum(sum(r.get("weeks", [])) for r in rows if r.get("resource") == "FDE" and r.get("effort") not in ("Buffer", "Conditional"))
    buf = sum(sum(r.get("weeks", [])) for r in rows if r.get("effort") == "Buffer")
    pm = sum(sum(r.get("weeks", [])) for r in rows if r.get("resource") == "PM")
    return sized, buf, pm


def check_math(m):
    out, rows, meta = [], m.get("rows", []), m.get("meta", {})
    pace = min(float(meta.get("pace_hpw") or 40), 40.0)
    fdes = float(meta.get("fde_count") or 1)
    n = len(rows[0].get("weeks", [])) if rows else 0
    for i, r in enumerate(rows, 1):
        if len(r.get("weeks", [])) != n:
            out.append(_f("ERROR", "MATH-SUM", f"rows[{i}].weeks", "week count differs from row 1", "Use the same number of weeks on every row."))
        if "hours" in r and abs(float(r["hours"]) - sum(r.get("weeks", []))) > 0.01:
            out.append(_f("ERROR", "MATH-SUM", f"rows[{i}].hours", f"hours {r['hours']} != sum of weeks {sum(r['weeks'])}", "Make Hours the sum of the week columns."))
        if "rate" in r and "cost" in r and abs(float(r["cost"]) - float(r.get("hours", sum(r['weeks']))) * float(r["rate"])) > 0.5:
            out.append(_f("ERROR", "MATH-SUM", f"rows[{i}].cost", "cost != hours x rate", "Recompute cost."))
    for k in range(n):
        tot = sum((r["weeks"][k] or 0) for r in rows if r.get("resource") == "FDE")
        if tot > pace * fdes + 1e-6:
            out.append(_f("ERROR", "MATH-CAP", f"week {k+1}", f"FDE hours {tot:g} exceed capacity {pace*fdes:g} (pace {pace:g} x {fdes:g} FDE, max 40/FDE)",
                          "Spread hours over more weeks or add an FDE."))
    bufs = [r for r in rows if r.get("effort") == "Buffer"]
    if len(bufs) != 1:
        out.append(_f("ERROR", "MATH-BUF", "rows[Buffer]", f"{len(bufs)} Buffer rows (exactly 1 required)", "Keep one Buffer row; fold Beta contingency into it."))
    sized, buf, pm = _sizes(m)
    beta = float(meta.get("beta_contingency_hours") or 0)
    expect = round(sized * 0.15) + beta
    if bufs and abs(buf - expect) > 1.0:
        out.append(_f("ERROR", "MATH-BUF", "rows[Buffer]", f"buffer {buf:g} h != 15% of sized FDE {sized:g} h (= {round(sized*0.15)}) + Beta contingency {beta:g}",
                      "Set Buffer = round(0.15 x sized FDE rows) + meta.beta_contingency_hours."))
    last = max((k + 1 for k in range(n) if any((r["weeks"][k] or 0) for r in rows)), default=0)
    derived = math.ceil((sized + buf) / (pace * fdes)) if pace * fdes else 0
    if derived and abs(last - derived) > 1:
        out.append(_f("WARNING", "MATH-WEEKS", "rows[*].weeks", f"Gantt spans {last} weeks; formula gives {derived}",
                      "Explain ramp-up/part-time in the Gantt note or re-spread hours."))
    return out


def check_clauses(m, cats):
    out, meta = [], m.get("meta", {})
    arch = meta.get("archetype", "")
    asm, oos = m.get("assumptions", []) or [], m.get("out_of_scope", []) or []
    need = 15 if arch == "A1" else (30 if arch in ("A2", "A3", "A4") else 0)
    if need and len(asm) < need:
        out.append(_f("ERROR", "CLAUSE-ASM", "assumptions", f"{len(asm)} assumptions; {need} required for {arch}",
                      "Sweep every clauses/assumptions.md §B category."))
    if need and cats:
        prefixes = " ".join(a.lower() for a in asm if a.strip().startswith("["))
        missing = [c for c in cats if "[" + c.lower() not in prefixes]
        if missing:
            out.append(_f("ERROR", "CLAUSE-ASM", "assumptions", f"missing §B categories: {', '.join(missing)}",
                          "Add at least one '[Category] ...' assumption per category (one line saying why if not applicable)."))
    for i, a in enumerate(asm, 1):
        if len(a.split()) > 35:
            out.append(_f("WARNING", "CLAUSE-ASM", f"assumptions[{i}]", f"{len(a.split())} words (>35)", "Shorten."))
    for i, o in enumerate(oos, 1):
        if len(o.split()) > 20:
            out.append(_f("WARNING", "CLAUSE-OOS", f"out_of_scope[{i}]", f"{len(o.split())} words (>20)", "Shorten."))
    return out


def check_benchmarks(m, bench):
    meta = m.get("meta", {})
    arch, packs = meta.get("archetype"), set(meta.get("packs", []) or [])
    sized, buf, _ = _sizes(m)
    total = sized + buf
    comps = [b for b in bench if b.get("archetype") == arch and (not packs or packs & set(b.get("domain") or []))]
    if len(comps) < 3:
        return [_f("WARNING", "CAL-BENCH", "benchmarks", f"only {len(comps)} comparable benchmark(s) for {arch} {sorted(packs)}; band not enforced",
                   "Explain the estimate basis in the Estimation basis appendix.")]
    hrs = sorted(float(b["fde_hours"]) for b in comps)
    med = hrs[len(hrs) // 2] if len(hrs) % 2 else (hrs[len(hrs) // 2 - 1] + hrs[len(hrs) // 2]) / 2
    dev = (total - med) / med if med else 0
    msg = f"{total:g} FDE h vs median {med:g} (low {hrs[0]:g}, high {hrs[-1]:g}, n={len(hrs)}: {', '.join(b['id'] for b in comps)}); deviation {dev:+.0%}"
    if abs(dev) <= 0.30:
        return [_f("INFO", "CAL-BENCH", "benchmarks", msg, "")]
    if str(meta.get("calibration_override_reason", "")).strip():
        return [_f("WARNING", "CAL-BENCH", "benchmarks", msg + f"; override: {meta['calibration_override_reason']}", "")]
    return [_f("ERROR", "CAL-BENCH", "benchmarks", msg, "Re-size, or set meta.calibration_override_reason with the driver (units, hands-on vs advisory, environments).")]


def check_scenarios(m):
    out, sc = [], m.get("scenarios") or []
    if not sc:
        return out
    rows = m.get("rows", [])
    beta = float(m.get("meta", {}).get("beta_contingency_hours") or 0)
    names = [s.get("name") for s in sc]
    if "B" not in names:
        out.append(_f("ERROR", "SCEN-SUM", "scenarios", "scenario B (recommended baseline) missing", "Add B; it drives the workbook."))
    for s in sc:
        nm = s.get("name")
        tagged = [r for r in rows if nm in (r.get("scenarios") or ["A", "B", "C"]) and r.get("effort") != "Buffer"]
        sized = sum(sum(r["weeks"]) for r in tagged if r.get("resource") == "FDE" and r.get("effort") != "Conditional")
        pm = sum(sum(r["weeks"]) for r in tagged if r.get("resource") == "PM")
        exp_fde = sized + round(sized * 0.15) + beta
        if s.get("fde_hours") is not None and abs(float(s["fde_hours"]) - exp_fde) > 1:
            out.append(_f("ERROR", "SCEN-SUM", f"scenarios[{nm}].fde_hours", f"declared {s['fde_hours']} != rows-derived {exp_fde:g} (sized {sized:g} + 15% buffer + Beta)",
                          "Derive scenario hours from tagged rows in SQL."))
        if s.get("pm_hours") is not None and nm == "B" and abs(float(s["pm_hours"]) - pm) > 1:
            out.append(_f("ERROR", "SCEN-SUM", f"scenarios[{nm}].pm_hours", f"declared {s['pm_hours']} != rows-derived {pm:g}", "Recompute."))
    b = next((s for s in sc if s.get("name") == "B"), None)
    if b and b.get("fde_hours") is not None:
        sized, buf, _ = _sizes(m)
        if abs(float(b["fde_hours"]) - (sized + buf)) > 1:
            out.append(_f("ERROR", "SCEN-SUM", "scenarios[B]", f"scenario B {b['fde_hours']} != workbook FDE total {sized+buf:g}", "B must equal the main estimate."))
    return out


def check_platform_and_volumetrics(m):
    """STRUCT-FOUND: workspace / Unity Catalog readiness recorded and, when not ready, foundation rows present.
    VOL-CONFIRM: quantified details captured for the Volumetric tab."""
    out, meta, rows = [], m.get("meta", {}), m.get("rows", [])
    pr = meta.get("platform_ready")
    traces = {t for r in rows for t in _traces(r)}
    if not isinstance(pr, dict):
        out.append(_f("WARNING", "STRUCT-FOUND", "meta.platform_ready", "workspace / Unity Catalog readiness not recorded",
                      "Set meta.platform_ready = {workspace: true|false|'unknown', unity_catalog: true|false|'unknown'} from the readiness check (SKILL.md 5.5)."))
    else:
        for key, rid, what in (("workspace", "FOUND-WS", "workspace provisioning"), ("unity_catalog", "FOUND-UC", "Unity Catalog setup")):
            v = pr.get(key, "unknown")
            if v is False and rid not in traces:
                out.append(_f("ERROR", "STRUCT-FOUND", f"rows[{rid}]", f"{key} is not set up but no {rid} row ({what}) is in scope",
                              f"Add the FOUND pack row {rid} (packs/domain-packs.md) or mark it customer-owned in assumptions and set {key} to 'customer-owned'."))
            elif v in (None, "unknown"):
                out.append(_f("WARNING", "STRUCT-FOUND", f"meta.platform_ready.{key}", f"{key} readiness unknown",
                              "Ask it in the Top-5 triage; record a [Platform & features] assumption until confirmed."))
        if pr.get("hms_legacy") is True and "FOUND-HMS" not in traces:
            out.append(_f("ERROR", "STRUCT-FOUND", "rows[FOUND-HMS]", "legacy Hive metastore in use but no FOUND-HMS (HMS → UC) row",
                          "Add FOUND-HMS or state the upgrade is customer-owned / out of scope."))
    if meta.get("archetype") in ("A2", "A3", "A4") and not m.get("volumetric"):
        out.append(_f("WARNING", "VOL-CONFIRM", "volumetric", "no quantified details recorded",
                      "Fill volumetric from the Quantified-details-to-confirm table (SKILL.md 8.2)."))
    return out


def run(m, md_texts=None, skill_dir=None, mode=None):
    skill_dir = skill_dir or os.path.dirname(HERE)
    md_texts = md_texts or {}
    mode = (mode or m.get("meta", {}).get("mode") or "A").upper()
    f = []
    for rel, what in (("benchmarks/mapping-internal.md", "GUARD-LEAK"), ("clauses/assumptions.md", "CLAUSE-ASM categories"),
                      ("migration/reference/coverage.md", "Genie Migrate naming"), ("benchmarks", "CAL-BENCH")):
        if not os.path.exists(os.path.join(skill_dir, rel)):
            f.append(_f("WARNING", "SETUP", rel, f"{rel} not found under {skill_dir}; {what} check skipped",
                        "Copy the skill data files next to render/ (render/README.md) or pass --skill-dir."))
    f += check_guards(m, md_texts, load_customer_names(skill_dir))
    f += check_migration(m, md_texts, load_supported_sources(skill_dir))
    f += check_structure(m)
    f += check_math(m)
    f += check_clauses(m, load_asm_categories(skill_dir))
    f += check_benchmarks(m, load_benchmarks(skill_dir))
    f += check_scenarios(m)
    f += check_platform_and_volumetrics(m)
    if mode == "F":
        for x in f:
            if x["rule_id"] in SIZING_RULES and x["severity"] == "ERROR":
                x["severity"] = "WARNING"; x["message"] += " (Mode F: workbook is the system of record)"
    return f


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("estimate"); ap.add_argument("--scoping-md"); ap.add_argument("--sow-md")
    ap.add_argument("--skill-dir"); ap.add_argument("--mode"); ap.add_argument("--strict", action="store_true")
    ap.add_argument("--benchmarks-dir", help="(compat) parent of benchmarks/ is used as skill dir")
    a = ap.parse_args(argv)
    with open(a.estimate, encoding="utf-8") as fh:
        m = json.load(fh)
    md = {}
    for k, p in (("scoping_md", a.scoping_md), ("sow_md", a.sow_md)):
        if p:
            with open(p, encoding="utf-8") as fh:
                md[k] = fh.read()
    skill_dir = a.skill_dir or (os.path.dirname(os.path.abspath(a.benchmarks_dir)) if a.benchmarks_dir else None)
    f = run(m, md, skill_dir, a.mode)
    e = sum(1 for x in f if x["severity"] == "ERROR"); w = sum(1 for x in f if x["severity"] == "WARNING")
    print(f"validate_estimate: {e} ERROR, {w} WARNING, {sum(1 for x in f if x['severity']=='INFO')} INFO")
    for x in f:
        if x["severity"] != "INFO" or "--verbose" in argv:
            print(f"  [{x['severity']}] {x['rule_id']} @ {x['location']}: {x['message']}")
    print(json.dumps({"errors": e, "warnings": w, "findings": f}, indent=2))
    return 1 if e or (a.strict and w) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))