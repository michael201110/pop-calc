from __future__ import annotations
import sys
from pathlib import Path
import sexpdata

expected = {
    "1": "/GND", "2": "/CSI_DATAN0", "3": "/CSI_DATAP0", "4": "/GND",
    "5": "/CSI_DATAN1", "6": "/CSI_DATAP1", "7": "/GND", "8": "/CSI_CLKN",
    "9": "/CSI_CLKP", "10": "/GND", "11": "/CAM_MODULE_ENABLE_REVIEW",
    "13": "/CTRL_SCL", "14": "/CTRL_SDA", "15": "/CAM_3V3",
}
if len(sys.argv) != 2:
    raise SystemExit("usage: python sc0023_netlist_test.py <KiCad-netlist>")
root = sexpdata.load(open(Path(sys.argv[1]), encoding="utf-8"))
components = next(x for x in root if isinstance(x, list) and str(x[0]) == "components")
j1 = [x for x in components if isinstance(x, list) and str(x[0]) == "comp"
      and any(isinstance(p, list) and str(p[0]) == "ref" and p[1] == "J1" for p in x)]
assert len(j1) == 1
fp = next(p[1] for p in j1[0] if isinstance(p, list) and str(p[0]) == "footprint")
assert fp == 'Connector_popcalc_review:Amphenol_SFW15R_1x15_P1.00mm_Horizontal', fp
nets = next(x for x in root if isinstance(x, list) and str(x[0]) == "nets")
seen: dict[str, str] = {}
for net in nets:
    if not isinstance(net, list) or str(net[0]) != "net":
        continue
    name = next(x[1] for x in net if isinstance(x, list) and str(x[0]) == "name")
    for node in net:
        if isinstance(node, list) and str(node[0]) == "node":
            ref = next(x[1] for x in node if isinstance(x, list) and str(x[0]) == "ref")
            pin = next(x[1] for x in node if isinstance(x, list) and str(x[0]) == "pin")
            assert ref == "J1", f"unexpected component in connector-only net: {ref}"
            assert pin not in seen, f"J1 pin {pin} appears on multiple nets"
            seen[pin] = name
assert set(seen) == set(str(x) for x in range(1, 16)), f"connector pins found: {sorted(seen)}"
for pin, net_name in expected.items():
    assert seen[pin] == net_name, f"pin {pin}: expected {net_name}, got {seen[pin]}"
assert seen["12"].startswith("unconnected-(J1-"), f"pin 12 must remain NC, got {seen['12']}"
print("PASS: KiCad netlist maps pins 1-15 exactly; CSI polarity, grounds, ENABLE review, I2C, switched 3V3 and pin-12 NC verified")
