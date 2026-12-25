"""Production workbook integration (4.0; RC2-compatible metadata). Run after ordinary validation. Do not change hours or pricing."""
import io, json, math, re, sys
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill


def require(ok: object, label: str) -> None:
    """Reject bad records even under optimized Python."""
    if not ok:
        raise ValueError(label)


def card(gaps: list[dict]) -> list[dict]:
    """Choose up to five distinct evidence-backed decisions, blocking ones first."""
    out = {}
    for g in gaps:
        if g['status'] not in ('missing', 'conflict') or not g['material']:
            continue
        require(g['key'] not in out and g['source'].strip() and g['fact'].strip() and g['impact'].strip(), 'EVIDENCE')
        require(2 <= len(set(g['options'])) == len(g['options']) <= 5 and all(x.strip() for x in g['options']), 'OPTIONS')
        require(g['swing'] >= 0 and math.isfinite(g['swing']), 'SWING')
        out[g['key']] = g
    return sorted(out.values(), key=lambda g: (not g['blocking'], -g['swing']))[:5]


def put(sheet: object, r: int, c: int, text: str) -> None:
    """Write only literal strings including formula-like source text."""
    require(isinstance(text, str) and len(text) <= 32767, 'TEXT')
    cell = sheet.cell(r, c)
    cell.value = text
    cell.data_type = 's'
    cell.alignment = Alignment(wrap_text=True, vertical='top')


def check_inventory(spec: dict) -> None:
    """Supply inventory and components frozen before rendering, never derived from proposed output.

    inventory maps each unique reference (suffix repeated clauses) to
    [source text, reviewed support, space-separated approved task IDs].
    components maps each non-control task ID to its reviewed technology description.
    Only edit the inventory after evidence review. Equality detects drift, not truth.
    """
    source = spec['inventory']
    rows = spec['map']
    require(len(source)==len(rows)==len({r[0] for r in rows}) and set(source)=={r[0] for r in rows}, 'INVENTORY')
    for r in rows:
        text, support, links = source[r[0]]
        require(r[1]==text and r[2]==support, 'SOURCE '+r[0])
        require(sorted((r[5] or '').split())==sorted((links or '').split()), 'LINKS '+r[0])
    components = spec['components']
    require({k:t['feature'] for k,t in spec['tasks'].items() if not t.get('control')}==components, 'COMPONENTS')


import math, re, textwrap, unicodedata


def display_value(cell: object, wb: object) -> str:
    """Measure plain text and linked labels, not formula syntax."""
    if cell.data_type == 'f':
        link = re.fullmatch(r"='?([^'!]+)'?!([$]?[A-Z]+[$]?[0-9]+)", cell.value)
        if not link or link[1] not in wb.sheetnames:
            return ''
        cell = wb[link[1]][link[2].replace('$', '')]
    return cell.value if cell.data_type == 's' and cell.value else ''


