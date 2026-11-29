"""Publish the verified v12 native/part delta; preserve v11 provenance on SD.

Unchanged part exports are reused only with matching hashes and the native
construction verifier's exact bidirectional-solid comparison. No PCB edits.
"""
from pathlib import Path
import hashlib
import json
import os
import shutil
import sys

R=Path(__file__).resolve().parents[2]
CAD=R/'hardware/mechanical/fusion360/Phase27Prototype'
OUT=Path(r'D:/popcalc-offload/phase27-guide-pin-relief')
sys.path.insert(0,str(R/'hardware/tools'))
from phase27_validate_meshes import validate

read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
write=lambda p,v:Path(p).write_text(json.dumps(v,indent=2)+'\n',encoding='utf8')


def main():
    new=read(OUT/'exports.json');proof=read(OUT/'reopen.json');construction=read(OUT/'construction.json')
    service=read(OUT/'service.json');registration=read(Path(r'D:/popcalc-offload/phase27-guide-pin-fit/v12-pin-fit.json'))
    dimensions=read(OUT/'dimensions.json');camera=read(OUT/'camera-delta.json')
    assert new['version']==12 and new['parameters']==217
    assert construction['parameters']==new['parameters'] and construction['timeline']==new['timeline']
    assert construction['unchanged_exact_solid_count']==90 and len(construction['changed'])==7
    assert proof['result']=='PASS' and len(proof['STEP'])==3
    assert len(proof['native'])+len(proof['equivalent_native_archives'])==3
    assert proof['geometry_fault_injection']['rejected']
    assert service['service_poses']==209 and service['expected_lock_cases']==13
    assert service['source_native_sha256']==construction['candidate_sha256']
    assert not any(row['interferences'] for row in service['service'])
    assert registration['parameters']==new['parameters'] and registration['timeline']==new['timeline']
    assert registration['source_native_sha256']==new['native_sha256']
    assert dimensions['source_native_sha256']==camera['source_native_sha256']==new['native_sha256']
    assert dimensions['parameter_test']['all_97_restored_solids_bidirectionally_equivalent']
    assert dimensions['saved_source_reopened_clean']
    assert camera['all_added_front_and_keeper_material_contained']
    assert camera['conservative_added_material_camera_clearance_lower_bound_mm']>21
    for item in registration['keepers']:
        for p in item['probes']:
            expected=abs(p['pin_offset_mm'])>(.4 if p['axis']=='y' else .1)
            assert p['positive_volume_interference']==expected,p
    old=read(CAD/'reports/current-exports.json')
    assert old['version']==11 and len(old['parts'])==26, 'One-shot publication; do not overwrite subsequent work'
    assert old==read(OUT/'before-current-exports.json')
    before_reopen=read(CAD/'reports/reopen-validation.json')
    before_mesh=read(CAD/'reports/mesh-validation.json')
    for row in before_reopen['STEP']:assert sha(R/row['step'])==row['sha256']
    for row in before_mesh['meshes']:assert sha(R/row['stl'])==row['sha256']
    for row in proof['native']:assert sha(row['file'])==row['sha256']
    meshes=[validate(item) for item in new['parts']]
    write(OUT/'mesh.json',{'result':'PASS','meshes':meshes,'physical_tested':False})
    assert len(meshes)==3
    for name in ['reopen-validation.json','mesh-validation.json','case-fastener-fit.json',
                 'final-native-audit.json','repaired-motion.json']:
        dest=OUT/('v11-'+name)
        assert not dest.exists()
        shutil.copy2(CAD/'reports'/name,dest)
    shutil.copy2(R/'hardware/validation/phase27/keyboard-native-current.json',OUT/'v11-keyboard-native-current.json')
    changed={p['part']:p for p in new['parts']}
    operations=[];parts=[]
    for prior in old['parts']:
        if prior['part'] not in changed:
            parts.append({**prior,'current_source_equivalence':'v12 exact native comparison: unchanged family'})
            continue
        item=changed[prior['part']]
        for kind in ['step','stl']:
            assert sha(item[kind])==item[kind+'_sha256']
            dst=R/prior[kind];backup=OUT/'v11-parts'/dst.name
            backup.parent.mkdir(parents=True,exist_ok=True)
            assert not backup.exists()
            shutil.copy2(dst,backup)
            operations.append((Path(item[kind]),dst))
        parts.append({**prior,**{k:v for k,v in item.items() if k not in ['step','stl']},
                      'bodies':1,'export_source_version':12,
                      'verification':'Actual v12 STEP reopen and bidirectional native Boolean equivalence; mesh topology/bounds pass'})
    operations.extend([(Path(new['canonical_native']),R/old['canonical_native']),
                       (Path(new['review_native']),R/old['native'])])
    protected=read(R/'hardware/validation/phase27-j1-approved/source-after.json')
    assert all(sha(R/p)==h for p,h in protected.items())
    for src,dst in operations:
        incoming=dst.with_name(dst.name+'.phase27-incoming')
        assert not incoming.exists()
        shutil.copy2(src,incoming)
        assert sha(src)==sha(incoming)
        os.replace(incoming,dst)
    manifest={**old,'document':new['document'],'version':12,'parameters':new['parameters'],
              'timeline':new['timeline'],'parts':parts,'delta_evidence':str(OUT/'exports.json'),
              'verification_scope':'3 changed v12 families freshly reopened;23 unchanged families retain hash-matched earlier reopens and native v12 equivalence',
              'prior_v11_manifest':str(OUT/'before-current-exports.json')}
    write(CAD/'reports/current-exports.json',manifest)
    write(CAD/'reports/camera-motion-provenance.json',camera)
    replaced={p['step'] for p in old['parts'] if p['part'] in changed}
    steps=[v for v in before_reopen['STEP'] if v['step'] not in replaced]
    for item in new['parts']:
        published=next(v for v in parts if v['part']==item['part'])
        native=next(v for v in proof['STEP'] if v['sha256']==item['step_sha256'])
        steps.append({**native,'step':published['step'],'bbox_mm':native['bounds_mm'],'export_source_version':12})
    natives=[{**v,'native':v['file'],'errors':[],'export_source_version':12} for v in proof['native']]
    natives.extend(v for v in before_reopen['native'] if 'fit_coupons' in v.get('native',''))
    assert len(steps)==33
    write(CAD/'reports/reopen-validation.json',{'result':'PASS','STEP':steps,'native':natives,
        'original_clean':True,'physical_tested':False,'manufacturing_released':False,
        'verification_scope':'3 freshly reopened v12 STEP files;30 unchanged hash-verified prior reopens; v12 native archives and unchanged coupon provenance',
        'delta_evidence':str(OUT/'reopen.json'),'prior_evidence':str(OUT/'v11-reopen-validation.json')})
    replaced_mesh={p['stl'] for p in old['parts'] if p['part'] in changed}
    all_mesh=[v for v in before_mesh['meshes'] if v['stl'] not in replaced_mesh]
    for item in meshes:
        part=next(v for v in parts if v.get('stl_sha256')==item['sha256'])
        all_mesh.append({**item,'stl':part['stl']})
    assert len(all_mesh)==33
    write(CAD/'reports/mesh-validation.json',{'result':'PASS','meshes':all_mesh,'physical_testing':False,
          'manufacturing_release':False,'verification_scope':'3 fresh meshes plus30 hash-matched unchanged meshes',
          'limitation':'Topology and dimensions do not qualify print accuracy, strength or fit.'})
    write(OUT/'publication.json',{'result':'PASS','version':12,'part_families':26,'STEP_provenance_records':33,
          'changed_families':sorted(changed),'protected_production_files_unchanged':len(protected),
          'manifest_sha256':sha(CAD/'reports/current-exports.json'),'physical_tested':False,'manufacturing_release':False})
    print('Published v12 native/three-family delta;26 families/33 STEP and mesh provenance records. PCB unchanged.')


if __name__=='__main__':main()
