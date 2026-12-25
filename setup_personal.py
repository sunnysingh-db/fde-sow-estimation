"""Notebook entry point. Use a trusted clone and private catalog only."""
import importlib.util, json, re, runpy, subprocess, sys
from pathlib import Path
from typing import Callable


def prepare(catalog: str, schema: str, volume: str, name: str, sql: Callable,
            history: bool = False, rollback: str = '') -> Path:
    """Provision without grants. Return the reviewed personal skill candidate."""
    if not all(re.fullmatch('[a-z][a-z0-9_]{0,100}', x) for x in (catalog,schema,volume)) or not re.fullmatch('[a-z][a-z0-9-]{1,60}',name):
        raise ValueError('Use lowercase simple UC names and kebab-case skill names')
    packages = {'yaml':'PyYAML','docx':'python-docx','openpyxl':'openpyxl','pytest':'pytest'}
    missing = [pkg for key,pkg in packages.items() if not importlib.util.find_spec(key)]
    if missing:
        from IPython import get_ipython
        get_ipython().run_line_magic('pip','install '+' '.join(missing))
    import yaml
    src = Path(__file__).resolve().parent
    engine = runpy.run_path(str(src/'install.py'))
    base = Path('/Volumes')/catalog/schema/volume
    home = base/name
    namespace = f'`{catalog}`.`{schema}`'
    if rollback:
        if not re.fullmatch(r'\d+\.\d+\.\d+-[a-f0-9]{12}',rollback):
            raise ValueError('Expected previous release directory name')
        release = home/'releases'/rollback
    else:
        sql(f'CREATE SCHEMA IF NOT EXISTS {namespace}')
        sql(f'CREATE VOLUME IF NOT EXISTS {namespace}.`{volume}`')
        settings = home/'settings/profile.yaml'
        if history:
            ledger = json.loads(subprocess.check_output([sys.executable,str(src/'render/ledger.py'),str(src/'render/example-estimate.json'),'--stage','estimated']))
            actual = json.loads((src/'render/closeout.schema.json').read_text())['properties']
            fields = {'estimate_ledger':{k:('DOUBLE' if k.endswith('_hours') else 'BOOLEAN' if isinstance(v,bool) else 'BIGINT' if isinstance(v,int) else 'STRING') for k,v in ledger.items()},'engagement_actuals':{k:{'integer':'BIGINT','number':'DOUBLE'}.get(v.get('type'),'STRING') for k,v in actual.items()}}
            for table,cols in fields.items():
                ddl = ', '.join(f'`{k}` {v}' for k,v in cols.items())
                sql(f'CREATE TABLE IF NOT EXISTS {namespace}.{table} ({ddl}) USING DELTA')
                found = {r[0]:r[1].upper() for r in sql(f'DESCRIBE TABLE {namespace}.{table}').collect()}
                if any(found.get(k)!=v for k,v in cols.items()):
                    raise ValueError('Existing feedback schema differs: '+table)
            feedback = {'ledger_table':f'{catalog}.{schema}.estimate_ledger','actuals_table':f'{catalog}.{schema}.engagement_actuals'}
            settings.parent.mkdir(parents=True, exist_ok=True)
            if settings.exists():
                if yaml.safe_load(settings.read_text()).get('feedback')!=feedback:
                    raise ValueError('Review existing feedback settings before enabling history')
            else:
                settings.write_text(yaml.safe_dump(dict(feedback=feedback,slack={'scoping_channels':[]},confluence_anchors=[])))
        release = engine['install'](base,name)
    candidate = release/'PERSONAL.md'
    manifest = release/'manifest.json'
    if engine['digest'](manifest) not in candidate.read_text() or any(engine['digest'](release/k)!=v for k,v in json.loads(manifest.read_text()).items()):
        raise ValueError('Release integrity failure')
    return candidate
