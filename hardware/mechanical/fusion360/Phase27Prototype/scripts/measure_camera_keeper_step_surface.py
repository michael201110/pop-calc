"""Quantify, not waive, the current keeper's curved STEP surface difference."""
import hashlib
import json
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT = Path('C:/Users/michael/Documents/GitHub/popcalc')
OUT = Path('D:/popcalc-offload/phase27-endpoint-space/keeper-export-audit')


def sample(app, face, other):
    ev = face.evaluator
    limits = ev.parametricRange()
    rows = []
    # Uniform parameter samples are a diagnostic, not a continuous maximum or
    # equal-distance grid. Explicitly preserve that limitation in the report.
    for i in range(41):
        for j in range(41):
            uv = adsk.core.Point2D.create(
                limits.minPoint.x + (limits.maxPoint.x - limits.minPoint.x) * i / 40,
                limits.minPoint.y + (limits.maxPoint.y - limits.minPoint.y) * j / 40)
            if not ev.isParameterOnFace(uv):
                continue
            ok, point = ev.getPointAtParameter(uv)
            assert ok
            measured = app.measureManager.measureMinimumDistance(point, other)
            assert measured
            rows.append({'point_mm': [x * 10 for x in point.asArray()],
                         'distance_mm': measured.value * 10})
    assert len(rows) >= 100
    return {'samples': len(rows), 'maximum_sample': max(rows, key=lambda x: x['distance_mm']),
            'mean_distance_mm': sum(x['distance_mm'] for x in rows) / len(rows)}


def run(_context):
    app = adsk.core.Application.get()
    original = app.activeDocument
    assert original.dataFile.id == 'urn:adsk.wipprod:dm.lineage:48iS-ZugTUeCWM-bcLYm7w'
    assert original.dataFile.versionNumber == 12 and not original.isModified
    d = adsk.fusion.Design.cast(app.activeProduct)
    component = next(o.component for o in d.rootComponent.allOccurrences
                     if o.component.name == '19_removable_CAMERA_END_KEEPER_PROVISIONAL_SHEET')
    tmp = adsk.fusion.TemporaryBRepManager.get()
    body = tmp.copy(component.bRepBodies.item(0))
    source = [f for f in body.faces if f.geometry.objectType == 'adsk::core::NurbsSurface']
    assert len(source) == 1
    path = ROOT / 'hardware/mechanical/fusion360/Phase27Prototype/exports/step/camera-end-keeper-FIT-STUDY.step'
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    imported = app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(str(path)))
    assert imported
    try:
        step = adsk.fusion.Design.cast(app.activeProduct)
        bodies = [b for b in step.rootComponent.bRepBodies]
        bodies += [b.createForAssemblyContext(o) for o in step.rootComponent.allOccurrences
                   for b in o.component.bRepBodies]
        assert len(bodies) == 1
        other_body = tmp.copy(bodies[0])
        target = [f for f in other_body.faces if f.geometry.objectType == 'adsk::core::NurbsSurface']
        assert len(target) == 1
        result = {'source_version': 12, 'step_sha256': digest,
                  'source_to_STEP': sample(app, source[0], target[0]),
                  'STEP_to_source': sample(app, target[0], source[0]),
                  'scope': '41x41 trimmed-parameter grid on the sole curved Nurbs face, in each direction',
                  'limitations': ['Finite samples do not prove a continuous maximum deviation',
                                  'This does not change the failed exact solid-set result or approve an export tolerance',
                                  'No physical/process/strength or manufacturing qualification'],
                  'product_modified': False, 'physical_tested': False}
        (OUT / 'keeper-surface-samples.json').write_text(json.dumps(result, indent=2), encoding='utf8')
        print(json.dumps(result))
    finally:
        original.activate()
        imported.close(False)
    assert not original.isModified
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
