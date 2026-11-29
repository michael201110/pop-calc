"""Read-only connector land/DRC diagnosis; never changes pads or design rules."""
import hashlib
import json
import math
from pathlib import Path
import sexpdata as sx

ROOT = Path(__file__).resolve().parents[2]
OUT = Path('D:/popcalc-offload/phase27-quilter-sync')
PDF = Path('D:/popcalc-offload/releases/popcalc-rev1-prototype/testing/usb-review/usb4105-manufacturer-drawing.pdf')
LAND = Path.home() / 'AppData/Local/Programs/KiCad/10.0/share/kicad/footprints/Connector_USB.pretty/USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal.kicad_mod'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tag(x):
    return str(x[0]) if isinstance(x, list) and x else ''


def one(x, name):
    return next(y for y in x if tag(y) == name)


def circle_to_roundrect(hole_xy, hole_radius, pad_xy, pad_size, corner_radius):
    """Exact nominal XY edge distance via the roundrect's inset rectangle."""
    assert 0 <= corner_radius <= min(pad_size) / 2
    dx = max(abs(hole_xy[0] - pad_xy[0]) - (pad_size[0] / 2 - corner_radius), 0)
    dy = max(abs(hole_xy[1] - pad_xy[1]) - (pad_size[1] / 2 - corner_radius), 0)
    return math.hypot(dx, dy) - corner_radius - hole_radius


def main():
    receipt = json.loads((OUT / 'drc-verification.json').read_text())
    assert all(sha(Path(p)) == h for p, h in receipt['inputs_sha256'].items())
    assert sha(OUT / 'review-drc.json') == receipt['report_sha256']
    assert sha(LAND) == '012da5bac71f8e9d4f59d0f7041c3cd8e1e5af3a3d297354b974f61ab24e8691'
    protected = json.loads((OUT / 'input-plan.json').read_text())['protected_sources']
    assert all(sha(ROOT / p) == h for p, h in protected.items())
    tree = sx.loads(LAND.read_text())
    pads = [p for p in tree if tag(p) == 'pad']
    locators = [p for p in pads if str(p[2]) == 'np_thru_hole']
    assert len(locators) == 2
    outer = [p for p in pads if p[1] in ['A1', 'B12', 'A12', 'B1']]
    assert len(outer) == 4
    measurements = []
    for p in outer:
        xy = list(map(float, one(p, 'at')[1:3]))
        size = list(map(float, one(p, 'size')[1:3]))
        assert size == [.6, 1.15]
        assert xy == ([-3.2, -3.68] if p[1] in ['A1', 'B12'] else [3.2, -3.68])
        h = min(locators, key=lambda h: abs(float(one(h, 'at')[1]) - xy[0]))
        hxy = list(map(float, one(h, 'at')[1:3]))
        assert hxy == ([-2.89, -2.605] if xy[0] < 0 else [2.89, -2.605])
        assert float(one(h, 'drill')[1]) == .65
        ratio = float(one(p, 'roundrect_rratio')[1])
        assert ratio == .25
        radius = min(size) * ratio
        rounded = circle_to_roundrect(hxy, .325, xy, size, radius)
        rectangular = circle_to_roundrect(hxy, .325, xy, size, 0)
        assert abs(rounded - .19440271825) < 1e-8
        assert abs(rectangular - .1750999900019995) < 1e-12
        measurements.append(dict(pad=p[1], pad_xy_mm=xy, locator_xy_mm=hxy,
                                 pad_size_mm=size, hole_diameter_mm=.65,
                                 corner_radius_mm=radius, nominal_gap_mm=rounded,
                                 manufacturer_rectangle_nominal_gap_mm=rectangular))
    # Bind the diagnosis to the actual current native DRC, not a passing surrogate.
    actual = json.loads((OUT / 'review-drc.json').read_text())
    holes = [v for v in actual['violations'] if v['type'] == 'hole_clearance']
    assert len(holes) == 4
    assert all('0.1944 mm' in v['description'] and '0.2500 mm' in v['description'] for v in holes)
    assert all(any('of J1' in i['description'] for i in v['items']) for v in holes)
    result = dict(status='MANUFACTURER-DERIVED LAND CONFLICTS WITH CURRENT HOLE-CLEARANCE RULE',
                  manufacturer_url='https://gct.co/files/drawings/usb4105.pdf',
                  drawing_revision='B4 18 December 2023, component-side recommended PCB layout',
                  drawing_sha256=sha(PDF), footprint_sha256=sha(LAND),
                  review_sha256=receipt['inputs_sha256'][str(OUT / 'popcalc-source-reconciled-INCOMPLETE-REVIEW.kicad_pcb')],
                  drc_report_sha256=sha(OUT / 'review-drc.json'), measurements=measurements,
                  distinct_physical_hole_regions=2, current_rule_mm=.25,
                  interpretation='Four errors are paired same-net logical pad aliases at two physical solder lands/locator regions; not four separate holes.',
                  geometry_origin='Dimensions visually checked against cached GCT drawing; rounded corners are the stock KiCad implementation.',
                  manufacturer_layout_tolerance_mm=.05,
                  tolerance_warning='Nominal calculations only. Drawing tolerance is not a fabricator drill-position/copper-registration guarantee.',
                  required_decision='Fabricator must review the exact land, NPTH drill and registration process; owner approval required before a narrowly scoped exception. Do not infer approval from connector selection.',
                  not_a_fix=['Moving or flipping J1 cannot change internal land clearance.',
                             'Do not shrink locator holes, signal lands or relax global rules to hide the errors.',
                             'Do not treat the nominal 0.1944mm as a qualified fabrication minimum.',
                             'TPS63070 copper-to-copper clearance is a separate process requirement.'],
                  source_modified=False, exception_applied=False, physical_tested=False)
    assert all(sha(ROOT / p) == h for p, h in protected.items())
    (OUT / 'usb-hole-clearance.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