def compact(wb: object) -> None:
    """Set visible row heights after all data, widths, merges and links are final."""
    for sheet in wb.worksheets:
        if sheet.sheet_state != 'visible':
            continue
        # Keep role and schedule columns tight; allow space for actual prose.
        targets = {
            'Overview': {'B': 94, 'F': 44},
            'Assumptions & OOS': {'B': 82, 'D': 60},
            'Estimation': {'A': 9, 'B': 23, 'D': 40, 'E': 70, 'F': 74, 'K': 40},
            'Gantt Chart': {'A': 51},
            'Volumetric': {'C': 48, 'D': 50},
            'RFP capability map': {'B': 58, 'D': 46, 'E': 58, 'I': 96, 'J': 68},
        }
        header = {'Overview': None, 'Assumptions & OOS': 1, 'Estimation': 3,
                  'Gantt Chart': 3, 'Volumetric': 3, 'Pricing': 1,
                  'RFP capability map': 4}.get(sheet.title)
        for key, minimum in targets.get(sheet.title, {}).items():
            dim = sheet.column_dimensions.get(key)
            if dim and not dim.hidden and dim.min == dim.max:
                dim.width = max(dim.width, minimum)
        if sheet.title == 'Estimation':
            for c in sheet[3]:
                if str(c.value).startswith('RFP references'):
                    dim = sheet.column_dimensions.get(c.column_letter)
                    if dim and not dim.hidden and dim.min == dim.max:
                        dim.width = max(dim.width, 68)
            for a,b in sheet.iter_rows(min_row=4,max_col=2):
                if str(a.value).startswith(('Databricks total (','Programme effort (')) and b.value is None and not b.comment and not b.hyperlink and a.coordinate not in sheet.merged_cells and b.coordinate not in sheet.merged_cells:
                    sheet.merge_cells(f'A{a.row}:B{a.row}')
        widths = {}
        for key, dim in sheet.column_dimensions.items():
            start = dim.min or sheet[key+'1'].column
            for j in range(start, (dim.max or start)+1):
                widths[j] = 0 if dim.hidden else dim.width
        spans = {(m.min_row, m.min_col): m.max_col for m in sheet.merged_cells.ranges}
        for row in sheet.iter_rows():
            i = row[0].row
            rd = sheet.row_dimensions[i]
            if rd.hidden:
                continue
            height = 6
            for c in row:
                if c.value is None or not widths.get(c.column, 8.43):
                    continue
                size = c.font.sz or 11
                lines = 1
                text = display_value(c, wb)
                if text and ('\n' in text or c.alignment.wrap_text):
                    end = spans.get((i,c.column), c.column)
                    width = sum(widths.get(k, sheet.sheet_format.defaultColWidth or 8.43) for k in range(c.column,end+1))
                    width -= 1 + 3 * (c.alignment.indent or 0)
                    capacity = max(1, int(width * 11 / size * (0.89 if c.font.bold else 0.96)))
                    expanded = ''.join('WW' if unicodedata.east_asian_width(x) in ('W','F') else x for x in text)
                    lines = sum(max(1,len(textwrap.wrap(t,capacity))) for t in expanded.split('\n'))
                # Same one-line grid irrespective of label weight. Preserve larger type.
                base = 21 if i == header else 17
                if size > 11:
                    base = max(base, 24, math.ceil(1.36 * size + 3))
                step = max(14, math.ceil(1.27 * size))
                height = max(height, base + (lines - 1) * step)
            if height > 409:
                raise ValueError(f'Widen wrapped text and refit: {sheet.title} row {i}')
            rd.height = height

from openpyxl.utils import get_column_letter as letter
from openpyxl.worksheet.hyperlink import Hyperlink
import hashlib, copy

def digest(v:object)->str:
    """Fingerprint the ordered source, including scope and approved sizing."""
    return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def fingerprint(wb:object)->str:
    """Detect visible content changes separately from layout or recalculation."""
    cells=[]
    for sh in wb.worksheets:
        if sh.title=='_meta': continue
        cells.append((sh.title,sh.sheet_state))
        for row in sh:
            for c in row:
                if c.value is not None and c.value!='':
                    v=format(c.value,'.14g') if type(c.value) in (float,int) else str(c.value)
                    cells.append((c.coordinate,c.data_type,v, (c.hyperlink.location,c.hyperlink.target) if c.hyperlink else None))
    return digest(cells)

