"""Refresh isolated expanded-ERC copies; never change production settings."""
from pathlib import Path
import json, shutil
H=Path(__file__).resolve().parents[1];V=H/'validation/storage-revision'
for stage,source in [('before',V/'before/hardware'),('after',H)]:
    dest=V/('expanded-'+stage);dest.mkdir(exist_ok=True)
    for name in ['popcalc.kicad_sch','popcalc.kicad_pro','sym-lib-table','fp-lib-table']:
        src=source/name
        if not src.exists():src=H/name
        shutil.copy2(src,dest/name)
    shutil.copytree(source/'schematics',dest/'schematics',dirs_exist_ok=True)
    shutil.copytree(H/'libraries',dest/'libraries',dirs_exist_ok=True)
    path=dest/'popcalc.kicad_pro';data=json.loads(path.read_text())
    for key,value in data['erc']['rule_severities'].items():
        if value=='ignore' and key!='simulation_model_issue':data['erc']['rule_severities'][key]='warning'
    path.write_text(json.dumps(data,indent=2)+'\n')
print('Expanded ERC copies refreshed; production severities unchanged.')
