"""Recheck camera/cable motion after the native manufacturing-geometry repair."""
import sys
import json
import hashlib
import math
import shutil
from pathlib import Path
import adsk.core
ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=ROOT/'hardware/mechanical/fusion360/Phase27Prototype'
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def run(_context: str):
    m=Power()
    doc=m.app.activeDocument
    assert doc.dataFile.name=='pop!calc' and not doc.isModified
    assert m.app.documents.count==1, 'Preserve unrelated documents'
    manifest=json.loads((OUT/'reports/current-exports.json').read_text(encoding='utf8'))
    assert doc.dataFile.versionNumber==manifest['version']
    assert (m.d.userParameters.count,m.d.timeline.count) in [(208,1640),(217,1706)]
    assert m.d.userParameters.count==manifest['parameters']
    assert m.d.timeline.count==manifest['timeline']
    assert not m.errors(),m.errors()
    assert m.n('lift_position')==0 and m.n('power_press_study')==0
    recovery=Path(f'D:/popcalc-offload/phase27-v{manifest["version"]}-motion')
    recovery.mkdir(parents=True,exist_ok=True)
    old_report=OUT/'reports/repaired-motion.json'
    if not (recovery/'previous-repaired-motion.json').exists():
        shutil.copy2(old_report,recovery/'previous-repaired-motion.json')
    protected=json.loads((ROOT/'hardware/validation/phase27-j1-approved/source-after.json').read_text())
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in protected.items())
    source_file=doc.dataFile
    native_hash=hashlib.sha256((ROOT/manifest['native']).read_bytes()).hexdigest()
    def signature():
        return {o.fullPathName:{'bounds':m.bbox(o),'volumes':[b.volume*1000 for b in o.component.bRepBodies]}
                for o in m.physical()}
    before=signature()
    assert len(before)==97
    original_parameters={p.name:p.expression for p in m.d.userParameters}
    states=[]
    head=m.findp('06_Seeed114992267_HEAD')
    initial=m.bbox(head)
    def distance(a,b):
        return min(m.app.measureManager.measureMinimumDistance(x.createForAssemblyContext(a),y.createForAssemblyContext(b)).value*10
                   for x in a.component.bRepBodies for y in b.component.bRepBodies)
    keepers=[o for o in m.physical() if o.component.name.startswith('P27_')]
    assert len(keepers)==6
    def boxgap(a,b):
        return math.sqrt(sum(max(0,a[i]-b[i+3],b[i]-a[i+3])**2 for i in range(3)))
    try:
        for i in range(49):
            lift=i*.25
            m.drive(lift);m.button(0)
            actual=m.bbox(head)
            assert abs(actual[1]-(initial[1]-lift))<.001,(lift,actual)
            hh=m.hits(m.physical())
            assert not hh,(lift,hh)
            assert not m.errors(),m.errors()
            cam=[o for o in m.physical() if 'Pop_Up_Camera' in o.fullPathName]
            assert cam
            gap=min(boxgap(m.bbox(a),m.bbox(b)) for a in keepers for b in cam)
            assert gap>0, (lift,gap)
            records={'lift_mm':lift,'head_bbox_mm':actual,'positive_volume_interferences':hh,
                     'keeper_to_camera_containing_box_clearance_lower_bound_mm':gap,
                     'dynamic_flex_bounds_mm':{o.component.name:m.bbox(o) for o in cam
                         if o.component.name.startswith(('15_dynamic','16_dynamic','17_camera_tail','18_camera_tail'))},
                     'fuse_to_frame_mm':distance(m.findp('F1_045102'),m.findp('01_support_frame')),
                     'fixed_clamp_to_rear_mm':distance(m.findp('13_fixed_flex_clamp_base'),m.findp('Rear_Shell')),
                     'moving_clamp_to_rear_mm':distance(m.findp('13_moving_flex_clamp_base'),m.findp('Rear_Shell'))}
            states.append(records)
            (recovery/'progress.json').write_text(json.dumps(states,indent=2),encoding='utf8')
    finally:
        m.drive(0);m.button(0)
        for name in ['lift_position','power_press_study']:
            m.d.userParameters.itemByName(name).expression=original_parameters[name]
    assert m.d.computeAll() and not m.errors(),m.errors()
    after=signature()
    assert before.keys()==after.keys()
    max_restored_delta=0
    for path,item in before.items():
        other=after[path]
        delta=max([abs(a-b) for a,b in zip(item['bounds'],other['bounds'])]+
                  [abs(a-b) for a,b in zip(item['volumes'],other['volumes'])])
        assert delta<1e-4,(path,delta)
        max_restored_delta=max(max_restored_delta,delta)
    assert original_parameters=={p.name:p.expression for p in m.d.userParameters}
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in protected.items())
    report={'parameters':m.d.userParameters.count,'timeline':m.d.timeline.count,
            'positions':states,'camera_stroke_mm':12,'step_mm':.25,'keys':49,
            'minimum_fuse_frame_mm':min(x['fuse_to_frame_mm'] for x in states),
            'minimum_fixed_clamp_rear_mm':min(x['fixed_clamp_to_rear_mm'] for x in states),
            'minimum_moving_clamp_rear_mm':min(x['moving_clamp_to_rear_mm'] for x in states),
            'bounds_retracted_mm':m.bounds(),'errors':m.errors(),
            'cable_bend_centre_radius_mm':m.n('cable_bend_radius'),
            'document_version':source_file.versionNumber,'source_native_sha256':native_hash,
            'physical_occurrences_checked':len(before),'guide_keepers_included':6,
            'minimum_keeper_camera_box_clearance_lower_bound_mm':min(x['keeper_to_camera_containing_box_clearance_lower_bound_mm'] for x in states),
            'maximum_restored_geometry_delta':max_restored_delta,
            'protected_production_files_unchanged':True,'physical_tested':False,
            'limitations':'Discrete exact-solid poses; dynamic flex and strength unqualified, candidate overlaps excluded and battery conflict retained.'}
    # The source started clean. Discard only the temporary pose edits and reopen
    # its exact saved cloud file, preserving the existing product/version.
    doc.close(False)
    restored=m.app.documents.open(source_file,True)
    assert restored and not restored.isModified
    assert restored.dataFile.versionNumber==report['document_version']
    report['saved_source_reopened_clean']=True
    (recovery/'repaired-motion.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    (OUT/'reports/repaired-motion.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k!='positions'}))