def attach(wb:object, model:dict)->None:
    """Render directly on the original workbook before its only save."""
    spec=model['adaptive'];require(not spec.get('pending'),'PENDING REVIEW');specialist(model);public_text(spec);check_inventory(spec)
    positions={a[0]:i for i,a in enumerate(spec['map'],5)}
    locations={};s=wb['Estimation'];start=s.max_column+1
    fields=['Unit','Quantity','Hours per unit','Fixed hours','Model hours','Model less plan','Sizing basis','Capability','RFP references']
    for n,(title,width) in enumerate(zip(fields,[25,13,16,14,14,16,48,40,54]),start):
        c=s.cell(3,n,title);c._style=copy.copy(s['D3']._style);s.column_dimensions[letter(n)].width=width
    u,q,h,f,total=[letter(start+j) for j in range(5)]
    refs={k:[] for k in spec['tasks']}
    for row in spec['map']:
        require(row[2] in ('Yes • built-in','Yes • custom build','Partial','No • not native','N/A • obligation') and row[12] in ('ID','Narrative'),'SUPPORT')
        for k in (row[5] or '').split():
            require(k in refs,'TRACE');refs[k].append(row[0])
    cols = {c.value:c.column for c in s[3]}
    tasks = spec['tasks']
    seen = set()
    weeks = [c for k,c in cols.items() if re.fullmatch(r'Week [0-9]+', str(k))]
    require(weeks and tasks, 'FORMAT')
    for i in range(4, s.max_row+1):
        def val(k: str) -> object:
            return s.cell(i,cols[k]).value
        if val('Resource') not in ('FDE','Partner','PM'):
            continue
        key = str(val('Activities/tasks')).split(' · ')[0]
        require(key in tasks and key not in seen, 'TASK '+key)
        seen.add(key);locations[key]=i
        t = tasks[key]
        hours = sum(s.cell(i,c).value or 0 for c in weeks)
        require(abs(hours-t['hours']) < 0.005 and t['role']==val('Resource'), 'PLAN '+key)
        if t.get('control'):
            require(t['role']=='PM' or 'buffer' in str(val('Activities/tasks')).lower(), 'CONTROL '+key)
            continue
        for field in ('feature','unit','basis','source'):
            require(t[field].strip() and t[field].lower() not in ('tbd','n/a','unknown','engagement'), field+' '+key)
        require(bool(t.get('rate') is not None)==bool(t.get('fixed') is not None),'LINEAR PAIR')
        require(t['qty']>0 and math.isfinite(t['qty']) and val('Hands-on by'), 'SCOPE '+key)
        if 'rate' in t:
            require(t['fixed']>=0 and t['rate']>=0 and abs(t['fixed']+t['qty']*t['rate']-hours)<0.005, 'BASIS '+key)
        old = str(val('Deliverables')).split('\nSizing: ')[0]
        require(re.search(r'\d',old) and re.search(r'exit:\s*\S',old,re.I) and val('Sub-activities'), 'EXIT '+key)
        detail = f"{t['feature']} | {t['qty']} × {t['unit']} | {t['basis']} ({t['source']})"
        require(not re.search(r'\d\s*%|automation share|conversion factor',detail,re.I), 'INTERNAL '+key)
        require(refs[key] or re.search(r'[A-Z][A-Z0-9]+-[A-Z]',str(val('Trace') or '')), 'ORPHAN '+key)
        locations[key]=i
        rate=t.get('rate');fixed=t.get('fixed')
        formula=f'=ROUND({q}{i}*{h}{i}+{f}{i},2)' if rate is not None else t['hours']
        for j,value in enumerate([t['unit'],t['qty'],rate,fixed,formula,f'=ROUND({total}{i}-L{i},2)',t['basis']+' ('+t['source']+')',t['feature'],', '.join(refs[key]) or 'Rule: '+str(val('Trace'))]):
            c=s.cell(i,start+j);c._style=copy.copy(s.cell(i,5 if j in (0,6,7,8) else 12)._style)
            if j in (0,6,7,8):
                require(len(value)<=32767,'LENGTH');c.value=value;c.data_type='s'
            else:
                c.value=value;c.number_format='0.##'
        if refs[key]:s.cell(i,start+8).hyperlink=Hyperlink(ref=s.cell(i,start+8).coordinate,location=f"'RFP capability map'!A{positions[refs[key][0]]}")
    s.auto_filter.ref=f'A3:{letter(start+8)}{3+len(tasks)}'
    require(seen==set(tasks), 'TASK SET')
    title = 'RFP capability map'
    rows = spec['map']
    ids = [r[0] for r in rows if r[12]=='ID']
    require(len(ids)==len(set(ids))==len(spec['ids']) and set(ids)==set(spec['ids']), 'COVERAGE')
    require(len(rows)==spec['records'] and rows, 'RECORDS')
    m = wb[title] if title in wb.sheetnames else wb.create_sheet(title)
    require(m.max_row in (1,4+len(rows)), 'STALE MAP')
    headers = ['Reference','Requirement','Support','Feature','Constraint or evidence','Tasks','Owner','Priority','Description','Acceptance','Page','Trace','Record type','Scope disposition']
    if m.max_row==1:
        put(m,1,1,'Requirement coverage · review draft')
        m.merge_cells('A1:G1')
        for c,w in enumerate([19,46,23,37,55,25,25,16,60,52,11,14,16,30],1):
            m.column_dimensions[chr(64+c)].width=w
    for c,h in enumerate(headers,1):
        put(m,4,c,h)
        m.cell(4,c).font=Font(bold=True,color='FFFFFF')
        m.cell(4,c).fill=PatternFill('solid',fgColor='143B54')
    m.column_dimensions['N'].width=31
    for i,r in enumerate(rows,5):
        require(len(r)==14 and all(str(r[j] or '').strip() for j in (0,1,2,3,4,6,12,13)), 'MAP '+str(i))
        links=set(str(r[5] or '').split())
        require(links<=seen and (links or r[13] in ('Excluded','Customer-owned','Unresolved')), 'TRACE '+str(i))
        for c,v in enumerate(r,1):
            put(m,i,c,'' if v is None else str(v))
        for cell in m[i]:
            cell.font=Font(size=10,color='143B54');cell.fill=PatternFill('solid',fgColor='F1F6FA' if i%2 else 'FFFFFF')
        if links:
            k=r[5].split()[0];require(k in locations,'TRACE CONTROL')
            m.cell(i,6).hyperlink=Hyperlink(ref=f'F{i}',location=f"'Estimation'!D{locations[k]}")
    m.sheet_view.showGridLines=False;m.freeze_panes='C5';m.auto_filter.ref=f'A4:N{4+len(rows)}'
    m['A1'].value='Requirement coverage · revision '+str(model['meta']['revision']);m['A1']._style=copy.copy(s['A1']._style)
    m.page_setup.orientation='landscape';m.page_setup.fitToWidth=1;m.page_setup.fitToHeight=0;m.sheet_properties.pageSetUpPr.fitToPage=True;m.print_title_rows='1:4'
    wb.move_sheet(m,offset=-1)
    mt=wb['_meta'];mt['B1']='RC2';mt['B2']=fingerprint(wb)
    # Keep business-only fields in the workbook. Research, answers and approvals stay in the private model.
    public={k:spec[k] for k in ('tasks','map','ids','records','inventory','components','migration')}
    raw=json.dumps(public,ensure_ascii=False,separators=(',',':'));mt['B3']=digest(public);mt['B4']=digest({k:v for k,v in model.items() if k!='approval'})
    for j,i in enumerate(range(0,len(raw),12000),5):put(mt,j,2,raw[i:i+12000])

