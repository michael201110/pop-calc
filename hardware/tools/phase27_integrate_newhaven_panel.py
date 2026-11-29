"""Integrate the owner-selected Newhaven panel pin interfaces into production.

This changes only the production display schematic and the two BOM records for
its connectors. It deliberately does not assign TFT/touch supplies, a backlight
driver, or touch I2C host nets. Those circuits require their own reviewed
electrical decisions. The PCB is neither opened nor changed.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase27_sch_common import H, ROOT, std_symbol, tag, one, kids
from phase27_complete_endpoints import Builder, SHEET_UUIDS


DISPLAY = H / 'schematics/display.kicad_sch'
BACKUP_DIR = H / '.history/phase27-newhaven-interface'
V_DIR = H / 'validation/phase27-newhaven-interface'
PROJECT = H / 'popcalc.kicad_pcb'


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def props(symbol):
    return {str(p[1]): str(p[2]) for p in kids(symbol, 'property')}


def remap_old_connector_objects(builder):
    """Remove only J61's old 20-pin instance and the wires directly on it."""
    remove = set()
    pin_ys = {round(77.47 + 2.54 * i, 2) for i in range(20)}
    pin_ys.add(130.81)  # old mounting-pin stub/no-connect
    for obj in builder.tree:
        kind = tag(obj)
        if kind == 'symbol' and props(obj).get('Reference') == 'J61':
            remove.add(id(obj))
        elif kind == 'wire':
            pts = one(obj, 'pts')
            if pts is None:
                continue
            xy = [p[1:] for p in kids(pts, 'xy')]
            if len(xy) == 2 and all(round(float(p[1]), 2) in pin_ys for p in xy):
                xs = {round(float(p[0]), 2) for p in xy}
                if xs == {129.54, 134.62}:
                    remove.add(id(obj))
        elif kind == 'label':
            at = one(obj, 'at')
            if at and round(float(at[1]), 2) == 129.54 and round(float(at[2]), 2) in pin_ys:
                remove.add(id(obj))
        elif kind == 'no_connect':
            at = one(obj, 'at')
            if at and (round(float(at[1]), 2), round(float(at[2]), 2)) == (139.7, 130.81):
                remove.add(id(obj))
    builder.tree[:] = [obj for obj in builder.tree if id(obj) not in remove]

    # Retire the old HOTHMI-only net names without changing the panel power
    # source. TFT VDD remains deliberately pending until its rail is designed.
    for obj in builder.tree:
        if tag(obj) != 'label':
            continue
        if obj[1] in ('LCD_VCI_PENDING', 'LCD_IOVCC_PENDING'):
            obj[1] = 'LCD_TFT_VDD_PENDING'
        elif obj[1] == 'LCD_RESX_PENDING':
            obj[1] = 'LCD_RESET_N'

    # Replace the old candidate-specific notes with exact Newhaven status.
    replacements = {
        (165.1, 83.82): (
            'OWNER-SELECTED Newhaven NHD-3.5-640480EF-MSXP-CTP, Rev 4.\n'
            '640 x 480 landscape; TFT uses MIPI DSI; touch uses FT5426G I2C.\n'
            'Manufacturer datasheet pin map is used below; physical FPC mating still needs a sample check.'),
        (25.4, 25.4): (
            'PARTIAL PANEL INTEGRATION — DO NOT POWER.\n'
            'The verified TFT data/ground mapping and 2-lane mode straps are shown.\n'
            'TFT/touch rails, backlight driver, touch host bus and power sequencing remain open.'),
        (90.0, 38.0): (
            'Newhaven CTP connector J62 follows the Rev 4 pin order.\n'
            'Touch supply, I2C, interrupt and reset nets remain pending; no unverified GPIO is assigned.'),
        (78.74, 259.08): (
            'C51-C53 are provisional local bypass positions only; their presence does not qualify a rail.\n'
            'Verify required capacitance, effective value and placement against the final supply design.'),
        (220.98, 245.11): (
            'LCD_RESET_N is pulled up to the pending TFT VDD rail; configure the host as open-drain/release only.\n'
            'The RC values and Newhaven reset/power sequence require confirmation before release.'),
    }
    for obj in builder.tree:
        if tag(obj) != 'text':
            continue
        at = one(obj, 'at')
        if not at:
            continue
        key = (round(float(at[1]), 2), round(float(at[2]), 2))
        if key in replacements:
            obj[1] = replacements[key]


