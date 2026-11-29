"""Accept only the reviewed, DRC-clean support candidate into the existing main PCB.

Refuses to overwrite any intervening canonical edit. Preserved baseline remains
immutable. This is an engineering milestone, not manufacturing release.
"""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import hashlib
import json
import shutil

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
review=json.loads((V/'candidate-review.json').read_text())
packaging=json.loads((V/'packaging-check.json').read_text())
candidate=HW.parent/review['candidate']
assert sha(candidate)==review['candidate_sha256']==packaging['candidate_sha256']
assert review['old_footprints_unchanged'] and review['outline_unchanged'] and review['schematics_unchanged']
assert not packaging['seated_collisions']
for key in ('seating','camera','insertion_against_frozen_sleeve'):assert all(not x['collisions'] for x in packaging[key])
drc=json.loads((V/'repaired-drc.json').read_text())
assert not drc['violations'] and not drc['unconnected_items'] and not drc['ignored_checks']
baseline=json.loads((V/'baseline/source-hashes.json').read_text())
target=HW/'popcalc.kicad_pcb'
assert sha(target)==baseline['hardware\\popcalc.kicad_pcb'],'Canonical main changed since audit; review before acceptance'
shutil.copy2(candidate,target)
(V/'acceptance.json').write_text(json.dumps({'canonical':'hardware/popcalc.kicad_pcb','sha256':sha(target),
    'before_sha256':baseline['hardware\\popcalc.kicad_pcb'],'classification':'DESIGN IN PROGRESS',
    'caveat':'Local placed-pad connectivity only; absent power/interface/connector components still block complete circuits.'},indent=2)+'\n')
print('Accepted reviewed support milestone into existing main PCB; other boards/schematics untouched')
