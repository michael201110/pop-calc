"""Enable KiCad's normally ignored checks for the engineering audit."""
from pathlib import Path
import copy,json
HW=Path(__file__).resolve().parents[1];path=HW/'popcalc.kicad_pro'
d=json.loads(path.read_text());rules=d['board']['design_settings']
changed=[]
for name,value in rules['rule_severities'].items():
    if value=='ignore':rules['rule_severities'][name]='warning';changed.append(name)
assert not rules['drc_exclusions']
path.write_text(json.dumps(d,indent=2)+'\n')
for name in ['keyboard','usb','service']:
    c={'board':copy.deepcopy(d['board']),'net_settings':copy.deepcopy(d['net_settings']),'meta':{'filename':f'popcalc-{name}.kicad_pro','version':3}}
    (HW/f'pcb/popcalc-{name}.kicad_pro').write_text(json.dumps(c,indent=2)+'\n')
(HW/'validation/phase7/rules-audit.json').write_text(json.dumps({'previously_default_ignored_now_warning':changed,'drc_exclusions':rules['drc_exclusions'],'no_remaining_ignored_severities':all(x!='ignore' for x in rules['rule_severities'].values())},indent=2)+'\n')
print('Enabled checks:',changed)
