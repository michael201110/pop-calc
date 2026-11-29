"""Reopen the derived native and assembly STEP; compare every named body group."""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-endpoint-space')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase27Prototype/scripts'))
from p26c_common import Power
from build_keeper_slot_specimens import same_shape


def run(_context: str):
    app=adsk.core.Application.get();original=app.activeDocument
    report=json.loads((OUT/'review.json').read_text());audit=json.loads((OUT/'space-audit.json').read_text())
    assert original.dataFile.id==audit['source']['lineage'] and original.dataFile.versionNumber==12 and not original.isModified
    assert hashlib.sha256((OUT/'space-audit.json').read_bytes()).hexdigest()==report['source_audit_sha256']
    for key in ['native','step']:assert hashlib.sha256(Path(report[key]).read_bytes()).hexdigest()==report[key+'_sha256']
    imported=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(report['native']))
    assert imported
    m=Power();tmp=adsk.fusion.TemporaryBRepManager.get()
    assert m.d.userParameters.count==report['parameters']==15 and m.d.timeline.count==report['timeline']==74
    assert m.d.computeAll() and not m.errors(),m.errors()
    source={o.component.name:tmp.copy(o.component.bRepBodies.item(0)) for o in m.root.occurrences}
    assert len(source)==len(report['parts'])==33
    p=m.d.userParameters.itemByName('trial1_x');before=p.expression
    p.expression='85.6 mm';assert m.d.computeAll() and not m.errors()
    oc=next(o for o in m.root.occurrences if o.component.name=='PCB_UPPER_TRIAL_NOT_SELECTED')
    assert abs(m.bbox(oc)[0]-85.6)<1e-6
    p.expression=before;assert m.d.computeAll() and not m.errors()
    for o in m.root.occurrences:same_shape(tmp,source[o.component.name],o.component.bRepBodies.item(0))
    original.activate();imported.close(False)
    imported=app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(report['step']))
    assert imported
    d=adsk.fusion.Design.cast(app.activeProduct)
    checked=[];issues=[]
    for row in report['parts']:
        matches=[o for o in d.rootComponent.allOccurrences if o.component.name==row['name']]
        assert len(matches)==1,(row['name'],[o.component.name for o in d.rootComponent.allOccurrences])
        oc=matches[0]
        bodies=[b.createForAssemblyContext(oc) for b in oc.component.bRepBodies]
        bodies += [b.createForAssemblyContext(child) for child in d.rootComponent.allOccurrences
                   if child.fullPathName.startswith(oc.fullPathName+'+') for b in child.component.bRepBodies]
        assert bodies,row['name']
        # A STEP reader may split disconnected solids. Compare each named
        # source group as a set, preserving identities despite overlaps between
        # trial boxes and context; do not collapse the assembly into a union.
        remainder=tmp.copy(source[row['name']])
        for body in bodies:
            delta=tmp.copy(body)
            assert tmp.booleanOperation(delta,source[row['name']],adsk.fusion.BooleanTypes.DifferenceBooleanType)
            if delta.faces.count:
                issues.append({'name':row['name'],'direction':'extra imported material',
                               'faces':delta.faces.count,'volume_mm3':delta.volume*1000,
                               'area_mm2':delta.area*100})
            if remainder.faces.count:
                assert tmp.booleanOperation(remainder,body,adsk.fusion.BooleanTypes.DifferenceBooleanType)
        if remainder.faces.count:
            issues.append({'name':row['name'],'direction':'missing imported material',
                           'faces':remainder.faces.count,'volume_mm3':remainder.volume*1000,
                           'area_mm2':remainder.area*100})
        checked.append({'name':row['name'],'imported_bodies':len(bodies),
                        'exact_set_difference_empty':not any(r['name']==row['name'] for r in issues)})
    # Confirm all imported solid-bearing occurrences belong to one checked
    # group; no extra unlabeled bodies may be ignored by name matching.
    assert d.rootComponent.bRepBodies.count==0
    source_names=set(source)
    for oc in d.rootComponent.allOccurrences:
        if not oc.component.bRepBodies.count:continue
        assert any(part.split(':')[0] in source_names for part in oc.fullPathName.split('+')),oc.fullPathName
    original.activate();imported.close(False)
    assert not original.isModified and original.dataFile.versionNumber==12
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in audit['source']['protected_sha256'].items())
    result={'result':'NATIVE REOPEN/DRIVING RESTORE PASS; STEP COMPARISON INCOMPLETE' if issues else 'NATIVE REOPEN, DRIVING POSITION RESTORE AND33 EXACT STEP GROUP COMPARISONS PASS',
            'native_sha256':report['native_sha256'],'step_sha256':report['step_sha256'],
            'groups':checked,'STEP_differences':issues,'STEP_exact_validation_passed':not issues,
            'native_reopen_and_parameter_restore_passed':True,
            'product_modified':False,'physical_tested':False,
            'limits':report['limits']}
    (OUT/'reopen.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k!='groups'}))
    assert not issues, 'STEP exact comparison failed; full differences saved, original source restored'