def add_connector(builder, ref, lib, value, footprint, mpn, datasheet, at, nets):
    pins = [str(i) for i in range(1, len(nets) + 1)]
    sym = builder.add(lib, ref, value, footprint, at, pins, field_x=at[0] - 2.54)
    # Preserve exact manufacturer metadata in hidden schematic properties.
    from phase27_sch_common import desc_prop
    for prop in kids(sym, 'property'):
        if str(prop[1]) == 'Datasheet':
            prop[2] = datasheet
            break
    sym.append(desc_prop('MPN', mpn, at[0], at[1]))
    for i, net in enumerate(nets, 1):
        if net is None:
            builder.nc(lib, at, 0, str(i), f'{ref}/nc{i}')
        else:
            builder.stub(lib, at, 0, str(i), net, f'{ref}/p{i}')


def update_bom_line(path: Path, connector_rows: dict[str, list[str]]):
    raw = path.read_bytes()
    text = raw.decode('utf-8-sig')
    newline = '\r\n' if '\r\n' in text else '\n'
    lines = text.splitlines()
    out = []
    seen = set()
    for line in lines:
        if not line:
            out.append(line)
            continue
        row = next(csv.reader([line]))
        ref = row[0] if row else ''
        if ref in connector_rows:
            buf = io.StringIO()
            csv.writer(buf, lineterminator='').writerow(connector_rows[ref])
            out.append(buf.getvalue())
            seen.add(ref)
        else:
            out.append(line)
    # Insert J62 adjacent to J61, preserving all unrelated source lines.
    if 'J62' not in seen:
        j61_index = next(i for i, line in enumerate(out) if line.startswith('J61,'))
        row = connector_rows['J62']
        buf = io.StringIO()
        csv.writer(buf, lineterminator='').writerow(row)
        out.insert(j61_index + 1, buf.getvalue())
    path.write_bytes((newline.join(out) + newline).encode('utf-8'))


