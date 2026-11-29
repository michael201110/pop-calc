"""Reopen actual current four-layer KiCad exports in Fusion, compare datums.

No source board or calculator is changed. Pad copper is normal thickness, not
KiCad's optional visualization exaggeration. Solder and switch tolerances remain
separate; substrate bounds alone cannot prove the switch seating face.
"""
import hashlib
import itertools
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-pcb-mechanical-datum')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def combined(boxes):
    return [min(b[i] for b in boxes) for i in range(3)]+[max(b[i+3] for b in boxes) for i in range(3)]


def transform_box(bb, matrix):
    pts=[]
    for xyz in itertools.product(*[(bb[i]/10,bb[i+3]/10) for i in range(3)]):
        p=adsk.core.Point3D.create(*xyz)
        p.transformBy(matrix)
        pts.append([p.x*10,p.y*10,p.z*10])
    return [min(p[i] for p in pts) for i in range(3)]+[max(p[i] for p in pts) for i in range(3)]


def run(_context: str):
    m=Power();app=m.app;original=app.activeDocument
    assert original.dataFile.name=='pop!calc' and not original.isModified
    assert m.d.userParameters.count==195 and m.d.timeline.count==1526
    board=ROOT/'hardware/popcalc.kicad_pcb'
    board_sha=hashlib.sha256(board.read_bytes()).hexdigest()
    assert board_sha=='e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3'
    pcb=m.findp('popcalc_PCB');matrix=pcb.transform2
    old_world=m.bbox(pcb)
    old_native=combined([m.bbox(b) for b in pcb.component.bRepBodies])
    dimensions={n:m.n(n) for n in ['pcb_front_z','pcb_nominal_thickness','switch_nominal_height',
                                   'switch_solder_standoff_study','key_rest_gap_study','key_contact_z']}
    results=[]
    for stem in ['current-four-layer-substrate','current-four-layer-with-pad-copper']:
        step=OUT/(stem+'.step')
        doc=app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(str(step)))
        assert doc
        d=adsk.fusion.Design.cast(app.activeProduct)
        native_bodies=list(d.rootComponent.bRepBodies)+[b.createForAssemblyContext(o) for o in d.rootComponent.allOccurrences for b in o.component.bRepBodies]
        bodies=[{'name':b.name,'bounds_mm':m.bbox(b),'volume_mm3':b.volume*1000} for b in native_bodies]
        local=combined([b['bounds_mm'] for b in bodies])
        world=transform_box(local,matrix)
        item={'step':str(step),'sha256':hashlib.sha256(step.read_bytes()).hexdigest(),
              'reopened_in_Fusion':True,'bodies':bodies,'local_bounds_mm':local,'same_saved_transform_world_bounds_mm':world}
        results.append(item)
        original.activate();doc.close(False)
    assert not original.isModified
    assert hashlib.sha256(board.read_bytes()).hexdigest()==board_sha
    substrate=results[0]['same_saved_transform_world_bounds_mm']
    copper=results[1]['same_saved_transform_world_bounds_mm']
    substrate_delta=max(abs(a-b) for a,b in zip(substrate,old_world))
    assert substrate_delta<.002,(substrate,old_world)
    # A numerical correction is only made if the source-exported physical copper
    # actually supports it. No repositioning of the PCB is attempted.
    surface=copper[2]
    derived_contact=surface-dimensions['switch_nominal_height']-dimensions['switch_solder_standoff_study']-dimensions['key_rest_gap_study']
    report={'source_document':original.name,'source_version':original.dataFile.versionNumber,
            'source_parameters':195,'source_timeline':1526,'pcb_sha256':board_sha,
            'saved_pcb_transform':matrix.asArray(),'saved_pcb_native_bounds_mm':old_native,
            'saved_pcb_world_bounds_mm':old_world,'exports':results,
            'substrate_export_match_max_delta_mm':substrate_delta,
            'normal_pad_copper_world_front_z_mm':surface,
            'current_stem_end_z_mm':dimensions['key_contact_z'],
            'derived_stem_end_from_copper_and_existing_studies_mm':derived_contact,
            'difference_mm':derived_contact-dimensions['key_contact_z'],
            'all_copper_geometry_included':True,'solder_and_switch_studies_mm':dimensions,
            'calculator_modified':False,'pcb_modified':False,'physical_tested':False,
            'limits':['Imported copper outer bound is not a purchased switch seating measurement',
                      'Manufacturer maximum height, solder joints, cap/guide tolerance and permitted overtravel remain unqualified',
                      '44switch XY mismatches remain; no movement or routing authorised or performed',
                      'Actual manufacturing stackup and finished thickness tolerance remain unapproved']}
    (OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k not in ['exports','saved_pcb_transform']}))
