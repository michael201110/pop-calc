"""Reopen the changed part STEP files and final native archive in Fusion.

Duplicate native archives are verified by byte hash instead of needlessly loading
the same large assembly more than once. Distinct archives are each reopened.
"""
import hashlib
import gc
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-guide-keepers')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def box(bodies):
    bb=[b.boundingBox for b in bodies]
    return [min(getattr(b.minPoint,k) for b in bb)*10 for k in 'xyz']+[
        max(getattr(b.maxPoint,k) for b in bb)*10 for k in 'xyz']


def difference(tmp,a,b):
    copy=tmp.copy(a)
    assert tmp.booleanOperation(copy,b,adsk.fusion.BooleanTypes.DifferenceBooleanType)
    assert copy.isValid
    return {'faces':copy.faces.count,'volume_mm3':copy.volume*1000}


def equivalent(tmp,a,b):
    delta=[difference(tmp,a,b),difference(tmp,b,a)]
    return all(v['faces']==0 for v in delta),delta


def run(_context: str):
    app=adsk.core.Application.get();product=app.activeDocument
    assert product.dataFile.name=='pop!calc' and not product.isModified
    assert app.documents.count==1, 'Do not close or disturb unrelated documents'
    source_file=product.dataFile
    exports=json.loads((OUT/'exports.json').read_text(encoding='utf8'))
    source=Power();tmp=adsk.fusion.TemporaryBRepManager.get()
    assert source.d.userParameters.count==exports['parameters']
    assert source.d.timeline.count==exports['timeline']
    assert source_file.versionNumber==exports['version']
    world_refs={};component_refs={}
    for oc in source.physical():
        world_refs[oc.fullPathName]=[tmp.copy(b.createForAssemblyContext(oc)) for b in oc.component.bRepBodies]
        if oc.component.name not in component_refs:
            component_refs[oc.component.name]=[tmp.copy(b) for b in oc.component.bRepBodies]
    results={'STEP':[],'native':[],'equivalent_native_archives':[],
             'physical_tested':False,'manufacturing_release':False}
    # Prove the comparison rejects a real internal defect even when the outside
    # bounds match and the missing volume is below the former0.01mm3 estimate gate.
    pristine=component_refs['P27_LEFT_REMOVABLE_GUIDE_KEEPER_PROCESS_UNQUALIFIED'][0]
    defective=tmp.copy(pristine)
    cube=tmp.createBox(adsk.core.OrientedBoundingBox3D.create(
        adsk.core.Point3D.create(.56,7.5,.34),adsk.core.Vector3D.create(1,0,0),
        adsk.core.Vector3D.create(0,1,0),.02,.02,.02))
    assert tmp.booleanOperation(defective,cube,adsk.fusion.BooleanTypes.DifferenceBooleanType)
    same_bounds=max(abs(a-b) for a,b in zip(box([pristine]),box([defective])))<1e-6
    same,diffs=equivalent(tmp,pristine,defective)
    assert same_bounds and not same,diffs
    results['geometry_fault_injection']={'cube_side_mm':.2,'outside_bounds_unchanged':same_bounds,
                                          'rejected':not same,'native_differences':diffs}
    for part in exports['parts']:
        step=Path(part['step'])
        assert hashlib.sha256(step.read_bytes()).hexdigest()==part['step_sha256']
        doc=app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(str(step)))
        assert doc
        d=adsk.fusion.Design.cast(app.activeProduct)
        bodies=list(d.rootComponent.bRepBodies)+[b.createForAssemblyContext(o) for o in d.rootComponent.allOccurrences for b in o.component.bRepBodies]
        actual=box(bodies)
        delta=max(abs(a-b) for a,b in zip(actual,part['component_bounds_mm']))
        assert delta<.002,(step,actual,delta)
        volume=sum(b.volume*1000 for b in bodies)
        ref=component_refs[part['part']]
        assert len(bodies)==len(ref)==1
        same,diffs=equivalent(tmp,ref[0],bodies[0])
        assert same,(step,diffs)
        results['STEP'].append({'file':str(step),'sha256':part['step_sha256'],'bounds_mm':actual,
                                'max_delta_mm':delta,'reopened_in_Fusion':True,
                                'volume_property_delta_mm3':volume-part['volume_mm3'],
                                'bidirectional_native_difference':diffs,
                                'geometric_equivalence':'Both native Boolean differences have zero faces, within Fusion modelling tolerance'})
        product.activate();doc.close(False)
        d=None;doc=None;bodies=None
        gc.collect()
        (OUT/'reopen-progress.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    # This laptop is near its commit limit. Close only the just-saved calculator
    # before importing another complete assembly; reopen its exact cloud file at
    # the end. Recovery copies and the source cloud version already exist.
    assert not product.isModified
    product.close(False);product=None
    source=None;oc=None
    gc.collect()
    seen={}
    for field,hashfield in [('canonical_native','canonical_sha256'),('review_native','review_sha256'),('native','native_sha256')]:
        path=Path(exports[field]);digest=hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest==exports[hashfield]
        if digest in seen:
            results['equivalent_native_archives'].append({'file':str(path),'sha256':digest,'byte_identical_to_reopened':seen[digest]})
            continue
        doc=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(path)))
        assert doc
        m=Power()
        assert m.d.userParameters.count==exports['parameters']
        assert m.d.timeline.count==exports['timeline']
        assert not m.errors(),m.errors()
        assert {p.name:p.expression for p in m.d.userParameters}==exports['parameter_expressions']
        actual={o.fullPathName:o for o in m.physical()}
        assert len(actual)==len(exports['physical_signatures'])==97
        max_delta=0
        for prior in exports['physical_signatures']:
            oc=actual[prior['path']]
            values=m.bbox(oc)
            delta=max([abs(a-b) for a,b in zip(values,prior['bounds_mm'])]+[
                       abs(a-b.volume*1000) for a,b in zip(prior['volumes_mm3'],oc.component.bRepBodies)])
            assert max(abs(a-b) for a,b in zip(values,prior['bounds_mm']))<.001,(prior['path'],values)
            refs=world_refs[prior['path']]
            bodies=list(oc.component.bRepBodies)
            assert len(bodies)==len(refs)
            for ref,body in zip(refs,bodies):
                same,diffs=equivalent(tmp,ref,body.createForAssemblyContext(oc))
                assert same,(prior['path'],diffs)
            max_delta=max(max_delta,delta)
        assert not m.hits(m.physical())
        results['native'].append({'file':str(path),'sha256':digest,'parameters':exports['parameters'],'timeline':exports['timeline'],
                                  'physical_parts':97,'all_parameter_expressions_match':True,
                                  'max_bounds_or_volume_property_delta':max_delta,
                                  'all_bodies_zero_bidirectional_boolean_difference':True,
                                  'reopened_in_Fusion':True,'feature_errors_warnings':[]})
        seen[digest]=str(path)
        doc.close(False)
        doc=None;m=None;actual=None;oc=None;bodies=None;body=None
        gc.collect()
        (OUT/'reopen-progress.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    product=app.documents.open(source_file,True)
    assert product and not product.isModified
    restored=adsk.fusion.Design.cast(app.activeProduct)
    assert restored.userParameters.count==exports['parameters'] and restored.timeline.count==exports['timeline']
    assert product.dataFile.id==exports['lineage'] and product.dataFile.versionNumber==exports['version']
    results['source_cloud_document_reopened']=True
    results['source_document_clean']=True
    results['result']='PASS'
    (OUT/'reopen.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    print(json.dumps({'STEP_reopened':len(results['STEP']),'native_reopened':len(results['native']),
                      'byte_identical_native_copies':len(results['equivalent_native_archives']),'result':'PASS'}))
