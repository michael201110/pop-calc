"""Reopen existing CAD exports and review saved tolerances without regeneration."""
from pathlib import Path
import hashlib, json
import cadquery as cq

R=Path(__file__).resolve().parents[2]
V=R/'hardware/validation/handover-2026-10-20'
rows=[]
for path in sorted((R/'hardware/mechanical/cad/phase10-exports').glob('*.step')):
    shape=cq.importers.importStep(str(path)).val()
    assert shape.isValid() and len(shape.Solids())>0,path
    rows.append(dict(path=path.relative_to(R).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                     valid=True,solids=len(shape.Solids())))
assert len(rows)==6
t=json.loads((R/'hardware/validation/phase10/tolerance-flex-review.json').read_text())
for c in t['checks']:
    assert abs(c['nominal_mm']-sum(c['assumed_losses_mm'])-c['remaining_mm'])<1e-8
failed=[c for c in t['checks'] if c['remaining_mm']<=0]
assert len(failed)==4
result=dict(STEPs=rows,tolerance_checks=len(t['checks']),nonpositive_margins=failed,
            scope='Existing STEP integrity and arithmetic rechecked; no CAD regeneration, new motion simulation or physical test',
            cadquery=cq.__version__)
(V/'cad-review.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
