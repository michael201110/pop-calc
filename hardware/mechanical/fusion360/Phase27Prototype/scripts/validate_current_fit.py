"""Read-only revalidation of fastener fit on the saved current USB/case model.

The initial 1517-entry fit report remains historical. This independently checks
the final 1526-entry native document and binds its evidence to exported bytes.
No model geometry, parameter, occurrence or visibility is changed.
"""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=ROOT/'hardware/mechanical/fusion360/Phase27Prototype'
BASE=Path(r'D:/popcalc-offload/phase27-fastener-fit')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def run(_context: str):
    m=Power();d=m.d;doc=m.app.activeDocument
    assert doc.dataFile.name=='pop!calc' and not doc.isModified
    assert (d.userParameters.count,d.timeline.count) in [(195,1526),(208,1640),(217,1706)]
    assert not m.errors(),m.errors()
    exports=json.loads((OUT/'reports/current-exports.json').read_text())
    assert exports['version']==doc.dataFile.versionNumber
    assert exports['parameters']==d.userParameters.count and exports['timeline']==d.timeline.count
    initial=json.loads((BASE/'native-fit.json').read_text())
    assert initial['parameters']==195 and initial['timeline']==1517
    original=json.loads((BASE/'before.json').read_text())
    old={x['path']:x for x in original['physical']}
    physical=m.physical();after=[];changed=[]
    assert len(old)==91 and len(physical)==(97 if d.userParameters.count in (208,217) else 91)
    added=[]
    for o in physical:
        item={'path':o.fullPathName,'name':o.component.name,'bbox_mm':m.bbox(o),
              'body_volumes_mm3':[b.volume*1000 for b in o.component.bRepBodies]}
        after.append(item)
        if item['path'] not in old:
            assert item['name'] in ['P27_LEFT_REMOVABLE_GUIDE_KEEPER_PROCESS_UNQUALIFIED','P27_RIGHT_REMOVABLE_GUIDE_KEEPER_PROCESS_UNQUALIFIED']
            added.append(item)
            continue
        prior=old[item['path']]
        assert len(item['body_volumes_mm3'])==len(prior['body_volumes_mm3'])
        if any(abs(a-b)>1e-5 for a,b in zip(item['bbox_mm'],prior['bbox_mm'])) or any(
                abs(a-b)>1e-5 for a,b in zip(item['body_volumes_mm3'],prior['body_volumes_mm3'])):
            changed.append(item['name'])
    assert set(changed)=={'Front_Shell','Rear_Shell'},changed
    assert len(added)==(6 if d.userParameters.count in (208,217) else 0)
    physical_hits=m.hits(physical);assert not physical_hits,physical_hits
    source=next(o.component for o in m.root.occurrences if o.component.name.startswith('CANDIDATE_WF79382'))
    screws=[o for o in m.root.allOccurrences if o.component==source and 'SIX_SHELL' in o.fullPathName]
    assert len(screws)==6
    screw_hits=m.hits(screws+[o for o in physical if o.component.name!='Front_Shell'])
    assert not screw_hits,screw_hits
    screw_bounds=[m.bbox(o) for o in screws]
    assert all(abs(b[2]-2.06)<1e-5 and abs(b[5]-13.77)<1e-5 for b in screw_bounds),screw_bounds
    for name,value in [('case_head_seat_z',12.35),('case_pilot_floor_z',1.8),
                       ('case_service_clearance_bore',2.3),('case_candidate_head_max',1.42),
                       ('case_candidate_length_plus',.29),('case_screw_length',10)]:
        assert abs(m.n(name)-value)<1e-6,(name,m.n(name))
    front=m.findp('Front_Shell').component;rear=m.findp('Rear_Shell').component
    pilot=next(e for e in front.features.extrudeFeatures if e.name=='P26 open service bores after reinforcement')
    web=next(e for e in rear.features.extrudeFeatures if e.name=='P26 service-boss root reinforcement')
    pilot_depth=adsk.fusion.DistanceExtentDefinition.cast(pilot.extentOne).distance.value*10
    web_depth=adsk.fusion.DistanceExtentDefinition.cast(web.extentOne).distance.value*10
    assert abs(pilot_depth-5.3)<1e-6 and abs(web_depth-5.25)<1e-6
    passage=next(s for s in rear.sketches if s.name=='P26 service bore restoration after root ribs')
    assert passage.sketchCurves.sketchCircles.count==6
    assert all(abs(c.radius*20-2.3)<1e-6 for c in passage.sketchCurves.sketchCircles)
    historical=OUT/'reports/case-fastener-fit-initial.json'
    if historical.exists():assert json.loads(historical.read_text())==initial
    else:historical.write_text(json.dumps(initial,indent=2))
    report={**initial,'document':doc.name,'version':doc.dataFile.versionNumber,
            'parameters':d.userParameters.count,'timeline':d.timeline.count,
            'initial_fit_timeline':1517,'initial_fit_report':str(historical.relative_to(ROOT)),
            'initial_fit_report_sha256':hashlib.sha256(historical.read_bytes()).hexdigest(),
            'after_physical':after,'changed_physical_components':changed,
            'additional_guide_keepers':added,
            'physical_interferences':physical_hits,
            'screw_head_and_shaft_interferences_excluding_intentional_front_pilot':screw_hits,
            'six_candidate_screw_bounds_mm':screw_bounds,'measured_pilot_depth_mm':pilot_depth,
            'measured_root_web_depth_mm':web_depth,'native':exports['native'],
            'native_sha256':hashlib.sha256((ROOT/exports['native']).read_bytes()).hexdigest(),
            'current_model_read_only':True,'physical_tested':False}
    assert not doc.isModified
    (OUT/'reports/case-fastener-fit.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k not in ('after_physical','six_candidate_screw_bounds_mm')}))
