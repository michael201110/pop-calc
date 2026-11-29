"""Isolate camera-keeper STEP differences; never change the product or archives."""
import hashlib
import json
from pathlib import Path
import adsk.core
import adsk.fusion

OUT = Path('D:/popcalc-offload/phase27-endpoint-space/keeper-export-audit')


def signature(body):
    return {'faces': body.faces.count, 'volume_mm3': body.volume * 1000,
            'bounds_mm': [x * 10 for x in body.boundingBox.minPoint.asArray()
                          + body.boundingBox.maxPoint.asArray()]}


def differences(tmp, source, imported):
    extra = tmp.copy(imported)
    missing = tmp.copy(source)
    assert tmp.booleanOperation(extra, source, adsk.fusion.BooleanTypes.DifferenceBooleanType)
    assert tmp.booleanOperation(missing, imported, adsk.fusion.BooleanTypes.DifferenceBooleanType)
    return {name: signature(body) if body.faces.count else {'faces': 0}
            for name, body in [('extra', extra), ('missing', missing)]}


def run(_context):
    app = adsk.core.Application.get()
    original = app.activeDocument
    assert original.dataFile.id == 'urn:adsk.wipprod:dm.lineage:48iS-ZugTUeCWM-bcLYm7w'
    assert original.dataFile.versionNumber == 12 and not original.isModified
    d = adsk.fusion.Design.cast(app.activeProduct)
    oc = next(o for o in d.rootComponent.allOccurrences
              if o.component.name == '19_removable_CAMERA_END_KEEPER_PROVISIONAL_SHEET')
    assert oc.component.bRepBodies.count == 1
    tmp = adsk.fusion.TemporaryBRepManager.get()
    source = tmp.copy(oc.component.bRepBodies.item(0))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / 'native-component-NOT-FOR-MANUFACTURE.step'
    assert not path.exists(), 'Preserve previous audit before repeating exports'
    assert d.exportManager.execute(d.exportManager.createSTEPExportOptions(str(path), oc.component))
    imported = app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(str(path)))
    assert imported
    try:
        step = adsk.fusion.Design.cast(app.activeProduct)
        bodies = [b for b in step.rootComponent.bRepBodies]
        bodies += [b.createForAssemblyContext(o) for o in step.rootComponent.allOccurrences
                   for b in o.component.bRepBodies]
        assert len(bodies) == 1, len(bodies)
        result = {'source_version': 12, 'component': oc.component.name,
                  'source': signature(source), 'imported': signature(bodies[0]),
                  'direct_source_roundtrip': differences(tmp, source, bodies[0]),
                  'export_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                  'product_modified': False, 'physical_tested': False}
        (OUT / 'direct-roundtrip.json').write_text(json.dumps(result, indent=2), encoding='utf8')
        print(json.dumps(result))
    finally:
        original.activate()
        imported.close(False)
    assert not original.isModified
