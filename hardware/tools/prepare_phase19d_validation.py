"""Separate diagnostic ERC snapshots. No live project severity changes."""
from pathlib import Path
import json, shutil
H=Path(__file__).resolve().parents[1];V=H/'validation/phase19d'
for label,source in [('before',V/'before'),('final',H)]:
    dest=V/('expanded-'+label);dest.mkdir(exist_ok=True)
    files=[source/'popcalc.kicad_sch',source/'popcalc.kicad_pro',source/'fp-lib-table',source/'sym-lib-table',
           *list((source/'schematics').glob('*.kicad_sch')),*list((source/'libraries').rglob('*'))]
    for p in files:
        if p.is_file():
            target=dest/p.relative_to(source);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
    p=dest/'popcalc.kicad_pro';project=json.loads(p.read_text())
    for key in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']:
        project['erc']['rule_severities'][key]='warning'
    p.write_text(json.dumps(project,indent=2)+'\n')
print('Prepared baseline/final diagnostic-only copies; four ignored categories promoted to warnings.')
