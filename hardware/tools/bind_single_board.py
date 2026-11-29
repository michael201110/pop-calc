"""KiCad Python: fill missing schematic links; never move or route components."""
from pathlib import Path
import json
import pcbnew as p

HW=Path(__file__).resolve().parents[1];S=HW/'rev1/phase17/single-board'
bindings=json.loads((S/'schematic-bindings.json').read_text());board=p.LoadBoard(str(HW/'popcalc.kicad_pcb'));fixed=[]
for footprint in board.GetFootprints():
    ref=footprint.GetReference();old=footprint.GetPath().AsString();wanted=bindings[ref]
    if old and old!='/':assert old in wanted,(ref,old,wanted)
    else:
        path=p.KIID_PATH()
        for piece in wanted[0].strip('/').split('/'):path.push_back(p.KIID(piece))
        footprint.SetPath(path);fixed.append(ref)
if fixed:p.SaveBoard(str(HW/'popcalc.kicad_pcb'),board)
(S/'binding-validation.json').write_text(json.dumps({'linked_footprints':len(list(board.GetFootprints())),'fixed_this_run':fixed},indent=2)+'\n')
print('Schematic links checked:',len(list(board.GetFootprints())),'new fixes:',len(fixed))
