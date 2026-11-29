"""Reopen each STEP and both native exports in Fusion, one document at a time."""
import json
import hashlib
import gc
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT = ROOT / 'hardware/mechanical/fusion360/Phase27Prototype'


def bounds(d):
    boxes = [b.createForAssemblyContext(o).boundingBox for o in d.rootComponent.allOccurrences
             for b in o.component.bRepBodies] + [b.boundingBox for b in d.rootComponent.bRepBodies]
    return [min(getattr(b.minPoint, k) for b in boxes)*10 for k in 'xyz'] + [
        max(getattr(b.maxPoint, k) for b in boxes)*10 for k in 'xyz']


def run(_context: str):
    app = adsk.core.Application.get()
    original = app.activeDocument
    assert original.dataFile and original.dataFile.name == 'pop!calc' and not original.isModified
    assert app.documents.count==1, 'Preserve unrelated documents'
    source_file=original.dataFile
    ex = json.loads((OUT/'reports/current-exports.json').read_text())
    cp = json.loads((OUT/'reports/fit-coupons.json').read_text())
    results = []
    for item in ex['parts'] + cp['parts']:
        doc = app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(str(ROOT/item['step'])))
        assert doc, item['step']
        d = adsk.fusion.Design.cast(app.activeProduct)
        bb = bounds(d)
        delta = max(abs(a-b) for a,b in zip(bb,item['component_bounds_mm']))
        assert delta < .002, (item['part'], bb, delta)
        results.append({'step':item['step'], 'reopened_in_Fusion':True, 'bbox_mm':bb,
                        'max_bounds_difference_mm':delta,'sha256':hashlib.sha256((ROOT/item['step']).read_bytes()).hexdigest()})
        original.activate()
        doc.close(False)
        doc=None;d=None
        gc.collect()
        (OUT/'reports/reopen-progress.json').write_text(json.dumps(results,indent=2))
    # Native history validation, not merely ZIP inspection.
    native_results=[]
    canonical={**ex,'native':ex['canonical_native']}
    # The original is already saved. Avoid holding two full calculator histories
    # on this memory-constrained laptop; reopen the exact cloud file afterward.
    original.close(False);original=None
    gc.collect()
    for item in [ex,canonical,cp]:
        options=app.importManager.createFusionArchiveImportOptions(str(ROOT/item['native']))
        doc=app.importManager.importToNewDocument(options)
        assert doc
        d=adsk.fusion.Design.cast(app.activeProduct)
        assert d.userParameters.count == item['parameters'], (item['native'],d.userParameters.count)
        assert d.timeline.count == item['timeline'], (item['native'],d.timeline.count)
        errors=[{'name':d.timeline.item(i).name,'message':d.timeline.item(i).errorOrWarningMessage}
                for i in range(d.timeline.count) if d.timeline.item(i).healthState in (1,2)]
        assert not errors, errors
        native_results.append({'native':item['native'],'reopened_in_Fusion':True,
                               'parameters':d.userParameters.count,'timeline':d.timeline.count,'errors':errors,
                               'sha256':hashlib.sha256((ROOT/item['native']).read_bytes()).hexdigest()})
        doc.close(False);doc=None;d=None
        gc.collect()
    original=app.documents.open(source_file,True)
    assert original and not original.isModified
    report={'result':'PASS','STEP':results,'native':native_results,'original_clean':not original.isModified,
            'physical_tested':False,'manufacturing_released':False}
    (OUT/'reports/reopen-validation.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({'STEP_reopened':len(results),'native_reopened':len(native_results),'result':'PASS'}))