def restore(wb:object,model:dict)->None:
    """Restore public structured data; require review if any visible value changed."""
    if '_meta' not in wb.sheetnames or wb['_meta']['B1'].value!='RC2':return
    mt=wb['_meta'];spec=json.loads(''.join(mt.cell(i,2).value for i in range(5,mt.max_row+1)))
    require(digest(spec)==mt['B3'].value and fingerprint(wb)==mt['B2'].value,'REVISION: reconcile workbook edits against private model before reuse')
    check_inventory(spec);model['adaptive']=spec;model.pop('approval',None)

from datetime import date

def triage(evidence:dict, mode:str='A')->dict:
    """Return an askUserQuestions payload. Re-evaluate the evidence after each answer."""
    required=set('ownership partial takeover scope pm workspace uc duration waves'.split())
    if evidence['migration']:required.update(['source','objects','target'])
    require(evidence['sources'] and evidence['pattern_search'] and evidence['capabilities'],'RESEARCH')
    gaps=evidence['gaps'];require(required<={g['key'] for g in gaps},'DECISIONS')
    require(len({g['key'] for g in gaps})==len(gaps),'DUPLICATE')
    pending=[]
    for g in gaps:
        require(g['source'] in evidence['sources'] and g['fact'].strip() and g['status'] in ('confirmed','missing','conflict','assumed'),'PROVENANCE')
        if g['status'] in ('confirmed','assumed'):
            require(str(g.get('answer','')).strip() and (g['status']!='assumed' or g.get('accepted_by') or mode in ('T','Q')),'ANSWER');continue
        if g['key'] in required or g['blocking']:g=dict(g,blocking=True,material=True)
        if g['material']:pending.append(g)
    selected=card(pending);questions=[]
    for g in selected:
        require(g['decision'].strip() and g['recommended'] in g['options'],'CHOICES')
        options=[{'id':str(j+1),'label':v+(' (recommended)' if v==g['recommended'] else '')} for j,v in enumerate(g['options'])]
        questions.append({'id':g['key'],'question':f"{g['fact']} ({g['source']}). {g['decision']} {g['impact']} · {g['swing']} h swing",'options':options})
    return {'questions':[] if mode in ('T','Q') else questions,'unresolved':[g['key'] for g in pending], 'blockers':[g['key'] for g in pending if g['blocking']], 'fingerprint':digest(evidence)}

