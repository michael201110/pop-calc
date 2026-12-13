"""Generate millimetre STL fit gauges; no production enclosure geometry.

These are inert size/curvature references for a physical fit check, not a
battery substitute or evidence that a particular flex is rated for motion.
No third-party packages needed. Usage: python generate_fit_gauges.py OUTDIR
"""
from pathlib import Path
from collections import Counter
import argparse
import json
import math
import struct


def prism(profile, height):
    """Closed triangular surface of a convex counter-clockwise XY profile."""
    lo = [(x, y, 0.0) for x, y in profile]
    hi = [(x, y, height) for x, y in profile]
    tris = []
    for i in range(1, len(lo) - 1):
        tris.extend([(lo[0], lo[i + 1], lo[i]), (hi[0], hi[i], hi[i + 1])])
    for i in range(len(lo)):
        j = (i + 1) % len(lo)
        tris.extend([(lo[i], lo[j], hi[j]), (lo[i], hi[j], hi[i])])
    return tris


def battery(depth):
    # Drawing max plan dimensions; square corners intentionally conservative.
    return prism([(0., 0.), (63.5, 0.), (63.5, 81.), (0., 81.)], depth)


def mandrel(radius):
    # 12-mm straight handle/foot behind a semicircular wrap surface. The
    # cylinder axis prints vertically so there is no unsupported roll surface.
    # The design measures the mandrel's contact surface radius, not the cable
    # neutral axis. 12-mm height is wider than the proposed 8.5-mm bend span.
    points = [(-12., -radius)]
    points.extend((radius * math.cos(-math.pi / 2 + math.pi * i / 96),
                   radius * math.sin(-math.pi / 2 + math.pi * i / 96)) for i in range(97))
    points.append((-12., radius))
    return prism(points, 12.)


def capsule_seat(width, height, extra=0.0):
    """Test ring with the 0.51 mm sleeve and 0.49 mm collar seat steps.

    The key dimensions are plan dimensions, not switch-stem dimensions.
    Both circular end arcs and straight edges are sampled identically.
    """
    half = (width - height) / 2
    if half <= 0:
        raise ValueError('Use a horizontal capsule with positive centre spacing')

    def contour(radius, z):
        return [(cx + radius * math.cos(first + math.pi * i / 48),
                 radius * math.sin(first + math.pi * i / 48), z)
                for cx, first in ((half, -math.pi / 2), (-half, math.pi / 2))
                for i in range(49)]

    def wall(lo, hi, inwards=False):
        tris = []
        for i in range(len(lo)):
            j = (i + 1) % len(lo)
            tris.extend([(lo[i], lo[j], hi[j]), (lo[i], hi[j], hi[i])])
        return [tuple(reversed(t)) for t in tris] if inwards else tris

    def annulus(outer, inner, upwards=True):
        tris = []
        for i in range(len(outer)):
            j = (i + 1) % len(outer)
            tris.extend([(outer[i], outer[j], inner[j]), (outer[i], inner[j], inner[i])])
        return tris if upwards else [tuple(reversed(t)) for t in tris]

    lower = height / 2 + 0.49 + extra
    upper = height / 2 + 0.68 + extra
    outer = upper + 2.2
    ol, oh = contour(outer, 0.), contour(outer, 1.)
    il, im = contour(lower, 0.), contour(lower, 0.51)
    jm, jh = contour(upper, 0.51), contour(upper, 1.)
    return (wall(ol, oh) + wall(il, im, True) + wall(jm, jh, True)
            + annulus(ol, il, False) + annulus(jm, im) + annulus(oh, jh))


def write_stl(path, triangles):
    # Remove negative XY coordinates; orientation and dimensions are unchanged.
    offsets = [min(p[i] for t in triangles for p in t) for i in range(3)]
    triangles = [tuple(tuple(p[i] - offsets[i] for i in range(3)) for p in t) for t in triangles]
    edges = Counter()
    with path.open('wb') as f:
        f.write(b'pop!calc inert mechanical fit gauge | millimetres'.ljust(80, b' '))
        f.write(struct.pack('<I', len(triangles)))
        for tri in triangles:
            a, b, c = tri
            u = [b[i] - a[i] for i in range(3)]
            v = [c[i] - a[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            mag = math.sqrt(sum(x * x for x in n))
            if mag < 1e-10:
                raise ValueError('Degenerate triangle')
            f.write(struct.pack('<12fH', *(x / mag for x in n), *a, *b, *c, 0))
            q = [tuple(round(x * 10000) for x in p) for p in tri]
            for p0, p1 in zip(q, q[1:] + q[:1]):
                edges[tuple(sorted((p0, p1)))] += 1
    bad = [count for count in edges.values() if count != 2]
    if bad:
        raise ValueError(f'{path}: mesh has {len(bad)} non-manifold or exposed edges')
    return {'triangles': len(triangles), 'edge_counts_valid': True,
            'size_mm': [round(max(p[i] for t in triangles for p in t), 5) for i in range(3)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    report = {}
    for depth in (3.1, 3.6):
        file = f'battery-dummy-{depth:.1f}mm.stl'
        report[file] = write_stl(out / file, battery(depth))
    for radius in (1.94, 1.99, 3.0, 5.0, 10.0):
        file = f'flex-mandrel-inner-R{radius:.2f}mm.stl'
        report[file] = write_stl(out / file, mandrel(radius))
    for name, width, height in (('function', 10.8, 7.02), ('numeric', 12.8, 8.32)):
        for extra in (0., 0.10):
            file = f'capsule-seat-{name}-extra-{extra:.2f}mm.stl'
            report[file] = write_stl(out / file, capsule_seat(width, height, extra))
    (out / 'mesh-checks.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
