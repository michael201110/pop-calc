"""Export a validated saved keeper-relief increment to SD before publication."""
import hashlib
import json
import sys
from pathlib import Path
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-guide-pin-relief')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def run(_context: str):
    m=Power();doc=m.app.activeDocument
    construction=json.loads((OUT/'construction.json').read_text())
    service=json.loads((OUT/'service.json').read_text())
    assert doc.dataFile.name=='pop!calc' and not doc.isModified
    assert doc.dataFile.versionNumber==12
    assert m.d.userParameters.count==construction['parameters']
    assert m.d.timeline.count==construction['timeline']
    assert service['source_native_sha256']==construction['candidate_sha256']
    assert service['service_poses']==209 and service['expected_lock_cases']==13
    assert not any(v['interferences'] for v in service['service'])
    assert not m.errors(),m.errors()
    parts=[]
    for stem,prefix,qty in [('front-shell','Front_Shell',1),
                          ('left-guide-keeper','P27_LEFT_REMOVABLE_GUIDE_KEEPER',3),
                          ('right-guide-keeper','P27_RIGHT_REMOVABLE_GUIDE_KEEPER',3)]:
        c=m.findp(prefix).component;boxes=[b.boundingBox for b in c.bRepBodies]
        bounds=[min(getattr(b.minPoint,k) for b in boxes)*10 for k in 'xyz']+[
                max(getattr(b.maxPoint,k) for b in boxes)*10 for k in 'xyz']
        step=OUT/(stem+'-FIT-STUDY.step');stl=OUT/(stem+'-FIT-STUDY.stl')
        ex=m.d.exportManager
        assert ex.execute(ex.createSTEPExportOptions(str(step),c))
        opt=ex.createSTLExportOptions(c,str(stl));opt.isBinaryFormat=True
        opt.unitType=adsk.fusion.DistanceUnits.MillimeterDistanceUnits
        opt.meshRefinement=adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        assert ex.execute(opt)
        parts.append({'part':c.name,'quantity':qty,'step':str(step),'stl':str(stl),
                      'component_bounds_mm':bounds,'volume_mm3':sum(b.volume*1000 for b in c.bRepBodies),
                      'step_sha256':hashlib.sha256(step.read_bytes()).hexdigest(),
                      'stl_sha256':hashlib.sha256(stl.read_bytes()).hexdigest(),
                      'status':'FIT STUDY; material/process, vertical fit and switch overtravel unqualified'})
    natives={}
    for field,name in [('native','popcalc_saved_with_pin_relief.f3d'),
                       ('canonical_native','new-popcalc_phase26_prototype.f3d'),
                       ('review_native','new-popcalc_phase27_review.f3d')]:
        path=OUT/name
        assert m.d.exportManager.execute(m.d.exportManager.createFusionArchiveExportOptions(str(path)))
        natives[field]=str(path)
        hashfield={'native':'native_sha256','canonical_native':'canonical_sha256','review_native':'review_sha256'}[field]
        natives[hashfield]=hashlib.sha256(path.read_bytes()).hexdigest()
    report={'document':doc.name,'version':doc.dataFile.versionNumber,'lineage':doc.dataFile.id,
            'parameters':m.d.userParameters.count,'timeline':m.d.timeline.count,
            'parameter_expressions':{p.name:p.expression for p in m.d.userParameters},
            'physical_signatures':[{'path':o.fullPathName,'name':o.component.name,'bounds_mm':m.bbox(o),
                                    'volumes_mm3':[b.volume*1000 for b in o.component.bRepBodies]} for o in m.physical()],
            'parts':parts,**natives,'physical_tested':False,'manufacturing_release':False}
    assert not doc.isModified
    (OUT/'exports.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({'parts':len(parts),'version':report['version'],'parameters':report['parameters'],
                      'timeline':report['timeline'],'canonical_publication':'PENDING REOPEN/GEOMETRY/MESH CHECKS'}))
