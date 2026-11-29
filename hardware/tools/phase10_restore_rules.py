"""Run AFTER board generator exits: preserve project settings and enable audit rules.

KiCad's new BOARD/SaveBoard path writes default project settings. Restore the
archived reviewed profiles, then explicitly keep all audit checks enabled.
"""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import json
HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase10';archive=V/'baseline'
files=[HW/'popcalc.kicad_pro']+list((HW/'pcb').glob('*.kicad_pro'))
out=[]
for path in files:
    saved=archive/path.relative_to(HW)
    data=json.loads(saved.read_text())
    rules=data['board']['design_settings'];assert not rules['drc_exclusions']
    for k,value in rules['rule_severities'].items():
        if value=='ignore':rules['rule_severities'][k]='warning'
    path.write_text(json.dumps(data,indent=2)+'\n');out.append(str(path.relative_to(HW)))
(V/'rules-audit.json').write_text(json.dumps({'restored_reviewed_project_profiles':out,'ignored_checks':0,'exclusions':[]},indent=2)+'\n')
print('Reviewed settings restored after native generation; no ignored DRC categories')
