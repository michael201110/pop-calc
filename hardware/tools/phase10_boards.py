"""Safe switch-placement synchronization; no production routing or missing lands."""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import json,shutil
import phase7_boards as boards
HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase10';V.mkdir(exist_ok=True)
archive=V/'baseline'
if not archive.exists():
    archive.mkdir()
    for path in HW.rglob('*'):
        if path.suffix in ['.kicad_sch','.kicad_pcb','.kicad_pro','.kicad_mod','.kicad_dru'] and 'validation' not in path.parts:
            dest=archive/path.relative_to(HW);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
(HW/'pcb/fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "popcalc")(type "KiCad")(uri "${KIPRJMOD}/../libraries/footprints/popcalc.pretty")(options "")(descr "Project-local manufacturer-derived lands")))\n')
boards.V=V;boards.C=json.loads((HW/'validation/phase8/connectivity.json').read_text());boards.main(include_switches=True,route_switch_ties=True)
data=json.loads((V/'native-board-manifest.json').read_text(encoding='utf8'))
assert sum(len(x['footprints']) for x in data['boards'].values())==104
assert len(data['unplaced_references'])==84
print('Rev A conditional placement:104 refs;84 unplaced;98 paired-terminal links only (294 segments)')
