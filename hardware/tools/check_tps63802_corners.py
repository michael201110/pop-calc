#!/usr/bin/env python3
"""Conservative static divider/reference corner screen for isolated TPS63802 candidate."""

from itertools import product
from pathlib import Path
import re
import sys


def extrema(r1_nom=53_000, r2_nom=10_000, tolerance=0.001):
    result = []
    # Datasheet VFB PWM accuracy: 0.495..0.505 V. Divider tolerance ±0.1%.
    # Treat the maximum 100 nA FB bias as either polarity (conservative).
    for r1_scale, r2_scale, vfb, ibias in product(
        (1-tolerance, 1+tolerance), (1-tolerance, 1+tolerance), (0.495, 0.505), (-100e-9, 100e-9)
    ):
        r1 = r1_nom * r1_scale
        r2 = r2_nom * r2_scale
        result.append(vfb * (1 + r1 / r2) + ibias * r1)
    return min(result), max(result)


def from_netlist(path):
    import sexpdata
    def tag(node): return str(node[0]) if isinstance(node, list) and node else ''
    def one(node, key): return next(x for x in node if tag(x) == key)
    tree = sexpdata.loads(Path(path).read_text(encoding='utf8'))
    components = {str(one(c, 'ref')[1]): str(one(c, 'value')[1])
                  for c in one(tree, 'components')[1:] if tag(c) == 'comp'}
    def parse(ref):
        raw = components[ref]
        value = re.match(r'\s*([0-9.]+)\s*k\b', raw, re.I)
        tol = re.search(r'([0-9.]+)\s*%', raw)
        assert value and tol, (ref, raw)
        return float(value.group(1))*1000, float(tol.group(1))/100
    r1, tol1 = parse('R601'); r2, tol2 = parse('R602')
    assert abs(tol1-tol2) < 1e-12, (tol1,tol2)
    return r1,r2,tol1


if __name__ == "__main__":
    if len(sys.argv) > 1:
        r1,r2,tol=from_netlist(sys.argv[1])
    else:
        r1,r2,tol=53_000,10_000,.001
    lo, hi = extrema(r1,r2,tol)
    print(f"Exported divider: R1={r1:g} ohm, R2={r2:g} ohm, tolerance=±{tol*100:g}%")
    print(f"VOUT static tolerance screen: {lo:.6f}..{hi:.6f} V")
    print(f"Panel VCI window:             3.000000..3.300000 V")
    print(f"Static precision fits:        {lo >= 3.0 and hi <= 3.3}")
    print("Excluded: guaranteed load/line shift, transient, current capability, thermal, sequencing.")