def specialist(m:dict)->None:
    """Validate estate-specific support without disclosing private sizing assumptions."""
    import yaml
    q=m['adaptive'];tasks=q['tasks'];meta=m['meta']
    mig={r['activity'].split(' · ')[0] for r in m['rows'] if 'MIG-' in r['trace']}
    required=bool(mig or meta.get('migration') or 'MIG' in meta.get('packs',[]) or q['estates'])
    require(q['migration'] is required and (not required or (mig and q['estates'])),'MIGRATION')
    for v in q['accelerators']+q['estates']:
        require(all(str(v.get(k) or '').strip() for k in ('source','target','stage','evidence','as_of','fit','fallback','owner','validation')),'ACCELERATOR')
        require(date.fromisoformat(v['as_of'])<=date.fromisoformat(meta.get('cutoff') or date.today().isoformat()),'CUTOFF')
        require(v['fit'] in ('applicable','manual','pilot') and (v['fit']=='manual' or v['stage'] in ('GA','Beta')),'FIT')
        require(v['stage']!='Beta' or v['fit']!='applicable','PILOT')
    if not required:return
    cov=yaml.safe_load((Path(__file__).resolve().parents[1]/'migration/reference/coverage.yaml').read_text())
    coverage={item['source'].lower():item for item in cov['sources']};covered=set()
    for e in q['estates']:
        require(e['tasks'] and e['pilot'] and e['remaining'] and e['method'] and e['rebaseline'],'ESTATE')
        observed=coverage.get(e['source'].lower(),{}).get(e['target'])
        require(e['fit']=='manual' or (observed==e['stage'] and e['target'] in ('databricks_sql','pyspark','sdp','lakeflow_designer','lakeflow_jobs')),'COVERAGE')
        for k in e['tasks']:
            require(k in tasks and 'rate' not in tasks[k] and 'fixed' not in tasks[k] and not tasks[k].get('control'),'SPECIALIST');covered.add(k)
    require(mig<=covered,'ESTATE TASKS')

def public_text(q:dict)->str:
    """Restrict workbook fields and run customer-facing guard checks on additions."""
    allowed={'role','control','hours','qty','unit','rate','fixed','source','feature','basis'}
    for k,t in q['tasks'].items():
        require(set(t)<=allowed and all(type(t[j]) in (float,int) and math.isfinite(t[j]) and t[j]>=0 for j in allowed.intersection({'rate','fixed','hours','qty'},set(t))),'TASK FORMAT')
        require(not t.get('control') or set(t)<={'role','hours','control'},'CONTROL')
    text=json.dumps([q['map'],q['tasks']],ensure_ascii=False,allow_nan=False)
    require(not re.search(r'automation share|conversion factor|conversion (?:rate|share)|internal accelerator|ENG-\d+|\d+\s*%\s*(?:automated|automatable|conversion)',text,re.I),'INTERNAL')
    return text

from graphlib import TopologicalSorter
from decimal import Decimal, ROUND_HALF_UP

def spread(hours:float, weeks:list)->list:
    """Allocate within the existing window by largest remainder, preserving hundredths."""
    require(sum(weeks)>0 and hours>=0 and all(v>=0 for v in weeks),'WINDOW')
    cents=round(hours*100);parts=[cents*w/sum(weeks) for w in weeks];out=[int(x) for x in parts]
    for j in sorted(range(len(out)),key=lambda i:out[i]-parts[i])[:cents-sum(out)]:out[j]+=1
    return [v/100 for v in out]

def quantify(m:dict)->dict:
    """Independent arithmetic check. Do not replace the skill's SQL acceptance check."""
    meta=m['meta'];rows=m['rows'];n=len(rows[0]['weeks']);roles=['FDE','PM','Partner']
    require(n and all(len(r['weeks'])==n and all(isinstance(w,(float,int)) and math.isfinite(w) and w>=0 for w in r['weeks']) for r in rows),'WEEKS')
    weekly={k:[round(sum(r['weeks'][j] for r in rows if r['resource']==k),2) for j in range(n)] for k in roles}
    total={k:round(sum(v),2) for k,v in weekly.items()};sold=meta.get('partner_sold_by_databricks',False)
    bill=[k for k in roles if total[k] and (k!='Partner' or sold)];rates=m.get('rates',{})
    fee=float(sum((Decimal(str(total[k]))*Decimal(str(rates[k])) for k in bill),Decimal(0)).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)) if meta.get('region','').lower()=='india' and all(type(rates.get(k)) in (int,float) for k in bill) else None
    cap=min(40,meta['pace_hpw'])*meta['fde_count'];require(cap>0,'PACE')
    limits={'FDE':cap,**{k:v for k,v in m['adaptive'].get('capacity',{}).items() if k in ('PM','Partner')}}
    over=[(k,j+1,round(h-limits[k],2)) for k in limits for j,h in enumerate(weekly[k]) if h>limits[k]+0.001]
    headcount=[sum(math.ceil(sum(r['weeks'][j] for r in rows if r['resource']=='Partner' and r['partner_role']==s)/40) for s in {r['partner_role'] for r in rows if r['resource']=='Partner'}) for j in range(n)]
    return dict(hours=total,weekly=weekly,billed=sum(total[k] for k in bill),fee=fee,over=over,partner_by_role_min=headcount,unverified=[k for k in roles if total[k] and k not in limits])

