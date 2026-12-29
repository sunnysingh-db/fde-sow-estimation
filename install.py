"""Install from a trusted clean checkout on Databricks compute."""
import argparse, hashlib, json, re, shutil, subprocess, sys, tempfile, uuid, zipfile
from pathlib import Path
import yaml

SRC = Path(__file__).resolve().parent
VERSION = '4.1.0'


def digest(path: Path) -> str:
    """Hash the exact installed bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def install(base: Path, name: str, register: bool = False) -> Path:
    """Stage a new immutable deployment; never replace an installed skill."""
    if not re.fullmatch('[a-z][a-z0-9-]{1,60}', name) or not base.is_dir():
        raise ValueError('Expected existing private volume and kebab-case skill name')
    from importlib.util import find_spec
    deps = {'docx':'python-docx','openpyxl':'openpyxl','pytest':'pytest'}
    absent = [p for m,p in deps.items() if find_spec(m) is None]
    if absent:
        raise RuntimeError('Missing prerequisites: '+', '.join(absent))
    required = ['SKILL.md','templates/consulting-reference.md'] + ['modules/'+m+'.md' for m in ('slide-evidence','estimate-powerpoint','ai-slide-generation','animated-video','consulting-review','slide-prompts')]
    missing = [p for p in required if not (SRC/p).is_file()]
    if missing:
        raise ValueError('Incomplete checkout: '+', '.join(missing))
    home = base / name
    dest = home / 'releases' / (VERSION + '-' + uuid.uuid4().hex[:12])
    docs = home / 'documents'
    for folder in (docs, home/'private', home/'settings'):
        folder.mkdir(parents=True, exist_ok=True)
    settings = home/'settings/profile.yaml'
    if not settings.exists():
        settings.write_text('feedback: {ledger_table: ask, actuals_table: ask}\nslack: {scoping_channels: []}\nconfluence_anchors: []\n')
    overrides = yaml.safe_load(settings.read_text()) or {}
    if not isinstance(overrides, dict) or set(overrides)-{'feedback','user','drive','slack','confluence_anchors','defaults','branding','pricing','connectors'}:
        raise ValueError('Invalid profile sections')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)/'release'
        root.mkdir()
        for folder in 'render tests references templates benchmarks modules profiles pricing packs clauses migration config eval'.split():
            for p in (SRC/folder).rglob('*'):
                if p.suffix not in {'.py','.md','.yaml','.json'} or p.name in {'mapping-internal.md','conversion_factors.md','profile.example.yaml'}:
                    continue
                if not p.resolve().is_relative_to(SRC):
                    raise ValueError('Unexpected external file')
                out = root/p.relative_to(SRC)
                out.parent.mkdir(parents=True,exist_ok=True)
                out.write_bytes(p.read_bytes())
        (root/'SKILL.md').write_text((SRC/'SKILL.md').read_text().replace('Production default: 4.0.0','Production default: '+VERSION))
        (root/'CHANGELOG.md').write_text('# Portable installation\n\n| Version | Summary |\n|---|---|\n| '+VERSION+' | Portable renderer with 4.0 methodology |\n')
        profile = yaml.safe_load((SRC/'config/profile.example.yaml').read_text())
        for k in ['legacy','rc2','adaptive_pilot']:
            profile.pop(k,None)
        for k,v in overrides.items():
            if isinstance(v,dict) and isinstance(profile.get(k),dict):
                profile[k].update(v)
            else:
                profile[k]=v
        archive = root/'renderer.zip'
        subprocess.run([sys.executable,str(root/'render/make_bundle.py'),str(root),str(archive),VERSION],check=True)
        with zipfile.ZipFile(archive) as z:
            manifest=json.loads(z.read('MANIFEST.json'))
            if z.read('VERSION').decode().strip()!=VERSION or any(hashlib.sha256(z.read(k)).hexdigest()!=v for k,v in manifest['files'].items()):
                raise ValueError('Bundle mismatch')
        profile['assets']={'render_bundle':str(dest/archive.name),'latest':str(dest/archive.name),'python_docx_wheel':None,'documents':str(docs)}
        profile['production'].update(version=VERSION,sha256=digest(archive),render_bundle=str(dest/archive.name))
        (root/'config/profile.example.yaml').write_text(yaml.safe_dump(profile,sort_keys=False))
        for f in [root/'modules/feedback-loop.md',root/'render/README.md']:
            f.write_text(re.sub(r'/Volumes/[^`\s]+|\b\w+\.skills\.(estimate_ledger|engagement_actuals)', 'see installed profile', f.read_text()))
        # Exercise only the bundled example in an isolated copy. Never publish this fixture.
        demo=Path(tmp)/'demo'
        shutil.copytree(root,demo)
        (demo/'benchmarks/mapping-internal.md').write_text('| ENG-999 | Fictional Blocked Organisation |\n')
        result = subprocess.run([sys.executable,'-m','pytest','-q','--color=no','tests/test_rc2.py::test_three_files','-o','addopts='],cwd=demo,check=True,stdout=subprocess.PIPE,text=True)
        if '1 passed' not in result.stdout:
            raise RuntimeError('Fictional delivery did not pass: '+result.stdout)
        hashes={str(p.relative_to(root)):digest(p) for p in root.rglob('*') if p.is_file()}
        (root/'manifest.json').write_text(json.dumps(hashes,sort_keys=True))
        for p in root.rglob('*'):
            if p.is_file():
                target=dest/p.relative_to(root)
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(p.read_bytes())
                if digest(target)!=digest(p):
                    raise IOError(str(target))
    text=f'''---
name: {name}
description: Scope FDE engagements, revise estimates and generate workbooks, scoping documents and SOW drafts.
---
Use only release {dest}. Verify manifest.json SHA256 {digest(dest/'manifest.json')} and each listed file before use. Stop on mismatch. Read SKILL.md there as the methodology and resolve supporting files relative to that release. Use the installed config/profile.example.yaml and its pinned renderer.zip; use installed python-docx, not a wheel path. No GitHub access or historical fallback. Copy verified assets into private temporary storage for execution. Personal overrides cannot waive safety or review gates.
Before processing real inputs require an approved nonempty customer mapping from {home}/private/mapping-internal.md in scratch benchmarks/ only. Without it run only the supplied fictional smoke test. For migration require approved {home}/private/conversion_factors.md in scratch migration/reference/ or sufficient approved pilot evidence. Never publish these inputs. Use JSON feedback when destinations are ask. Save reviewed outputs under {docs}/engagement-id/revision without overwriting. Report exact paths.
'''
    (dest/'PERSONAL.md').write_text(text)
    if register:
        from databricks.sdk import WorkspaceClient
        WorkspaceClient().api_client.do('POST','/api/2.0/data-rooms/tools/onechat/user-skills/write-skill-file',body=dict(skill_name=name,path='SKILL.md',content=text,workspace_home_folder={},overwrite=False))
    return dest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('volume',help='Existing private /Volumes/catalog/schema/volume')
    parser.add_argument('--name',default='fde-sow-estimation')
    parser.add_argument('--register',action='store_true')
    args=parser.parse_args()
    if not re.fullmatch(r'/Volumes/(?:[\w-]+/){2}[\w-]+',args.volume):
        parser.error('Specify a UC volume root')
    print('Demo tested; production requires approved private inputs:',install(Path(args.volume),args.name,args.register))
