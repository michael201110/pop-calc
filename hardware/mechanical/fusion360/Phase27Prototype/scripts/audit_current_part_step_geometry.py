"""Fresh bidirectional solid-set comparisons of current product STEP families.

Earlier reopen checks cover bounds/loading, not exact interior geometry. Preserve
their evidence and report this stronger independent result without loosening it.
"""
import hashlib
import json
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT = Path('C:/Users/michael/Documents/GitHub/popcalc')
OUT = Path('D:/popcalc-offload/phase27-endpoint-space/keeper-export-audit')


def delta_set(tmp, first, second):
    differences = []
    for body in first:
        delta = tmp.copy(body)
        for other in second:
            if not delta.faces.count:
                break
            assert tmp.booleanOperation(delta, other, adsk.fusion.BooleanTypes.DifferenceBooleanType)
        if delta.faces.count:
            differences.append({'faces': delta.faces.count, 'volume_mm3': delta.volume * 1000,
                                'bounds_mm': [x * 10 for x in delta.boundingBox.minPoint.asArray()
                                              + delta.boundingBox.maxPoint.asArray()]})
    return differences


def run(_context):
    app = adsk.core.Application.get()
    original = app.activeDocument
    assert original.dataFile.id == 'urn:adsk.wipprod:dm.lineage:48iS-ZugTUeCWM-bcLYm7w'
    assert original.dataFile.versionNumber == 12 and not original.isModified
    source = adsk.fusion.Design.cast(app.activeProduct)
    manifest_path = ROOT / 'hardware/mechanical/fusion360/Phase27Prototype/reports/current-exports.json'
    manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    manifest = json.loads(manifest_path.read_text())
    tmp = adsk.fusion.TemporaryBRepManager.get()
    rows = []
    OUT.mkdir(parents=True, exist_ok=True)
    for part in manifest['parts']:
        occurrences = [o for o in source.rootComponent.allOccurrences if o.component.name == part['part']]
        assert occurrences, part['part']
        components = {o.component.entityToken for o in occurrences}
        assert len(components) == 1, (part['part'], 'Multiple different component definitions')
        native = [tmp.copy(b) for b in occurrences[0].component.bRepBodies]
        path = ROOT / part['step']
        step_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if 'step_sha256' in part:
            assert step_hash == part['step_sha256'], (str(path), 'Published hash mismatch')
        imported = app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(str(path)))
        assert imported
        try:
            d = adsk.fusion.Design.cast(app.activeProduct)
            bodies = [tmp.copy(b) for b in d.rootComponent.bRepBodies]
            bodies += [tmp.copy(b.createForAssemblyContext(o)) for o in d.rootComponent.allOccurrences
                       for b in o.component.bRepBodies]
            assert bodies, part['part']
            missing = delta_set(tmp, native, bodies)
            extra = delta_set(tmp, bodies, native)
            rows.append({'part': part['part'], 'step': str(path), 'step_sha256': step_hash,
                         'native_bodies': len(native), 'imported_bodies': len(bodies),
                         'missing': missing, 'extra': extra, 'exact_set_empty': not missing and not extra})
        finally:
            original.activate()
            imported.close(False)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == step_hash
        result = {'status': 'IN PROGRESS', 'source_version': 12,
                  'manifest_sha256': manifest_hash, 'scope': 'current product families, not separate process coupons',
                  'parts': rows, 'physical_tested': False, 'production_modified': False}
        (OUT / 'current-family-geometry.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    assert len(rows) == len(manifest['parts']) == 26
    assert not original.isModified
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == manifest_hash
    result['status'] = 'EXACT SET COMPARISONS COMPLETE; see each part, not a manufacturing release'
    result['exact_pass'] = sum(x['exact_set_empty'] for x in rows)
    result['nonempty_difference'] = len(rows) - result['exact_pass']
    (OUT / 'current-family-geometry.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    print(json.dumps({k: v for k, v in result.items() if k != 'parts'}))