def revise(source:dict,changes:dict)->dict:
    """Propagate explicit quantity dependencies, never alter approved files or override specialist sizing."""
    m=copy.deepcopy(source);m.pop('approval',None);q=m['adaptive'];specialist(m);check_inventory(q)
    rows={r['activity'].split(' · ')[0]:r for r in m['rows']};tasks=q['tasks'];drivers=q['drivers'];links=q.get('links',{})
    require(set(rows)==set(tasks) and changes and changes.keys()<=drivers.keys() and links.keys()<=tasks.keys(),'KEY')
    require(all(math.isfinite(v) and v>0 for v in changes.values()),'QUANTITY')
    graph={k:([v['parent']] if 'parent' in v else []) for k,v in links.items()};changed={};review=[]
    for k in TopologicalSorter(graph).static_order():
        require(k in links,'PARENT');rule=links[k];t=tasks[k];r=rows[k];parent=rule.get('parent');d=rule.get('driver')
        require(bool(parent)!=bool(d) and not t.get('control'),'LINK')
        if parent:
            if parent not in changed:continue
            old=source['adaptive']['tasks'][parent]['qty'];new=tasks[parent]['qty']
        else:
            if d not in changes:continue
            old=drivers[d]['value'];new=changes[d]
        factor=rule.get('multiplier',1);require(factor>0 and abs(old*factor-t['qty'])<0.0001,'STALE LINK')
        require('rate' in t and not rule.get('specialist') and not (r.get('sizing') or {}).get('tier'),'SPECIALIST REVIEW '+k)
        require(abs(sum(r['weeks'])-t['hours'])<0.005 and abs(t['fixed']+t['qty']*t['rate']-t['hours'])<0.005,'BASELINE')
        qty=new*factor;hours=round(t['fixed']+qty*t['rate'],2);changed[k]=round(hours-t['hours'],2)
        t.update(qty=qty,hours=hours,basis=f"{t['fixed']} h fixed + {qty} × {t['rate']} h = {hours} h")
        r['weeks']=spread(hours,r['weeks']);review.append(k)
    require(changed and set(changes)<={v.get('driver') for v in links.values()},'UNLINKED')
    for d,v in changes.items():drivers[d].update(value=v,status='pending confirmation')
    buffers=[k for k,r in rows.items() if r['effort']=='Buffer' and r['resource']=='FDE'];require(len(buffers)==1,'BUFFER')
    b=buffers[0];technical=sum(Decimal(str(w)) for r in rows.values() if r['resource']=='FDE' and r['effort']!='Buffer' and r.get('layer','technical')=='technical' for w in r['weeks'])
    beta=q.get('beta_hours',0);require(not q['migration'] or 'beta_hours' in q,'BETA REVIEW')
    hours=float((technical*Decimal('0.15')+Decimal(str(beta))).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))
    changed[b]=round(hours-tasks[b]['hours'],2);tasks[b]['hours']=hours;rows[b]['weeks']=spread(hours,rows[b]['weeks'])
    meta=m['meta'];meta['revision']=int(meta['revision'])+1;meta['version']=int(meta['version'])+1
    q['pending']=review+['linked requirements, assumptions, scenarios, staffing, approvals and SOW terms']
    q['impacted']=[a[0] for a in q['map'] if set((a[5] or '').split()).intersection(review)]
    q['delta']=changed;meta['what_changed']='Recomputed '+', '.join(changed)+'; review required.'
    return {'model':m,'before':quantify(source),'after':quantify(m),'delta':changed,'review':q['pending'],'references':q['impacted']}

