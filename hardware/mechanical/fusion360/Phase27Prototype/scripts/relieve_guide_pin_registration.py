"""Relieve longitudinal registration of the existing native guide keepers.

One-shot from saved v11. Preserve transverse withdrawal locks and all vertical
fits. This is a provisional geometry correction, not printer/material approval.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-guide-pin-relief')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power, JOIN, CUT


def run(_context: str):
    m=Power();d=m.d;doc=m.app.activeDocument
    assert doc.dataFile.name=='pop!calc' and doc.dataFile.versionNumber==11 and not doc.isModified
    assert d.userParameters.count==208 and d.timeline.count==1640
    assert not m.errors(),m.errors()
    study=json.loads(Path(r'D:/popcalc-offload/phase27-guide-pin-fit/v11-pin-fit.json').read_text())
    assert study['version']==11 and study['timeline']==1640 and len(study['keepers'])==6
    for row in study['keepers']:
        probe=next(p for p in row['probes'] if p['axis']=='y' and p['pin_offset_mm']==.15)
        assert probe['positive_volume_interference'], 'Correction requires actual native evidence of the binding condition'
    protected=json.loads((ROOT/'hardware/validation/phase27-j1-approved/source-after.json').read_text())
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in protected.items())
    OUT.mkdir(parents=True,exist_ok=True)
    backup=OUT/'popcalc_v11_before_pin_relief.f3d'
    assert not backup.exists(), 'Inspect existing recovery/candidate; do not rerun a one-shot migration'
    assert d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(backup)))
    manifest_path=ROOT/'hardware/mechanical/fusion360/Phase27Prototype/reports/current-exports.json'
    manifest=json.loads(manifest_path.read_text())
    shutil.copy2(manifest_path,OUT/'before-current-exports.json')
    for name in ['native','canonical_native']:
        src=ROOT/manifest[name]
        shutil.copy2(src,OUT/('previous-'+src.name))
    tmp=adsk.fusion.TemporaryBRepManager.get()
    before={o.fullPathName:{'name':o.component.name,'bounds':m.bbox(o),
                            'bodies':[tmp.copy(b.createForAssemblyContext(o)) for b in o.component.bRepBodies]}
            for o in m.physical()}
    assert len(before)==97
    original_params={p.name:p.expression for p in d.userParameters}
    for name,expr,note in [
        ('guide_keeper_pin_y_clearance','.4 mm','Per-side longitudinal pin/window relief; process and thermal study required'),
        ('guide_keeper_window_y','1.4 mm+2*guide_keeper_pin_y_clearance','Existing rear pin Y size retained; this drives the blade window'),
        ('guide_keeper_end_ligament','.5 mm','Blade material beyond each end of the elongated window; strength unqualified'),
        ('guide_keeper_blade_y','guide_keeper_window_y+2*guide_keeper_end_ligament','Longitudinal blade width'),
        ('guide_keeper_roof_y_clearance','.5 mm','Per-side rear-pin relief through the front channel roof'),
        ('guide_keeper_roof_window_y','1.4 mm+2*guide_keeper_roof_y_clearance','Longitudinal roof opening'),
        ('guide_keeper_channel_y','guide_keeper_blade_y+2*guide_keeper_side_gap','Preserve existing lateral running fit'),
        ('guide_keeper_channel_wall_y','.6 mm','Nominal channel end wall; strength/process unqualified'),
        ('guide_keeper_support_y','guide_keeper_channel_y+2*guide_keeper_channel_wall_y','Overall channel support length'),
    ]:
        m.param(name,expr,note)
    front=m.findp('Front_Shell').component
    stations=[75,116,164]
    for side in ['LEFT','RIGHT']:
        mirror=side=='RIGHT'
        def xx(x,width):
            return f'body_width-({m.scalar(x)})-({m.scalar(width)})' if mirror else m.scalar(x)
        for index,y in enumerate(stations):
            m.box(front,xx(1.2,4.6),f'{y} mm-guide_keeper_support_y/2','front_face_z+front_skin',
                  4.6,'guide_keeper_support_y','guide_keeper_roof_top-front_face_z-front_skin',JOIN,
                  f'P27 {side} longitudinal relief support {index+1}')
            m.box(front,xx(2,3.9),f'{y} mm-guide_keeper_channel_y/2','guide_keeper_slot_bottom',
                  3.9,'guide_keeper_channel_y','guide_keeper_slot_top-guide_keeper_slot_bottom',CUT,
                  f'P27 {side} widened longitudinal blade channel {index+1}')
            m.box(front,xx(3.3,1.4),f'{y} mm-guide_keeper_roof_window_y/2','guide_keeper_slot_bottom',
                  1.4,'guide_keeper_roof_window_y','guide_keeper_roof_top-guide_keeper_slot_bottom+.01 mm',CUT,
                  f'P27 {side} relieved rear pin roof opening {index+1}')
        keeper=m.findp(f'P27_{side}_REMOVABLE_GUIDE_KEEPER').component
        m.box(keeper,xx(2.1,'3.9 mm+guide_keeper_overlap'),f'75 mm-guide_keeper_blade_y/2',
              'guide_keeper_blade_bottom','3.9 mm+guide_keeper_overlap','guide_keeper_blade_y',
              'guide_keeper_depth',JOIN,'P27 longer blade preserves longitudinal window ligaments')
        m.box(keeper,xx(3.4,1.2),f'75 mm-guide_keeper_window_y/2','guide_keeper_blade_bottom',
              1.2,'guide_keeper_window_y','guide_keeper_depth',CUT,
              'P27 elongated pin window; transverse withdrawal lock retained')
    assert d.computeAll() and not m.errors(),m.errors()
    for name,expr in original_params.items():
        assert d.userParameters.itemByName(name).expression==expr,name
    changed_names={'Front_Shell','P27_LEFT_REMOVABLE_GUIDE_KEEPER_PROCESS_UNQUALIFIED',
                   'P27_RIGHT_REMOVABLE_GUIDE_KEEPER_PROCESS_UNQUALIFIED'}
    unchanged=[];changed=[];front_added=None
    for o in m.physical():
        prior=before[o.fullPathName]
        now=[tmp.copy(b.createForAssemblyContext(o)) for b in o.component.bRepBodies]
        assert len(now)==len(prior['bodies'])
        differences=[]
        for a,b in zip(prior['bodies'],now):
            for target,tool in [(a,b),(b,a)]:
                delta=tmp.copy(target)
                assert tmp.booleanOperation(delta,tool,adsk.fusion.BooleanTypes.DifferenceBooleanType)
                differences.append({'faces':delta.faces.count,'volume_mm3':delta.volume*1000})
        record={'path':o.fullPathName,'name':o.component.name,'bounds_mm':m.bbox(o),'differences':differences}
        if o.component.name in changed_names:
            assert any(v['faces'] for v in differences),record
            changed.append(record)
            if o.component.name=='Front_Shell':
                front_added=tmp.copy(now[0])
                assert tmp.booleanOperation(front_added,prior['bodies'][0],adsk.fusion.BooleanTypes.DifferenceBooleanType)
                assert front_added.faces.count and m.bbox(front_added)[1]>72
        else:
            assert all(v['faces']==0 for v in differences),record
            unchanged.append(record)
    assert len(changed)==7 and len(unchanged)==90
    hh=m.hits(m.physical())
    assert not hh,hh
    assert max(abs(a-b) for a,b in zip(m.bounds(),[0,0,0,95,180,14]))<1e-5,m.bounds()
    for keeper in [o for o in m.physical() if o.component.name.startswith('P27_')]:
        assert abs(sum(b.volume*1000 for b in keeper.component.bRepBodies)-7.824)<1e-4
        assert abs(m.app.measureManager.measureMinimumDistance(keeper,m.findp('P26_KEYED_GUIDE')).value*10-.02)<1e-5
        assert abs(m.app.measureManager.measureMinimumDistance(keeper,m.findp('Rear_Shell')).value*10-.1)<1e-5
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in protected.items())
    candidate=OUT/'popcalc_pin_relief_candidate.f3d'
    assert d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(candidate)))
    report={'result':'NATIVE CANDIDATE BUILT; SAVE/REOPEN AND REGISTRATION/SERVICE VERIFICATION PENDING',
            'source_version':11,'source_backup':str(backup),'candidate_native':str(candidate),
            'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),
            'parameters':d.userParameters.count,'timeline':d.timeline.count,
            'changed':changed,'unchanged_exact_solid_count':len(unchanged),'unchanged':unchanged,
            'physical_occurrences':97,'interferences':hh,'errors':m.errors(),
            'parameters_added':{p.name:p.expression for p in d.userParameters if p.name not in original_params},
            'front_added_material_bounds_mm':m.bbox(front_added),'exterior_bounds_mm':m.bounds(),
            'nominal_rear_pin_y_gap_mm':.4,'nominal_roof_pin_y_gap_mm':.5,
            'nominal_transverse_withdrawal_gap_mm':.1,'vertical_fits_preserved':True,
            'PCB_modified':False,'physical_tested':False,
            'limits':['Provisional registration relief; no manufacturing/material/strength approval',
                      '0.02mm vertical fits and switch overtravel are still unqualified',
                      'Battery conflict,44 PCB switch positions and cable/part qualification remain open']}
    (OUT/'construction.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k not in ['unchanged','changed']}))
