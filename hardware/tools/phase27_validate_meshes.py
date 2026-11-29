"""Check Fusion exports in millimetres, topology, orientation and source bounds."""
from pathlib import Path
import collections
import hashlib
import json
import math
import struct

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware/mechanical/fusion360/Phase27Prototype'


def validate(item):
    path = ROOT / item['stl']
    data = path.read_bytes()
    count = struct.unpack_from('<I', data, 80)[0]
    assert len(data) == 84 + count * 50 and count > 0, path
    points, edges, signed_volume6 = [], collections.Counter(), 0.0
    for i in range(count):
        f = struct.unpack_from('<12fH', data, 84+i*50)
        tri = [tuple(f[3:6]), tuple(f[6:9]), tuple(f[9:12])]
        points.extend(tri)
        for a, b in zip(tri, tri[1:] + tri[:1]):
            edges[tuple(sorted((a, b)))] += 1
        a, b, c = tri
        signed_volume6 += (a[0]*(b[1]*c[2]-b[2]*c[1]) +
                           a[1]*(b[2]*c[0]-b[0]*c[2]) +
                           a[2]*(b[0]*c[1]-b[1]*c[0]))
    assert all(math.isfinite(x) for p in points for x in p), path
    bad = sum(n != 2 for n in edges.values())
    assert bad == 0, (str(path), 'nonmanifold edges', bad)
    assert signed_volume6 > 0, (str(path), 'nonpositive oriented volume')
    bounds = [min(p[i] for p in points) for i in range(3)] + [
        max(p[i] for p in points) for i in range(3)]
    delta = max(abs(a-b) for a, b in zip(bounds, item['component_bounds_mm']))
    assert delta < .05, (str(path), 'dimension mismatch', delta)
    return {'stl': item['stl'], 'sha256': hashlib.sha256(data).hexdigest(),
            'triangles': count, 'nonmanifold_edges': bad, 'bounds_mm': bounds,
            'max_bounds_difference_mm': delta, 'oriented_volume_mm3': signed_volume6/6}


def main():
    exports = json.loads((OUT/'reports/current-exports.json').read_text())
    coupons = json.loads((OUT/'reports/fit-coupons.json').read_text())
    results = [validate(item) for item in exports['parts'] + coupons['parts']]
    report = {'result': 'PASS', 'meshes': results, 'physical_testing': False,
              'manufacturing_release': False,
              'limitation': 'Closed oriented mesh and dimension checks do not establish strength, printability or fit.'}
    (OUT/'reports/mesh-validation.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print(json.dumps({'mesh_count': len(results), 'result': 'PASS'}))


if __name__ == '__main__':
    main()
