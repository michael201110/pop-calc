"""Dimensioned internal tolerance candidates; does not alter approved geometry."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];HW=R/'hardware';V=HW/'validation/phase11-12';V.mkdir(exist_ok=True)
base=json.loads((HW/'validation/phase10/tolerance-flex-review.json').read_text())
changes={
 'recessed display carrier to main front':(.20,'Increase internal carrier-to-PCB separation by0.20; verify glass recess/protection, stops and cable fold. No Z direction approved before detailed drawing.'),
 'key stem to maximum switch+solder':(.20,'Shorten plunger/stem by0.20; establish resulting released clearance and required extra actuation stroke on a sample coupon.'),
 'camera guide to recessed display frame':(.20,'Local guide/frame relief0.20 at interference-sensitive region; verify remaining guide wall, stiffness and full12mm camera path.'),
 'keycap radial hole alignment':(.20,'Increase hole radial clearance0.20 (diameter+0.40), same key centres/cap diameters; verify flanges, retention, ligaments and dust/feel tradeoff.')}
rows=[]
for c in base['checks']:
    if c['fit'] not in changes:continue
    delta,note=changes[c['fit']];nominal=c['nominal_mm']+delta;residual=nominal-sum(c['assumed_losses_mm'])
    assert residual>0
    rows.append(dict(fit=c['fit'],original_nominal_mm=c['nominal_mm'],internal_clearance_gain_mm=delta,
                     candidate_nominal_mm=round(nominal,4),candidate_assumed_residual_mm=round(residual,4),
                     proposal=note,status='UNAPPLIED candidate; measured process/strength/actuation/flex validation BLOCKED'))
before=json.loads((HW/'validation/handover-2026-10-20/before-files.json').read_text())
native=[x for x in before if Path(x['path']).suffix in ['.kicad_sch','.kicad_pcb','.kicad_pro','.kicad_mod','.step']]
assert all(hashlib.sha256((R/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in native)
key=HW/'mechanical/key-coordinates-hothmi.csv';assert hashlib.sha256(key.read_bytes()).hexdigest()=='42eaa91f23bbe32664abed643d3c5192421a3fbc8395a0ce0236a6d7f7371668'
result=dict(status='Electrical and assembly release remain BLOCKED',candidates=rows,native_files_unchanged=len(native),
            approved_body_mm=[180,95,14],corner_radius_mm=0,keys=49,physical_tests=False,
            note='Arithmetic sensitivity study only, not CAD corrections applied or a new collision/motion test')
(V/'tolerance-candidates.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