def exposures(m:dict)->dict:
    """Compute independent sensitivities; never add correlated scenarios."""
    result={}
    for d,driver in m['adaptive']['drivers'].items():
        if 'adverse' not in driver:continue
        try:
            x=revise(m,{d:driver['adverse']});result[d]={k:v for k,v in x.items() if k!='model'}
        except ValueError as exc:result[d]={'review':str(exc)}
    return result

def approve_check(m:dict)->dict:
    """For coordinated delivery only; check exact approval and prevent stale scopes."""
    import validate_estimate as ve
    q=m['adaptive'];ap=m.get('approval',{});require(not q.get('pending') and ap.get('approved_by') and ap.get('revision')==m['meta']['revision'] and ap.get('snapshot_sha256')==ve.snapshot_hash(m),'APPROVAL')
    require(not [v for v in ve.run(m,mode='A') if v['severity']=='ERROR'],'VALIDATION')
    totals=quantify(m);require(not totals['over'],'CAPACITY');return totals

def summary(m:dict)->str:
    """Customer-facing reconciliation shared by scoping and SOW."""
    t=quantify(m);h=t['hours'];sold=m['meta'].get('partner_sold_by_databricks');fee='rate confirmation required' if t['fee'] is None else f"USD {t['fee']:,.2f}"
    return f"Revision {m['meta']['revision']} | FDE {h['FDE']:g} h | PM {h['PM']:g} h | Partner {h['Partner']:g} h ({'included' if sold else 'separate'}) | Databricks {t['billed']:g} h | {fee}"

def reconcile(wb:object,private:dict)->dict:
    """Rejoin private evidence only for the matching unedited public workbook."""
    partial={};restore(wb,partial);public=partial['adaptive']
    require(all(private['adaptive'].get(k)==v for k,v in public.items()),'SOURCE MISMATCH')
    require(wb['_meta']['B4'].value==digest({k:v for k,v in private.items() if k!='approval'}),'SNAPSHOT MISMATCH')
    return copy.deepcopy(private)

def deliver(m:dict,out:Path,sow:bool=False)->dict:
    """Render once into a new folder and expose only after all postchecks pass."""
    import tempfile, time, os
    import build_estimates_xlsx as book,build_scoping_docx as scope,validate_estimate as ve,read_estimates_xlsx as rd
    from docx import Document
    start=time.monotonic();require(not out.exists(),'VERSION EXISTS');totals=approve_check(m)
    require(not book.validate(m),'WORKBOOK INPUT')
    q=m['adaptive'];require('discovery' in q and q['discovery']['migration']==q['migration'] and not triage(q['discovery'])['unresolved'],'BLOCKERS')
    require(q.get('reviewed_scope') and q.get('sql_totals')==totals['hours'] and q.get('sql_fee')==totals['fee'],'SQL OR SCOPE REVIEW')
    require(q.get('staffing_review') and q.get('accelerator_review'),'REVIEW')
    require(q.get('sql_fee','missing')==totals['fee'],'FEE CHECK')
    require(all(t.get('control') or (t.get('qty') and t.get('unit') and t.get('feature')) for t in q['tasks'].values()),'COMPONENTS')
    text=q['reviewed_scope']+'\n\n## Reconciliation\n\n'+summary(m)+'\n\n## Component scope and acceptance\n\n'
    for row in m['rows']:
        t=q['tasks'][row['activity'].split(' · ')[0]]
        if not t.get('control'):text+=f"* {row['activity']} — {t['feature']}: {t['qty']} × {t['unit']}; {t['role']} {t['hours']} h. {row['deliverable']}\n"
    require(not ve.check_guards(m,{'scope':text},ve.load_customer_names(str(Path(__file__).resolve().parents[1]))),'SCOPING GUARD')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        tmp=Path(tmp);p=tmp/'Estimates.xlsx';book.build(m,p);wb=load_workbook(p)
        reconcile(wb,m);recovered,warnings=rd.read(wb);require(not warnings and [r['weeks'] for r in recovered['rows']]==[r['weeks'] for r in m['rows']],'READBACK')
        require(not book.self_check(m,wb),'WORKBOOK');docs=[tmp/'Scoping.docx'];scope.render(text,str(docs[0]));require(not scope.self_check(text,str(docs[0])),'SCOPING')
        if sow:
            import build_sow_docx as sw
            require(m.get('sow') and not sw.validate(m),'SOW INPUT');docs.append(tmp/'Statement_of_Work.docx');sw.to_docx(m,str(docs[-1]));require(not sw.self_check(m,str(docs[-1])),'SOW CHECK')
        checked={}
        for doc in docs:
            d=Document(doc);visible='\n'.join([r.text for r in d.paragraphs]+[c.text for t in d.tables for r in t.rows for c in r.cells]);checked[doc.name]=visible
            require(summary(m) in visible and all(k+' ·' in visible for k,t in q['tasks'].items() if not t.get('control')),'DOC DRIFT')
        names=ve.load_customer_names(str(Path(__file__).resolve().parents[1]));require(names and not ve.check_guards(m,checked,names),'DOC LEAK')
        require(not out.exists(),'EXISTS');out.mkdir()
        for path in [p]+docs:os.rename(path,out/path.name)
    return {'status':'ok','revision':m['meta']['revision'],'totals':totals,'render_seconds':time.monotonic()-start}

