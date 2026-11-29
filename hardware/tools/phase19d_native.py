"""Disposable native clearance negative control; never edits the project PCB."""
from pathlib import Path
import pcbnew as p

H = Path(__file__).resolve().parents[1]
V = H / 'validation/phase19d'
b = p.LoadBoard(str(V / 'rnm-local-review.kicad_pcb'))
other = p.FOOTPRINT(next(iter(b.GetFootprints())))
other.SetReference('U_OTHER')
other.Move(p.VECTOR2I(p.FromMM(10), 0))
b.Add(other)
new_nets = {}
for pad in other.Pads():
    name = 'NEG_' + pad.GetNetname()
    if name not in new_nets:
        net = p.NETINFO_ITEM(b, name)
        b.Add(net)
        new_nets[name] = net
    pad.SetNet(new_nets[name])
p.SaveBoard(str(V / 'rnm-negative-control.kicad_pcb'), b)
for ext in ['.kicad_pro', '.kicad_dru']:
    (V / ('rnm-negative-control' + ext)).write_bytes((V / ('rnm-local-review' + ext)).read_bytes())
print('Created isolated second footprint. U_OTHER must retain its two clearance errors.')
