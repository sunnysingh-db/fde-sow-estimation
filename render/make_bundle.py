"""Build the render bundle (v3.3): python make_bundle.py <skill_dir> <out_zip> <version>
Contains render/, tests/, references/volume-tiers.yaml, benchmarks/*.yaml, clauses/assumptions.md,
migration/reference/coverage.yaml|md, VERSION and MANIFEST.json (SHA-256 per file).
Never includes customer data: benchmarks/mapping-internal.md and overlays/ are excluded on purpose."""
import glob, hashlib, json, os, sys, zipfile

INCLUDE = ["render/*.py", "render/*.json", "render/README.md", "tests/*.py", "references/volume-tiers.yaml", "config/estimation-policy.json",
           "references/hour-heuristics.md", "benchmarks/*.yaml", "clauses/assumptions.md",
           "migration/reference/coverage.yaml", "migration/reference/coverage.md"]
EXCLUDE = ("benchmarks/mapping-internal.md", "overlays/")


def build(skill_dir, out_zip, version):
    files = sorted({os.path.relpath(p, skill_dir).replace(os.sep, "/") for pat in INCLUDE for p in glob.glob(os.path.join(skill_dir, pat))})
    files = [f for f in files if not f.startswith(EXCLUDE)]
    manifest = {"version": version, "files": {}}
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            with open(os.path.join(skill_dir, f), "rb") as fh:
                data = fh.read()
            manifest["files"][f] = hashlib.sha256(data).hexdigest()
            z.writestr(f, data)
        z.writestr("VERSION", version + "\n")
        z.writestr("MANIFEST.json", json.dumps(manifest, indent=2))
    return manifest


def verify(zip_path):
    """Return (version, [files whose SHA-256 does not match MANIFEST.json])."""
    with zipfile.ZipFile(zip_path) as z:
        man = json.loads(z.read("MANIFEST.json"))
        bad = [f for f, h in man["files"].items() if hashlib.sha256(z.read(f)).hexdigest() != h]
    return man["version"], bad


if __name__ == "__main__":
    m = build(sys.argv[1], sys.argv[2], sys.argv[3])
    print(f"bundle {sys.argv[2]}: {len(m['files'])} files, version {m['version']}")
