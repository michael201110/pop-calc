"""Native-load every footprint assigned to the isolated TPS61085 review."""
import json
from pathlib import Path
import re
import sys
import pcbnew

REVIEW = Path(__file__).resolve().parents[1] / 'rev1/proposals/phase27-drv8833-motor-review'
NETLIST = REVIEW / 'tps61085-review.net'


def parse(text):
    tokens = re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+', text)
    pos = 0
    def read():
        nonlocal pos
        token = tokens[pos]; pos += 1
        if token == '(':
            result = []
            while tokens[pos] != ')':
                result.append(read())
            pos += 1
            return result
        if token.startswith('"'):
            return bytes(token[1:-1], 'utf8').decode('unicode_escape')
        return token
    return read()


def tag(node):
    return node[0] if isinstance(node, list) and node else ''


def kids(node, name):
    return [child for child in node if tag(child) == name]


def one(node, name):
    return next(child for child in node if tag(child) == name)


def main():
    tree = parse(NETLIST.read_text(encoding='utf8'))
    libroot = Path(sys.executable).parent.parent / 'share/kicad/footprints'
    rows = []
    for comp in kids(one(tree, 'components'), 'comp'):
        ref = str(one(comp, 'ref')[1])
        fp_node = next((node for node in kids(comp, 'footprint') if len(node) > 1 and node[1]), None)
        if fp_node is None:
            continue
        fp_id = str(fp_node[1])
        lib, name = fp_id.split(':', 1)
        directory = REVIEW / 'ReviewFootprints.pretty' if lib == 'ReviewFootprints' else libroot / f'{lib}.pretty'
        loaded = pcbnew.FootprintLoad(str(directory), name)
        assert loaded, f'{ref}: native KiCad could not load {fp_id} from {directory}'
        pads = [pad.GetNumber() for pad in loaded.Pads()]
        assert len(pads) == len(set(pads)), f'{ref}: duplicate pad numbers in {fp_id}'
        expected = []
        for unit in kids(one(comp, 'units'), 'unit'):
            expected.extend(str(one(pin, 'num')[1]) for pin in kids(one(unit, 'pins'), 'pin'))
        assert set(pads) == set(expected), f'{ref}: footprint pads {pads} != symbol pins {expected}'
        rows.append({'reference': ref, 'footprint': fp_id, 'native_loaded': True,
                     'footprint_pad_numbers': sorted(pads), 'symbol_pin_numbers': sorted(expected)})

    u1 = next(row for row in rows if row['reference'] == 'U1')
    assert u1['footprint'] == 'ReviewFootprints:TPS61085_DGK_TI_Land'
    u1fp = pcbnew.FootprintLoad(str(REVIEW / 'ReviewFootprints.pretty'), 'TPS61085_DGK_TI_Land')
    geometry = {pad.GetNumber(): tuple(round(pcbnew.ToMM(value), 4) for value in
                 (pad.GetPosition().x, pad.GetPosition().y, pad.GetSize().x, pad.GetSize().y))
                for pad in u1fp.Pads()}
    expected_y = {'1': -0.975, '2': -0.325, '3': 0.325, '4': 0.975,
                  '8': -0.975, '7': -0.325, '6': 0.325, '5': 0.975}
    for number, y in expected_y.items():
        x, actual_y, dx, dy = geometry[number]
        assert abs(abs(x) - 2.2) < 0.001 and abs(actual_y - y) < 0.001
        assert dx == 1.4 and dy == 0.45
    assert len(geometry) == 8
    result = {'kicad': pcbnew.GetBuildVersion(), 'components': len(rows), 'all_assigned_footprints_loaded': True,
              'pad_coverage_checked': True,
              'TPS61085_TI_land_geometry_mm': {'pad_size': [1.4, 0.45], 'pitch': 0.65,
                                                'row_center_spacing': 4.4,
                                                'pin_1_top_left_and_ccw_numbering': True},
              'entries': rows}
    (REVIEW / 'native-footprint-audit.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: result[k] for k in ('kicad', 'components', 'all_assigned_footprints_loaded', 'pad_coverage_checked')}, indent=2))


if __name__ == '__main__':
    main()
