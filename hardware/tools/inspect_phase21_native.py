"""Read-only KiCad inspection; never saves the loaded board or footprint."""
from pathlib import Path
import json
import pcbnew as p

root = Path(__file__).resolve().parents[2]
out = root / 'hardware/validation/phase21'
b = p.LoadBoard(str(root / 'hardware/popcalc.kicad_pcb'))
box = b.GetBoardEdgesBoundingBox()
fp = p.FootprintLoad(str(root / 'hardware/libraries/footprints/popcalc.pretty'),
                     'Texas_RNM0015A_TPS63070_2.5x3mm')
assert fp
pads = {x.GetNumber(): x for x in fp.Pads()}
gaps = []
for first, second in [('9', '10'), ('10', '11')]:
    a, c = pads[first], pads[second]
    # These aligned horizontal roundrects overlap along their straight X edges.
    # Y-edge separation therefore gives their minimum copper distance exactly.
    gap = abs(a.GetPosition().y-c.GetPosition().y)-(a.GetSize().y+c.GetSize().y)/2
    gaps.append({'pads': [first, second], 'minimum_copper_gap_mm': p.ToMM(int(gap))})
keys = sorted(x.GetReference() for x in b.GetFootprints()
              if x.GetReference().startswith('SW') and x.GetReference()[2:].isdigit()
              and 1 <= int(x.GetReference()[2:]) <= 49)
data = dict(tool='KiCad pcbnew read-only; no SaveBoard/SaveFootprint',
            copper_layers=b.GetCopperLayerCount(), thickness_mm=p.ToMM(b.GetDesignSettings().GetBoardThickness()),
            outline_bbox_mm=[p.ToMM(box.GetX()), p.ToMM(box.GetY()),
                             p.ToMM(box.GetWidth()), p.ToMM(box.GetHeight())],
            footprints=len(list(b.GetFootprints())), tracks_and_vias=len(list(b.GetTracks())),
            zones=len(list(b.Zones())), physical_key_count=len(keys),
            u4_on_pcb=any(x.GetReference()=='U4' for x in b.GetFootprints()),
            rnm_library_pad_numbers=sorted(pads, key=int), rnm_library_gaps=gaps)
assert len(keys)==49 and len(pads)==15
(out/'native-inspection.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(data,indent=2))
