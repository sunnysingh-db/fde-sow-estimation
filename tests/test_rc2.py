"""Portable candidate tests; no client workbooks or reference answers."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'render'))
from pathlib import Path
import json, copy, pytest
from openpyxl import load_workbook
import adaptive as a, build_estimates_xlsx as x,read_estimates_xlsx as reader

def sample()->dict:
    """Fictional two-component dependency model."""
    m=json.loads((Path(__file__).parents[1]/'render/example-estimate.json').read_text());m['meta'].update(revision=1,pace_hpw=30,fde_count=1,region='india',packs=['DE']);m['rates']={'FDE':100,'PM':50}
    m.pop('scenarios',None);m['rows']=[];q=m['adaptive']=dict(inventory={},components={},tasks={},map=[],ids=[],records=2,migration=False,estates=[],accelerators=[],drivers={},decisions={})
    for i,(token,feature,hours) in enumerate([('T1','Lakeflow Jobs',12),('T2','Unity Catalog',8),('B','Buffer',3)]):
        r=dict(activity=token+' · Review '+feature,workstream='01 Engineering',phase='Advisory',effort='Advisory' if i<2 else 'Buffer',resource='FDE',weeks=[hours,0],ownership='Databricks',hands_on_by='Customer',trace='R1',sub_activities='Review customer configuration',deliverable='1 record; exit: 2 checks pass')
        m['rows'].append(r);t=q['tasks'][token]=dict(role='FDE',control=i==2,hours=hours)
        if i==2:continue
        t.update(feature=feature,unit='source',qty=2,rate=hours//2,fixed=0,basis='Per source',source='design');q['components'][token]=feature
        ref='R'+str(i+1);q['map'].append([ref,'Review '+feature,'Partial',feature,'Customer builds',token,'Customer','Must','Review','Two checks','1',ref,'ID','Included']);q['ids'].append(ref);q['inventory'][ref]=[q['map'][-1][1],'Partial',token]
    return m

def test_roundtrip(tmp_path:Path)->None:
    """Nonpartner; intentionally change a driver to ensure no stale reuse."""
    m=sample();p=tmp_path/'check.xlsx';x.build(m,p);w=load_workbook(p);assert len(w.sheetnames)==8
    assert reader.read(p)[0]['adaptive']['tasks']==m['adaptive']['tasks']
    w['Estimation']['R4']=999;w.save(p)
    with pytest.raises(ValueError,match='REVISION'):reader.read(p)

def test_cards()->None:
    keys='ownership partial takeover scope pm workspace uc duration waves'.split()
    gaps=[dict(key=k,source='p1',fact='Conflicting statements',decision='Confirm '+k,impact='Build allocation',swing=i,options=['Customer','Partner'],recommended='Partner',status='conflict',blocking=False,material=True) for i,k in enumerate(keys)]
    ev=dict(gaps=gaps,sources=['p1'],pattern_search=['x'],capabilities=['Jobs'],migration=False)
    assert [i['id'] for i in a.triage(ev)['questions']]==keys[::-1][:5]
    assert a.triage(ev,'T')['questions']==[]
    for g in gaps[-5:]:g.update(status='confirmed',answer='Partner')
    assert len(a.triage(ev)['questions'])==4
    gaps.pop()
    with pytest.raises(ValueError):a.triage(ev)

def test_migration()->None:
    m=sample();q=m['adaptive'];m['rows'][0]['trace']='MIG-CODE'
    with pytest.raises(ValueError):a.specialist(m)
    estate=dict(source='Amazon Redshift',target='databricks_sql',stage='GA',as_of='2026-01-01',evidence='coverage',owner='lead',validation='manual checks',fit='applicable',fallback='manual',method='specialist',tasks=['T1'],pilot='subset',remaining='2',rebaseline='pilot exit')
    q.update(migration=True,estates=[estate]);m['meta']['cutoff']='2026-12-24'
    with pytest.raises(ValueError,match='SPECIALIST'):a.specialist(m)
    for k in ('fixed','rate'):q['tasks']['T1'].pop(k)
    a.specialist(m);estate['target']='sdp'
    with pytest.raises(ValueError,match='COVERAGE'):a.specialist(m)

def test_dependency_graph()->None:
    m=sample();q=m['adaptive'];q.update(drivers={'n':{'value':2,'adverse':3}},links={'T1':{'driver':'n'},'T2':{'parent':'T1'}});m['approval']={'approved_by':'test only'}
    p=a.revise(m,{'n':3});assert p['after']['hours']['FDE']==34.5 and p['after']['over']==[('FDE',1,4.5)]
    assert p['delta']=={'T1':6,'T2':4,'B':1.5} and 'approval' not in p['model'] and m['adaptive']['tasks']['T1']['qty']==2
    assert a.exposures(m)['n']['delta']==p['delta']
    with pytest.raises(ValueError): a.approve_check(p['model'])
    q['links']['T1']={'parent':'T2'}
    with pytest.raises(ValueError):a.revise(m,{'n':3})

def test_currency()->None:
    m=sample();m['rows'][0]['weeks']=[12.01,0];m['rates']['FDE']=162.5
    assert a.quantify(m)['fee']==3739.13
    m['meta']['region']='unknown';assert a.quantify(m)['fee'] is None

def test_three_files(tmp_path:Path,monkeypatch:object)->None:
    """Simulated only on bundled fictional data, never entered in an approval ledger."""
    import build_sow_docx as sw,build_scoping_docx as sc,validate_estimate as ve,review_card as review
    if not ve.load_customer_names(str(Path(__file__).parents[1])):pytest.skip('Private check unavailable')
    monkeypatch.setattr(sw,'get_logo',lambda *_: None);monkeypatch.setattr(sc,'get_logo',lambda *_: None)
    m=json.loads((Path(__file__).parents[1]/'render/example-estimate-partner.json').read_text());m['sow']['gantt_visual']=False
    q=m['adaptive']=dict(inventory={},tasks={},components={},map=[],ids=[],records=10,migration=False,estates=[],accelerators=[],drivers={},decisions={},reviewed_scope='# Exercise only',staffing_review='fixture',accelerator_review='fixture',sql_totals={'FDE':214,'Partner':120,'PM':30},sql_fee=38337.5)
    q['discovery']=dict(migration=False,sources=['fixture'],pattern_search=['fixture'],capabilities=['Genie'],gaps=[dict(key=k,source='fixture',fact='test',answer='fixture',status='confirmed') for k in 'ownership partial takeover scope pm workspace uc duration waves'.split()])
    for i,r in enumerate(m['rows']):
        k='T'+str(i);r['activity']=k+' · '+r['activity'];t=q['tasks'][k]=dict(control=i>=10,role=r['resource'],hours=sum(r['weeks']))
        if i>=10:continue
        r.setdefault('hands_on_by','Engineering');r['deliverable']+='; exit: 1 documented review';feature=r['activity'].split(' · ')[1];q['components'][k]=feature;t.update(feature=feature,qty=1,unit='package',basis='Reviewed scope',source='fixture')
        ref='U'+str(i);q['inventory'][ref]=[feature,'Partial',k];q['map'].append([ref,feature,'Partial',feature,'Test',k,'Lead','Must','Review','Signed','1',ref,'ID','Included']);q['ids'].append(ref)
    assert not [v for v in ve.run(m) if v['severity']=='ERROR']
    approved=review.approve(m,'simulated unit test only');out=tmp_path/'revision1';assert a.deliver(approved,out,True)['status']=='ok'
    assert all((out/n).stat().st_size>1000 for n in ['Estimates.xlsx','Scoping.docx','Statement_of_Work.docx'])
    approved['rows'][0]['weeks'][0]+=1
    with pytest.raises(ValueError,match='APPROVAL'):a.deliver(approved,tmp_path/'stale',True)

def test_scorer_contract()->None:
    """Only exercise the scoring function. Fabricated records are not benchmarks."""
    refs={str(i):dict(migration=i<15,input_sha256=a.digest(i),independent=True,custodian='test',scope=['a'],assumptions=['b'],exclusions=['c'],hours=100) for i in range(30)}
    runs=[dict(case=k,version=v,repeat=j,session=f'{k}-{v}-{j}',input_sha256=r['input_sha256'],blind=True,scope=['a'],assumptions=['b'],exclusions=['c'],hours=100,seconds=400,revision_seconds=75) for k,r in refs.items() for v in ('control','rc2') for j in range(1,4)]
    c=dict(references=refs,runs=runs,locks={v['session']:a.digest(v) for v in runs});assert a.score(c)['status']=='review required' and a.score(c)['production_approved'] is False
    runs[-1]['hours']=125
    with pytest.raises(ValueError,match='LOCK'):a.score(c)
    c['locks'][runs[-1]['session']]=a.digest(runs[-1]);assert a.score(c)['status']=='hold'
    runs[-1]['blind']=False;c['locks'][runs[-1]['session']]=a.digest(runs[-1])
    with pytest.raises(ValueError,match='LOCK'):a.score(c)
    runs[-1]['session']=runs[0]['session']
    with pytest.raises(ValueError,match='INDEPENDENCE'):a.score(c)
    runs.pop()
    with pytest.raises(ValueError):a.score(c)

@pytest.mark.parametrize('field,value',[('qty',0),('qty',9),('feature','generic'),('hours',10),('rate',-1),('control',True),('source','automation share')])
def test_adversarial(tmp_path:Path,field:str,value:object)->None:
    m=sample();m['adaptive']['tasks']['T1'][field]=value
    with pytest.raises(ValueError):x.build(m,tmp_path/'fail.xlsx')
    assert not (tmp_path/'fail.xlsx').exists()
