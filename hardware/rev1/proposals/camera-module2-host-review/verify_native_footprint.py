"""Check actual KiCad-loaded pad geometry against FCI JSA 95855 Rev AE."""
from pathlib import Path
import pcbnew

HERE = Path(__file__).resolve().parent
name = 'Amphenol_SFW15R_1x15_P1.00mm_Horizontal'
fp = pcbnew.FootprintLoad(str(HERE / 'Connector_popcalc_review.pretty'), name)
assert fp is not None, 'KiCad could not load connector footprint'
mm = pcbnew.ToMM
pads = list(fp.Pads())
assert len(pads) == 17
contacts = {p.GetNumber(): p for p in pads if p.GetNumber()}
assert set(contacts) == {str(i) for i in range(1, 16)}
for pin in range(1, 16):
    p = contacts[str(pin)]
    assert abs(mm(p.GetPosition().x) - (pin-8)) < 1e-6
    assert abs(mm(p.GetPosition().y)) < 1e-6
    assert abs(mm(p.GetSize().x) - .6) < 1e-6
    assert abs(mm(p.GetSize().y) - 2.0) < 1e-6
anchors = sorted((mm(p.GetPosition().x), mm(p.GetPosition().y),
                  mm(p.GetSize().x), mm(p.GetSize().y)) for p in pads if not p.GetNumber())
assert anchors == [(-8.0, 2.1, .7, 4.2), (8.0, 2.1, .7, 4.2)]
print('Native KiCad verified 15 numbered 0.6 x 2.0 mm lands and two 0.7 x 4.2 mm retention lands.')
