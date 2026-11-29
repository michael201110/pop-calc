"""One-shot native candidate-fit correction from the preserved 191-parameter v4.

No fastener is approved by this study. It preserves the exterior and all PCB,
key, camera, battery and display positions. Backup/analysis go to the SD card.
"""
import sys,json
from pathlib import Path
import adsk.core,adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-fastener-fit')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power

def signature(m,o):
    return {'path':o.fullPathName,'name':o.component.name,'bbox_mm':m.bbox(o),
            'body_volumes_mm3':[b.volume*1000 for b in o.component.bRepBodies]}

def run(_context: str):
    m=Power();d=m.d;doc=m.app.activeDocument
    assert doc.dataFile.name=='pop!calc' and d.userParameters.count==191 and d.timeline.count==1517
    assert not m.errors(),m.errors()
    OUT.mkdir(parents=True,exist_ok=True)
    backup=OUT/'popcalc_before_fastener_fit.f3d'
    before=[signature(m,o) for o in m.physical()]
    parameters={p.name:p.expression for p in d.userParameters}
    if backup.exists():
        # Failed Fusion script transactions can roll back the model while the
        # independently exported archive remains. Reuse only that exact state.
        preserved=json.loads((OUT/'before.json').read_text())
        assert preserved['parameters']==parameters
        assert len(before)==len(preserved['physical'])==91
        for actual,prior in zip(before,preserved['physical']):
            assert actual['path']==prior['path']
            assert all(abs(a-b)<1e-5 for a,b in zip(actual['bbox_mm'],prior['bbox_mm']))
            assert all(abs(a-b)<1e-5 for a,b in zip(actual['body_volumes_mm3'],prior['body_volumes_mm3']))
    else:
        assert d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(backup)))
        (OUT/'before.json').write_text(json.dumps({'document':doc.name,'was_modified':doc.isModified,
            'parameters':parameters,'physical':before},indent=2))
    for name,value,comment in [
        ('case_pilot_floor_z','1.8 mm','Candidate study: preserve the 1mm front skin; 1.2mm nominal floor to front exterior'),
        ('case_service_clearance_bore','2.3 mm','Candidate study: clear supplier da2.1 maximum throughout the rear passage; strength unqualified'),
        ('case_candidate_head_max','1.42 mm','WF79382 supplier maximum, not the previous nominal1.3mm'),
        ('case_candidate_length_plus','0.29 mm','WF79382 plus tolerance; nominal screw length remains10mm')]:
        m.param(name,value,comment)
    d.userParameters.itemByName('case_head_seat_z').expression='12.35 mm'
    front=m.findp('Front_Shell').component;rear=m.findp('Rear_Shell').component
    pilot=next(sk for sk in front.sketches if sk.name=='P26 service bore restoration after root ribs')
    adsk.fusion.ConstructionPlaneOffsetDefinition.cast(pilot.referencePlane.definition).offset.expression='case_pilot_floor_z'
    through=next(e for e in front.features.extrudeFeatures if e.name=='P26 open service bores after reinforcement')
    adsk.fusion.DistanceExtentDefinition.cast(through.extentOne).distance.expression='case_split_z+case_split_gap-case_pilot_floor_z'
    passage=next(sk for sk in rear.sketches if sk.name=='P26 service bore restoration after root ribs')
    assert passage.sketchCurves.sketchCircles.count==6 and passage.sketchDimensions.count==6
    passage.isComputeDeferred=True
    for dimension in passage.sketchDimensions:dimension.parameter.expression='case_service_clearance_bore'
    passage.isComputeDeferred=False
    web=next(e for e in rear.features.extrudeFeatures if e.name=='P26 service-boss root reinforcement')
    adsk.fusion.DistanceExtentDefinition.cast(web.extentOne).distance.expression='case_head_seat_z-case_split_z-case_split_gap'
    source=next(o.component for o in m.root.occurrences if o.component.name.startswith('CANDIDATE_WF79382'))
    shaft=next(e for e in source.features.extrudeFeatures if e.name.startswith('Supplier thread major-diameter'))
    shaft_sketch=adsk.fusion.Sketch.cast(shaft.profile.parentSketch)
    adsk.fusion.ConstructionPlaneOffsetDefinition.cast(shaft_sketch.referencePlane.definition).offset.expression='case_head_seat_z-case_screw_length-case_candidate_length_plus'
    adsk.fusion.DistanceExtentDefinition.cast(shaft.extentOne).distance.expression='case_screw_length+case_candidate_length_plus'
    head=next(e for e in source.features.extrudeFeatures if e.name.startswith('Supplier3p2x1p3'))
    adsk.fusion.DistanceExtentDefinition.cast(head.extentOne).distance.expression='case_candidate_head_max'
    assert d.computeAll() and not m.errors(),m.errors()
    after=[signature(m,o) for o in m.physical()]
    old={x['path']:x for x in before};changed=[]
    for item in after:
        prior=old[item['path']]
        if any(abs(a-b)>1e-5 for a,b in zip(item['bbox_mm'],prior['bbox_mm'])) or any(abs(a-b)>1e-5 for a,b in zip(item['body_volumes_mm3'],prior['body_volumes_mm3'])):
            changed.append(item['name'])
    assert set(changed)=={'Front_Shell','Rear_Shell'},changed
    assert len(before)==len(after)==91 and not m.hits(m.physical())
    screws=[o for o in m.root.allOccurrences if o.component==source and 'SIX_SHELL' in o.fullPathName]
    assert len(screws)==6
    hits=m.hits(screws+[o for o in m.physical() if o.component.name!='Front_Shell'])
    assert not hits,hits
    # The major thread intentionally overlaps the untapped front pilot. Exclude
    # that intended engagement; do not mislabel it as a fully threaded fit test.
    report={'status':'CANDIDATE FIT GEOMETRY; NOT FASTENER/STRENGTH APPROVAL',
        'before_native':str(backup),'parameters':d.userParameters.count,'timeline':d.timeline.count,
        'changed_physical_components':changed,'other_89_physical_parts_preserved':True,
        'head_seat_z_mm':m.n('case_head_seat_z'),'head_max_height_mm':m.n('case_candidate_head_max'),
        'maximum_head_top_z_mm':13.77,'nominal_head_to_exterior_mm':0.23,
        'longest_tip_z_mm':2.06,'pilot_floor_z_mm':1.8,'longest_tip_floor_gap_mm':0.26,
        'front_skin_preserved_mm':1.0,'pilot_floor_to_front_exterior_mm':1.2,
        'rear_bore_mm':2.3,'maximum_underhead_diameter_mm':2.1,'nominal_radial_neck_gap_mm':0.1,
        'nominal_boss_radial_wall_mm':0.65,'minimum_head_ideal_bearing_annulus_mm2':2.4504422698,
        'front_pilot_depth_mm':5.3,'major_thread_engagement_range_mm':[4.46,5.04],
        'screw_head_and_shaft_interferences_excluding_intentional_front_pilot':hits,
        'physical_interferences':m.hits(m.physical()),'after_physical':after,
        'limitations':['case/process tolerances not qualified','thread manufacture and effective engagement unqualified',
            'root web and bearing strength unqualified','underhead form not modelled; full rear passage clears diameter bound',
            'recess radial head gap remains0.10mm','driver nose/torque/endurance unqualified',
            '605090 rear conflict and44 PCB key offsets unchanged']}
    (OUT/'native-fit.json').write_text(json.dumps(report,indent=2))
    review=OUT/'popcalc_fastener_fit_candidate.f3d'
    assert d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(review)))
    print(json.dumps({k:v for k,v in report.items() if k!='after_physical'},indent=2))
