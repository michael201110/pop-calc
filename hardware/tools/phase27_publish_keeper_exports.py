"""Publish verified v11 mechanical deltas, preserving the complete v10 evidence.

No CAD generation or PCB edits. Reuses hash-identical unchanged part exports;
reports distinguish earlier reopens from the four freshly reopened part families.
"""
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[2]
CAD=ROOT/'hardware/mechanical/fusion360/Phase27Prototype'
OUT=Path(r'D:/popcalc-offload/phase27-guide-keepers')


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def write(p,x):Path(p).write_text(json.dumps(x,indent=2),encoding='utf8')


def main():
    new=read(OUT/'exports.json');verified=read(OUT/'reopen.json');mesh=read(OUT/'mesh.json')
    assert verified['result']==mesh['result']=='PASS'
    assert len(verified['STEP'])==4 and len(verified['native'])==3
    assert verified['geometry_fault_injection']['rejected']
    assert new['version']==11 and new['parameters']==208 and new['timeline']==1640
    old=read(CAD/'reports/current-exports.json')
    assert old['version']==10 and len(old['parts'])==24, 'One-shot publication; preserve subsequent work'
    old_reopen=read(CAD/'reports/reopen-validation.json')
    old_mesh=read(CAD/'reports/mesh-validation.json')
    for item in old_reopen['STEP']:assert sha(ROOT/item['step'])==item['sha256']
    for item in old_mesh['meshes']:assert sha(ROOT/item['stl'])==item['sha256']
    for item in verified['native']:assert sha(item['file'])==item['sha256']
    for item in mesh['meshes']:assert sha(item['stl'])==item['sha256']
    for name in ['current-exports.json','reopen-validation.json','mesh-validation.json']:
        dst=OUT/('v10-'+name)
        assert not dst.exists()
        shutil.copy2(CAD/'reports'/name,dst)
    byname={r['part']:r for r in new['parts']}
    changed=set();parts=[]
    for prior in old['parts']:
        name=prior['part']
        if name not in byname:
            parts.append({**prior,'export_source_version':10,'verification':'Unchanged source part; existing hash-verified v10 export/reopen evidence reused'})
            continue
        item=byname[name];changed.add(name)
        for kind in ['step','stl']:
            assert sha(item[kind])==item[kind+'_sha256']
            dst=ROOT/prior[kind]
            backup=OUT/'v10-parts'/dst.name
            backup.parent.mkdir(parents=True,exist_ok=True)
            assert not backup.exists()
            shutil.copy2(dst,backup);shutil.copy2(item[kind],dst)
        parts.append({**prior,**{k:v for k,v in item.items() if k not in ['step','stl']},
                      'export_source_version':11,'bodies':1,'verification':'Fresh v11 native Boolean equivalence and STEP reopen; mesh validated'})
    for item in new['parts']:
        if item['part'] in changed:continue
        row=dict(item)
        for kind,folder in [('step','step'),('stl','print-fit')]:
            src=Path(item[kind]);dst=CAD/'exports'/folder/src.name
            assert not dst.exists()
            shutil.copy2(src,dst)
            row[kind]=str(dst.relative_to(ROOT))
        parts.append({**row,'bodies':1,'export_source_version':11,'verification':'Fresh v11 native Boolean equivalence and STEP reopen; mesh validated'})
    assert len(parts)==26
    current={'document':new['document'],'version':11,'lineage':new['lineage'],'parameters':208,'timeline':1640,
             'native':str(Path(new['review_native']).relative_to(ROOT)),
             'canonical_native':str(Path(new['canonical_native']).relative_to(ROOT)),
             'parts':parts,'manufacturing_release':False,
             'verification_scope':'Four changed/new v11 part families;22 unchanged v10 families reused by hash.7 independent earlier process specimens remain separate.',
             'delta_evidence':str(OUT/'exports.json'),'prior_v10_manifest':str(OUT/'v10-current-exports.json')}
    write(CAD/'reports/current-exports.json',current)
    replaced={p[k] for p in old['parts'] if p['part'] in changed for k in ['step']}
    step_results=[{**i,'export_source_version':10,'verification_scope':'Unchanged file and source family; prior actual reopen'} for i in old_reopen['STEP'] if i['step'] not in replaced]
    for item in new['parts']:
        published=next(p for p in parts if p['part']==item['part'])
        proof=next(r for r in verified['STEP'] if r['sha256']==item['step_sha256'])
        step_results.append({**proof,'step':published['step'],'bbox_mm':proof['bounds_mm'],
                             'export_source_version':11,'verification_scope':'Fresh actual Fusion reopen and bidirectional Boolean comparison'})
    assert len(step_results)==33
    natives=[{**i,'native':i['file'],'errors':[],'export_source_version':11} for i in verified['native']]
    for item in old_reopen['native']:
        if 'fit_coupons' in item['native']:
            assert sha(ROOT/item['native'])==item['sha256']
            natives.append({**item,'verification_scope':'Independent unchanged native process specimens; prior actual reopen'})
    write(CAD/'reports/reopen-validation.json',{'result':'PASS','STEP':step_results,'native':natives,
        'verification_scope':'29 unchanged previously reopened STEP files plus4 freshly reopened v11 files;3 v11 native archives plus independent unchanged coupon native.',
        'original_clean':True,'physical_tested':False,'manufacturing_released':False,
        'delta_evidence':str(OUT/'reopen.json'),'prior_evidence':str(OUT/'v10-reopen-validation.json')})
    protected=read(ROOT/'hardware/validation/phase27-current/source-before.json')
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    write(OUT/'publication.json',{'result':'PASS','part_families':26,'STEP_provenance_records':33,
        'changed_existing_parts':sorted(changed),'new_keeper_families':2,
        'protected_production_files_unchanged':len(protected),
        'current_manifest_sha256':sha(CAD/'reports/current-exports.json'),
        'physical_tested':False,'manufacturing_release':False})
    print('Published26 part families;33 STEP provenance records distinguish reused and fresh checks. PCB unchanged.')


if __name__=='__main__':main()
