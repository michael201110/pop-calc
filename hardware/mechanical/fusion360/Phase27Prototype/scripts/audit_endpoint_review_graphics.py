"""Inspect native display state without changing geometry or saved archives."""
import hashlib
import json
from pathlib import Path
import adsk.core
import adsk.fusion

OUT = Path('D:/popcalc-offload/phase27-endpoint-space')


def run(_context):
    app = adsk.core.Application.get()
    original = app.activeDocument
    assert original.dataFile.id == 'urn:adsk.wipprod:dm.lineage:48iS-ZugTUeCWM-bcLYm7w'
    assert original.dataFile.versionNumber == 12 and not original.isModified
    review = json.loads((OUT / 'review.json').read_text())
    path = Path(review['native'])
    assert hashlib.sha256(path.read_bytes()).hexdigest() == review['native_sha256']
    doc = app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(path)))
    assert doc
    try:
        doc.activate()
        design = adsk.fusion.Design.cast(app.activeProduct)
        assert design.userParameters.count == 15
        rows = []
        for oc in design.rootComponent.occurrences:
            for body in oc.component.bRepBodies:
                rows.append({
                    'component': oc.component.name,
                    'occurrence_visible': oc.isVisible,
                    'visible_opacity': oc.visibleOpacity,
                    'body_visible': body.isVisible,
                    'body_opacity': body.opacity,
                    'is_solid': body.isSolid,
                    'face_count': body.faces.count,
                    'display_mesh_count': body.meshManager.displayMeshes.count,
                })
        result = {'native_sha256': review['native_sha256'], 'bodies': rows,
                  'purpose': 'Display-state diagnostic only; no new fit or geometry validation',
                  'product_modified': False, 'archive_modified': False}
        (OUT / 'graphics-state.json').write_text(json.dumps(result, indent=2), encoding='utf8')
        print(json.dumps(result))
    finally:
        original.activate()
        doc.close(False)
    assert not original.isModified
    assert hashlib.sha256(path.read_bytes()).hexdigest() == review['native_sha256']
