"""Measure F1 clearance against the current camera assembly over its full stroke.

This is a Fusion-only, reversible motion study. It does not save product geometry.
The generic motor and flex are still study envelopes, not qualified parts.
"""
import hashlib
import json
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT = Path(r'D:/popcalc-offload/phase27-v12-motion/f1-clearance-sweep-v12-20261026-0612.json')
PROGRESS = Path(r'D:/popcalc-offload/phase27-v12-motion/f1-clearance-sweep-v12-20261026-0612-progress.json')
sys_path = ROOT / 'hardware/mechanical/fusion360/Phase26CSidePower/scripts'
import sys
sys.path.insert(0, str(sys_path))
from p26c_common import Power


def run(_context: str):
    m = Power()
    doc = m.app.activeDocument
    assert doc.dataFile.name == 'pop!calc' and doc.dataFile.versionNumber == 12
    assert not doc.isModified and m.app.documents.count == 1
    assert (m.d.userParameters.count, m.d.timeline.count) == (217, 1706)
    assert not m.errors(), m.errors()
    assert m.n('lift_position') == 0 and m.n('power_press_study') == 0

    source = doc.dataFile
    archive = ROOT / 'hardware/mechanical/fusion360/Phase27Prototype/native/popcalc_phase27_review.f3d'
    pcb = ROOT / 'hardware/popcalc.kicad_pcb'
    source_hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (archive, pcb)}
    parameters = {p.name: p.expression for p in m.d.userParameters}
    scope = m.physical()
    f1 = m.findp('F1_045102')
    head = m.findp('06_Seeed114992267_HEAD')
    targets = {
        'support_frame': m.findp('01_support_frame'),
        'motor_mount': m.findp('08_motor_mount_bracket'),
        'unselected_motor_envelope': m.findp('09_motor_gearbox_ENVELOPE_UNSELECTED'),
        'moving_carriage': m.findp('03_moving_carriage'),
        'camera_head': head,
        'dynamic_flex_placeholder': m.findp('15_dynamic_flex_PLACEHOLDER'),
        'dynamic_flex_clearance_envelope': m.findp('16_dynamic_flex_CLEARANCE_ENVELOPE'),
    }
    assert any(o.fullPathName == f1.fullPathName for o in scope), f1.fullPathName

    def signature():
        return {o.fullPathName: {'bounds': m.bbox(o),
                                 'volumes_mm3': [b.volume * 1000 for b in o.component.bRepBodies]}
                for o in m.physical()}

    def gap(a, b):
        return min(m.app.measureManager.measureMinimumDistance(
            x.createForAssemblyContext(a), y.createForAssemblyContext(b)).value * 10
            for x in a.component.bRepBodies for y in b.component.bRepBodies)

    before = signature()
    f1_bbox_mm = m.bbox(f1)
    initial_head = m.bbox(head)
    fixed_targets = {name: targets[name] for name in ('support_frame', 'motor_mount', 'unselected_motor_envelope')}
    moving_targets = {name: target for name, target in targets.items() if name not in fixed_targets}
    fixed_gaps = {name: gap(f1, target) for name, target in fixed_targets.items()}
    rows = []
    PROGRESS.parent.mkdir(parents=True, exist_ok=True)
    assert not OUT.exists() and not PROGRESS.exists(), 'Refusing to overwrite prior evidence'
    PROGRESS.write_text(json.dumps({'status': 'running', 'positions': rows}, indent=2), encoding='utf-8')
    try:
        for step in range(49):
            lift = step * 0.25
            m.drive(lift)
            m.button(0)
            head_box = m.bbox(head)
            assert abs(head_box[1] - (initial_head[1] - lift)) < 0.001, (lift, head_box)
            hits = m.hits(scope)
            assert not hits, {'lift_mm': lift, 'interferences': hits}
            assert not m.errors(), {'lift_mm': lift, 'errors': m.errors()}
            rows.append({
                'lift_mm': lift,
                'head_y_mm': head_box[1],
                'f1_moving_clearance_mm': {name: gap(f1, other) for name, other in moving_targets.items()},
                'solid_interferences': hits,
            })
            PROGRESS.write_text(json.dumps({'status': 'running', 'completed_poses': len(rows),
                                            'fixed_f1_clearance_mm': fixed_gaps,
                                            'positions': rows}, indent=2), encoding='utf-8')
    finally:
        m.drive(0)
        m.button(0)
        for name, expression in parameters.items():
            m.d.userParameters.itemByName(name).expression = expression
        adsk.doEvents()
        assert m.d.computeAll() and not m.errors(), m.errors()
        # Discard all temporary motion edits, then verify the exact saved cloud
        # version reopens cleanly before comparing its geometry.
        doc.close(False)
        reopened = m.app.documents.open(source, True)
        assert reopened and not reopened.isModified
        assert reopened.dataFile.versionNumber == 12

    m = Power()
    doc = m.app.activeDocument
    after = signature()
    assert before.keys() == after.keys()
    deltas = [abs(a - b) for path in before for a, b in zip(
        before[path]['bounds'] + before[path]['volumes_mm3'],
        after[path]['bounds'] + after[path]['volumes_mm3'])]
    assert max(deltas, default=0) < 1e-4, max(deltas, default=0)
    assert parameters == {p.name: p.expression for p in m.d.userParameters}
    assert not doc.isModified, 'Temporary motion edits left the saved document modified'
    assert source_hashes == {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (archive, pcb)}
    assert len(rows) == 49 and all(not r['solid_interferences'] for r in rows)

    minima = dict(fixed_gaps)
    minima.update({name: min(r['f1_moving_clearance_mm'][name] for r in rows) for name in moving_targets})
    report = {
        'document': doc.name,
        'version': doc.dataFile.versionNumber,
        'parameters': m.d.userParameters.count,
        'timeline': m.d.timeline.count,
        'poses': 49,
        'stroke_mm': [0, 12],
        'step_mm': 0.25,
        'physical_scope_occurrences': len(scope),
        'f1_bbox_mm': f1_bbox_mm,
        'minimum_f1_clearance_by_target_mm': minima,
        'interference_pose_count': 0,
        'maximum_head_travel_error_mm': max(abs(r['head_y_mm'] - (initial_head[1] - r['lift_mm'])) for r in rows),
        'max_geometry_restore_delta': max(deltas, default=0),
        'saved_source_reopened_clean': not doc.isModified,
        'source_hashes_unchanged': True,
        'physical_tested': False,
        'qualifications': [
            'Motor geometry is an unselected generic envelope.',
            'Flex geometry is a placeholder and clearance envelope; no dynamic-flex fatigue qualification.',
            'Discrete native CAD poses do not prove tolerance, vibration, service or physical fit.',
        ],
        'positions': rows,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    PROGRESS.write_text(json.dumps({'status': 'complete', 'completed_poses': len(rows),
                                    'final_report': str(OUT),
                                    'fixed_f1_clearance_mm': fixed_gaps}, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'positions'}, indent=2))
