"""Native temporary-solid fault checks for the current-part comparison tool."""
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

SCRIPTS = Path('C:/Users/michael/Documents/GitHub/popcalc/hardware/mechanical/fusion360/Phase27Prototype/scripts')
sys.path.insert(0, str(SCRIPTS))
from audit_current_part_step_geometry import delta_set


def box(tmp, centre, size):
    return tmp.createBox(adsk.core.OrientedBoundingBox3D.create(
        adsk.core.Point3D.create(*centre), adsk.core.Vector3D.create(1, 0, 0),
        adsk.core.Vector3D.create(0, 1, 0), *size))


def run(_context):
    app = adsk.core.Application.get()
    original = app.activeDocument
    assert original.dataFile.versionNumber == 12 and not original.isModified
    tmp = adsk.fusion.TemporaryBRepManager.get()
    source = box(tmp, (0, 0, 0), (1, 1, 1))
    small = box(tmp, (0, 0, 0), (.02, .02, .02))  # 0.2 mm interior cube
    cavity = tmp.copy(source)
    assert tmp.booleanOperation(cavity, small, adsk.fusion.BooleanTypes.DifferenceBooleanType)
    assert source.boundingBox.minPoint.isEqualTo(cavity.boundingBox.minPoint)
    assert source.boundingBox.maxPoint.isEqualTo(cavity.boundingBox.maxPoint)
    checks = {
        'identical_empty': not delta_set(tmp, [source], [tmp.copy(source)]),
        'interior_cavity_rejected_with_identical_bounds': bool(delta_set(tmp, [source], [cavity])),
        'extra_disconnected_body_rejected': bool(delta_set(tmp, [source, box(tmp, (2, 0, 0), (.02, .02, .02))], [source])),
        'empty_import_rejected': bool(delta_set(tmp, [source], [])),
    }
    left = box(tmp, (-.25, 0, 0), (.5, 1, 1))
    right = box(tmp, (.25, 0, 0), (.5, 1, 1))
    checks['split_equivalent_set_accepted'] = (not delta_set(tmp, [source], [left, right])
                                                and not delta_set(tmp, [left, right], [source]))
    assert all(checks.values()), checks
    result = {'checks': checks, 'passed': len(checks),
              'scope': 'Analytical native temporary solids; not product fit or physical testing',
              'product_modified': False, 'physical_tested': False}
    Path('D:/popcalc-offload/phase27-endpoint-space/keeper-export-audit/comparator-fault-checks.json').write_text(
        json.dumps(result, indent=2), encoding='utf8')
    assert not original.isModified
    print(json.dumps(result))