def main():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    V_DIR.mkdir(parents=True, exist_ok=True)
    if not DISPLAY.exists():
        raise FileNotFoundError(DISPLAY)
    initial = sha(DISPLAY)
    pcb_before = sha(PROJECT)
    backup = BACKUP_DIR / f'display.before-newhaven-{datetime.now():%Y%m%d-%H%M%S}.kicad_sch'
    shutil.copy2(DISPLAY, backup)

    builder = Builder('display', DISPLAY, SHEET_UUIDS['display'])
    if any(tag(s) == 'symbol' and props(s).get('Reference') == 'J62' for s in builder.tree):
        raise RuntimeError('J62 already exists; refusing to duplicate connector')
    remap_old_connector_objects(builder)
    builder.embed([
        std_symbol('Connector_Generic:Conn_01x40'),
        std_symbol('Connector_Generic:Conn_01x06'),
    ])

    # Hirose FH12-40S-0.5SH(55), exact 40-position, 0.5mm, bottom-contact
    # receptacle. Manufacturer datasheet specifies 0.30mm flex thickness.
    tft = [
        'LCD_LED_K_PENDING', 'LCD_LED_A_PENDING', None, 'GND',
        'LCD_TFT_VDD_PENDING', None, None, None, None, None,
        None, 'GND', 'DSI_DATAP0', 'DSI_DATAN0', 'GND',
        'DSI_DATAP1', 'DSI_DATAN1', 'GND', 'DSI_CLKP', 'DSI_CLKN',
        'GND', 'GND', 'GND', 'GND', 'GND', 'GND', 'GND', None,
        'LCD_RESET_N', None, None, 'GND', 'LCD_TFT_VDD_PENDING',
        'GND', 'GND', None, None, None, None, None,
    ]
    assert len(tft) == 40
    add_connector(
        builder, 'J61', 'Connector_Generic:Conn_01x40',
        'Newhaven TFT FPC 40P 0.5mm — MIPI DSI',
        'Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal',
        'FH12-40S-0.5SH(55)',
        'https://www.hirose.com/en/product/p/CL0586-0527-7-55',
        (180.34, 139.70), tft)

    # Newhaven Rev 4 explicitly recommends Molex 52271-0679. Its footprint is
    # intentionally left blank until the manufacturer-drawing land is generated
    # and audited; do not borrow a merely similar 1mm FPC footprint.
    touch = ['TOUCH_VDD_PENDING', 'GND', 'TOUCH_SCL_PENDING',
             'TOUCH_SDA_PENDING', 'TOUCH_INT_PENDING', 'TOUCH_RESET_PENDING']
    add_connector(
        builder, 'J62', 'Connector_Generic:Conn_01x06',
        'Newhaven CTP FPC 6P 1.0mm — FT5426G', '',
        '52271-0679',
        'https://www.molex.com/en-us/products/part-detail/522710679',
        (342.90, 190.50), touch)

    # Record the documented two-data-lane straps and the fact that the supply
    # and host-side control circuits are intentionally unfinished.
    builder.replace_note((165.1, 83.82),
                         'OWNER-SELECTED Newhaven NHD-3.5-640480EF-MSXP-CTP, Rev 4.\n'
                         '640 x 480 landscape; TFT MIPI DSI; FT5426G capacitive touch.\n'
                         'Pin map and mode straps below follow the manufacturer datasheet.')
    builder.note(
        'Rev 4 configuration: T_IM=0, IM1=1, IM0=0, LANSEL=0 selects straight MIPI lane order.\n'
        'For the P4 two-data-lane host, Newhaven requires D2/D3 pairs tied to VSS.\n'
        'Touch SCL/SDA/INT/RESET and both panel supplies remain pending; do not power yet.',
        (240.03, 91.44), 'newhaven-mode-and-open-items')

    connector_bom = {
        'J61': ['J61', '1', 'Newhaven TFT 40-position 0.5mm FPC connector, bottom contact',
                'FH12-40S-0.5SH(55)',
                'Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal',
                'DigiKey UK; one-unit order path, recheck inventory and price', 'Recheck at purchase',
                'Orderable; exact pitch, positions, bottom contact, 0.30mm FPC and dimensions in Hirose datasheet',
                'https://www.hirose.com/en/product/p/CL0586-0527-7-55',
                'Exact sourceable connector and library footprint selected for the approved panel. Verify tail contact-face/pin-1 orientation and physical seating on a Newhaven sample before PCB layout.',
                'None approved', 'main'],
        'J62': ['J62', '1', 'Newhaven capacitive-touch 6-position 1.0mm FPC connector',
                '52271-0679', '',
                'DigiKey UK; one-unit order path, recheck inventory and price', 'Recheck at purchase',
                'Newhaven-recommended exact Molex connector; official drawing and product page available',
                'https://www.molex.com/en-us/products/part-detail/522710679',
                'Exact connector part selected from Newhaven Rev 4 recommendation. Custom KiCad footprint must be generated and audited against Molex land-pattern drawing; confirm Newhaven tail orientation on a sample before PCB layout.',
                'None approved', 'main'],
    }
    for bom in (H / 'rev1/bom.csv', H / 'docs/prototype-bom.csv'):
        update_bom_line(bom, connector_bom)

    before_pcb = pcb_before
    builder.commit()
    # Re-parse via the shared helper and record exact scope checks.
    from phase27_sch_common import load
    final_tree = load(DISPLAY)
    refs = [props(s).get('Reference') for s in kids(final_tree, 'symbol')]
    assert refs.count('J61') == 1 and refs.count('J62') == 1
    assert sha(PROJECT) == before_pcb
    report = {
        'status': 'Newhaven panel connectors and documented pin mapping integrated in production schematic; power/touch host circuits pending',
        'previous_display_sha256': initial,
        'backup': str(backup.relative_to(ROOT)),
        'display_sha256': sha(DISPLAY),
        'bom_sha256': {str(p.relative_to(ROOT)): sha(p) for p in
                       (H / 'rev1/bom.csv', H / 'docs/prototype-bom.csv')},
        'pcb_sha256_before_after': before_pcb,
        'pcb_byte_for_byte_unchanged': True,
        'connectors': {
            'J61': {'mpn': 'FH12-40S-0.5SH(55)', 'footprint': 'Hirose 40P 0.5mm',
                    'status': 'Manufacturer source and library land assigned; sample orientation still required'},
            'J62': {'mpn': '52271-0679', 'footprint': None,
                    'status': 'Exact manufacturer-recommended connector; custom manufacturer-drawing land audit still required'},
        },
        'electrical_scope': 'Verified DSI data0/data1/clock, grounds, 2-lane D2/D3 VSS ties, MIPI mode straps, TFT reset label; rail/backlight/touch host nets pending',
        'physical_panel_tested': False,
    }
    (V_DIR / 'schematic-integration.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()