def score(campaign:dict)->dict:
    """Offline, post-lock scoring only. Independent reviewers control references and attest isolation."""
    import statistics as st
    runs=campaign['runs'];refs=campaign['references'];locks=campaign['locks'];metrics={};fail=[]
    require(len(refs)==30 and sum(x['migration'] is True for x in refs.values())==15,'COHORT')
    require(len(runs)==len(locks)==180 and len({r['session'] for r in runs})==180,'INDEPENDENCE')
    require(len({r['input_sha256'] for r in refs.values()})==30 and all(r.get('custodian') and r['hours']>0 and r['independent'] is True for r in refs.values()),'ISOLATION')
    for r in runs:
        ref=refs[r['case']];key=r['session']
        require(r['input_sha256']==ref['input_sha256'] and r['blind'] is True and digest(r)==locks[key],'LOCK')
        require(all(math.isfinite(r[col]) and r[col]>0 for col in ('hours','seconds','revision_seconds')),'MEASURE')
        require(r['version'] in ('control','rc2') and r['repeat'] in (1,2,3),'RUN')
    for case,ref in refs.items():
        for version in ('control','rc2'):
            group=[r for r in runs if r['case']==case and r['version']==version]
            require(sorted(r['repeat'] for r in group)==[1,2,3],'REPEATS')
            med=st.median(r['hours'] for r in group);errors=[]
            for r in group:
                error=abs(r['hours']/ref['hours']-1);errors.append(error)
                if version=='control':continue
                if error>0.2000001 or abs(r['hours']/med-1)>0.1000001:fail.append((case,r['repeat'],'hours or spread'))
                for col,limit in [('scope',.8),('assumptions',.7),('exclusions',.7)]:
                    gold=set(ref[col]);require(gold,'EMPTY RUBRIC')
                    if len(gold.intersection(r[col]))/len(gold)<limit:fail.append((case,r['repeat'],col))
                if r['seconds']>420 or r['revision_seconds']>90:fail.append((case,r['repeat'],'time'))
            metrics[case,version]=st.mean(errors)
    means={}
    for segment in ('all','migration','other'):
        pool=[k for k in refs if segment=='all' or refs[k]['migration']==(segment=='migration')]
        means[segment]={v:st.mean(metrics[k,v] for k in pool) for v in ('control','rc2')}
        if means[segment]['rc2']>means[segment]['control']+(0 if segment=='migration' else .05):fail.append((segment,'regression'))
    return {'runs':len(runs),'mean_absolute_percentage_error_fraction':means,'violations':fail,'status':'hold' if fail else 'review required','production_approved':False}

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('operation',choices=['triage','exposure','revise','check','deliver','score']);parser.add_argument('input',type=Path);parser.add_argument('--mode',default='A');parser.add_argument('--changes',type=Path);parser.add_argument('--out',type=Path);parser.add_argument('--sow',action='store_true');args=parser.parse_args()
    value=json.loads(args.input.read_text(encoding='utf-8'));op=args.operation
    if op=='triage':result=triage(value,args.mode)
    elif op=='revise':
        result=revise(value,json.loads(args.changes.read_text(encoding='utf-8')))
        with args.out.open('x',encoding='utf-8') as f:json.dump(result.pop('model'),f,ensure_ascii=False,allow_nan=False)
    elif op=='exposure':result=exposures(value)
    elif op=='check':
        import validate_estimate as ve
        issues=ve.run(value);result={'totals':quantify(value),'findings':issues}
        if any(v['severity']=='ERROR' for v in issues):print(json.dumps(result));sys.exit(2)
    elif op=='deliver':result=deliver(value,args.out,args.sow)
    else:result=score(value)
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))
