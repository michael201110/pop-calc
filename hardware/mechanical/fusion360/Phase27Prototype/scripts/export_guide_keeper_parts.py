"""Export only changed shells and new keeper families from the saved assembly.

Keeps the previous complete v10 export checkpoint intact. These four part families
are prototype fit studies, not fabrication approval or a new enclosure design.
"""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-guide-keepers')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def local_bounds(c):
    boxes=[b.boundingBox for b in c.bRepBodies]
    return [min(getattr(b.minPoint,k) for b in boxes)*10 for k in 'xyz']+[
        max(getattr(b.maxPoint,k) for b in boxes)*10 for k in 'xyz']


def run(_context: str):
    m=Power();doc=m.app.activeDocument
    construction=json.loads((OUT/'construction.json').read_text(encoding='utf8'))
    service=json.loads((OUT/'service.json').read_text(encoding='utf8'))
    assert doc.dataFile.name=='pop!calc' and not doc.isModified
    assert doc.dataFile.versionNumber>10
    assert m.d.userParameters.count==construction['parameters']
    assert m.d.timeline.count==construction['timeline']
    assert service['source_native_sha256']==construction['candidate_sha256']
    assert service['service_poses']==209 and service['expected_lock_cases']==13
    assert not any(c['interferences'] for c in service['service'])
    assert not m.errors(),m.errors()
    assert not m.hits(m.physical())
    parts=[]
    for stem,prefix,qty in [('front-shell','Front_Shell',1),('rear-shell','Rear_Shell',1),
                          ('left-guide-keeper','P27_LEFT_REMOVABLE_GUIDE_KEEPER',3),
                          ('right-guide-keeper','P27_RIGHT_REMOVABLE_GUIDE_KEEPER',3)]:
        oc=m.findp(prefix);c=oc.component
        step=OUT/(stem+'-FIT-STUDY.step')
        stl=OUT/(stem+'-FIT-STUDY.stl')
        ex=m.d.exportManager
        assert ex.execute(ex.createSTEPExportOptions(str(step),c))
        opt=ex.createSTLExportOptions(c,str(stl))
        opt.isBinaryFormat=True
        opt.unitType=adsk.fusion.DistanceUnits.MillimeterDistanceUnits
        opt.meshRefinement=adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        assert ex.execute(opt)
        parts.append({'part':c.name,'quantity':qty,'step':str(step),'stl':str(stl),
                      'component_bounds_mm':local_bounds(c),'volume_mm3':sum(b.volume*1000 for b in c.bRepBodies),
                      'step_sha256':hashlib.sha256(step.read_bytes()).hexdigest(),
                      'stl_sha256':hashlib.sha256(stl.read_bytes()).hexdigest(),
                      'status':'FIT STUDY; material, dimensions, switch stack and process qualification pending'})
        (OUT/'export-progress.json').write_text(json.dumps(parts,indent=2),encoding='utf8')
    native=OUT/'popcalc_saved_with_guide_keepers.f3d'
    assert m.d.exportManager.execute(m.d.exportManager.createFusionArchiveExportOptions(str(native)))
    canonical=ROOT/'hardware/mechanical/fusion360/Phase26Prototype/native/popcalc_phase26_prototype.f3d'
    review=ROOT/'hardware/mechanical/fusion360/Phase27Prototype/native/popcalc_phase27_review.f3d'
    # Retain each previous exact archive before replacing its canonical path.
    for old in [canonical,review]:
        preserved=OUT/('previous-'+old.name)
        if not preserved.exists():preserved.write_bytes(old.read_bytes())
        assert m.d.exportManager.execute(m.d.exportManager.createFusionArchiveExportOptions(str(old)))
    result={'document':doc.name,'version':doc.dataFile.versionNumber,'lineage':doc.dataFile.id,
            'parameters':m.d.userParameters.count,'timeline':m.d.timeline.count,
            'parameter_expressions':{p.name:p.expression for p in m.d.userParameters},
            'physical_signatures':[{'path':o.fullPathName,'name':o.component.name,'bounds_mm':m.bbox(o),
                                     'volumes_mm3':[b.volume*1000 for b in o.component.bRepBodies]} for o in m.physical()],
            'parts':parts,'native':str(native),'native_sha256':hashlib.sha256(native.read_bytes()).hexdigest(),
            'canonical_native':str(canonical),'canonical_sha256':hashlib.sha256(canonical.read_bytes()).hexdigest(),
            'review_native':str(review),'review_sha256':hashlib.sha256(review.read_bytes()).hexdigest(),
            'prior_checkpoint':'Unchanged parts retain their v10 source/export evidence; these four families supersede the old shell exports.',
            'physical_tested':False,'manufacturing_release':False}
    assert not doc.isModified
    (OUT/'exports.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k!='parts'}))
