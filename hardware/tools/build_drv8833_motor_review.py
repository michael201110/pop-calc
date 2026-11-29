"""Build isolated DRV8833PWPR / Pololu #2357 schematic proposal and checks.

This writes only hardware/rev1/proposals/phase27-drv8833-motor-review/.
It is not a production design or a complete end-stop/safety implementation.
"""
from __future__ import annotations

import copy
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'hardware/tools'))
from kicad_native import Sheet, cache, children, library, one, q, sx

DEST = ROOT / 'hardware/rev1/proposals/phase27-drv8833-motor-review'
KPRO = Path.home() / 'Documents/GitHub/popcalc/hardware/popcalc.kicad_pro'


def local_drv8833():
    symbol = copy.deepcopy(library('Driver_Motor:DRV8833PW'))
    symbol[1] = 'Review:DRV8833PWP'
    for sub in children(symbol, 'symbol'):
        sub[1] = 'DRV8833PWP' + str(sub[1]).split('DRV8833PW', 1)[-1]
    unit = next(x for x in children(symbol, 'symbol') if str(x[1]).endswith('_1_1'))
    unit.append(sx.loads('(pin power_in line (at 0 -20.32 90) (length 5.08) (name "GND_EP" (effects (font (size 1.27 1.27)))) (number "17" (effects (font (size 1.27 1.27)))))'))
    cache['Review:DRV8833PWP'] = symbol


def make_schematic():
    local_drv8833()
    s = Sheet('drv8833-review', 'Isolated DRV8833PWPR motor driver review', 1)
    s.id = '39ea5279-3a4b-5fd7-a417-643b2d74977f'
    s.title = 'Isolated DRV8833PWPR and Pololu #2357 motor-driver review'

    u = s.symbol('Review:DRV8833PWP', 'U1', 'DRV8833PWPR', 99.06, 99.06,
                 footprint='Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm',
                 mpn='DRV8833PWPR')
    s.connect(u, {
        '1': 'NSLEEP_EXT', '2': 'MOTOR_A', '3': 'AISEN', '4': 'MOTOR_B',
        '5': None, '6': None, '7': None, '8': 'FAULT_N',
        '9': 'GND', '10': 'GND', '11': 'VCP', '12': 'VM', '13': 'GND',
        '14': 'VINT', '15': 'AIN2_EXT', '16': 'AIN1_EXT', '17': 'GND',
    })

    # Input power is a bench-only, externally current-limited 6 V rail.
    s.component('Connector_Generic:Conn_01x02', 'J1', 'EXT_REVIEW_6V_INPUT', 30.48, 33.02,
                {'1': 'VM', '2': 'GND'}, footprint='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical')
    s.component('Connector_Generic:Conn_01x02', 'J2', 'MOTOR_2357', 165.1, 76.2,
                {'1': 'MOTOR_A', '2': 'MOTOR_B'}, footprint='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical')
    s.component('Connector_Generic:Conn_01x06', 'J3', 'EXTERNAL_REVIEW_LOGIC', 30.48, 78.74,
                {'1': 'AIN1_EXT', '2': 'AIN2_EXT', '3': 'NSLEEP_EXT',
                 '4': 'FAULT_N', '5': 'LOGIC_3V3_EXT', '6': 'GND'},
                footprint='Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical')

    # Explicit sense limit, default-safe sleep, and open-drain fault pull-up.
    s.component('Device:R', 'R1', '100k NSLEEP pulldown', 53.34, 137.16,
                {'1': 'NSLEEP_EXT', '2': 'GND'}, footprint='Resistor_SMD:R_0603_1608Metric')
    s.component('Device:R', 'R2', '0R82 1% current sense', 68.58, 147.32,
                {'1': 'AISEN', '2': 'GND'}, footprint='Resistor_SMD:R_1206_3216Metric')
    s.component('Device:R', 'R3', '10k FAULT pullup', 53.34, 127.0,
                {'1': 'LOGIC_3V3_EXT', '2': 'FAULT_N'}, footprint='Resistor_SMD:R_0603_1608Metric')

    # TI local bypasses: VM-GND >=10uF; VCP-VM 10nF; VINT-GND 2.2uF.
    s.component('Device:C', 'C1', '10uF X7R >=10V local VM bypass', 130.81, 139.7,
                {'1': 'VM', '2': 'GND'}, footprint='Capacitor_SMD:C_0805_2012Metric')
    s.component('Device:C', 'C2', '10nF X7R >=16V charge-pump', 142.24, 149.86,
                {'1': 'VCP', '2': 'VM'}, footprint='Capacitor_SMD:C_0603_1608Metric')
    s.component('Device:C', 'C3', '2.2uF X7R >=6.3V VINT bypass', 130.81, 160.02,
                {'1': 'VINT', '2': 'GND'}, footprint='Capacitor_SMD:C_0805_2012Metric')
    s.component('Device:C', 'C4', '100uF >=10V input bulk (validate)', 43.18, 48.26,
                {'1': 'VM', '2': 'GND'}, footprint='Capacitor_THT:CP_Radial_D5.0mm_P2.00mm')

    # ERC source indicators are explicitly on externally supplied rails and VINT's
    # internal regulator output. These do not replace real supply qualification.
    # Keep flags clear of U1's pins and stubs: coincident flag wires can
    # electrically short the charge pump or sense pins in a native netlist.
    s.component('power:PWR_FLAG', 'FL1', 'External VM source flag', 210.82, 152.4, {'1': 'VM'})
    s.component('power:PWR_FLAG', 'FL2', 'VINT internal regulator source flag', 226.06, 152.4, {'1': 'VINT'})
    s.component('power:PWR_FLAG', 'FL3', 'External GND reference flag', 241.3, 152.4, {'1': 'GND'})

    # Every named external supply is visibly a boundary, not a chosen onboard rail.
    s.text('J1: EXTERNAL BENCH SUPPLY ONLY; 6V rail is not selected or battery-derived.', 20, 14, 1.1)
    s.text('Use current-limited bench supply. C4 is a review starting value; size from wiring, motor/braking and ripple tests.', 20, 19, 1.0)
    s.text('U1: TI DRV8833PWPR HTSSOP-16 + exposed pad (pin 17 added to native review symbol; tie pad to GND).', 20, 25, 1.0)
    s.text('R2 threshold: VTRIP 160..240mV; R=0.82ohm ±1% => 193..296mA full worst-case range.', 20, 31, 1.0)
    s.text('No GPIO assignment, endpoint circuit, safety gate, boost converter, or battery connection is included.', 20, 38, 1.0)
    s.text('NSLEEP external request defaults low by R1. Add firmware timeout + independent end-stop/hard-stop before motion.', 20, 44, 1.0)
    s.text('SLEEP = outputs Hi-Z (coast); motor back-EMF can return through bridge body diodes to VM. Do not treat nSLEEP as isolation.', 20, 48, 1.0)
    s.text('Bench qualification: scope VM/VOUT and motor current on start, stop, sleep, and externally spun motor; verify no rail rise or unintended motion.', 20, 54, 1.0)
    s.text('B bridge disabled: BIN1/BIN2 grounded; BISEN and BOUT1/BOUT2 NC.', 20, 51, 1.0)
    s.text('Not for fabrication or powered mechanism use; thermal/current/chopping and layout need review.', 20, 57, 1.0)

    # Fresh project path in the proposal directory; expose exact exported native pin/net assertions.
    s.name = 'drv8833-review'
    p = DEST / 'drv8833-review.kicad_sch'
    header = (f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{s.id}") '
              f'(paper "A3") (title_block (title {q(s.title)}) (date "2026-10-26") '
              '(rev "isolated review proposal; not for fabrication"))')
    embedded = '(lib_symbols ' + ''.join(sx.dumps(x) for x in s.libs.values()) + ')'
    p.write_text(header + embedded + '\n' + '\n'.join(s.objects) +
                 f' (sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n', encoding='utf8')

    # Register the isolated custom symbol so KiCad can resolve the PWP thermal pad.
    # Preserve sibling review symbols (currently TPS61088) in the shared Review
    # library: the boost and driver generators must be safe to run in either order.
    lib = copy.deepcopy(cache['Review:DRV8833PWP'])
    lib[1] = 'DRV8833PWP'
    symbol_path = DEST / 'drv8833-review.kicad_sym'
    if symbol_path.exists():
        existing_library = sx.loads(symbol_path.read_text(encoding='utf8'))
        sibling_symbols = [copy.deepcopy(symbol) for symbol in children(existing_library, 'symbol')
                           if str(symbol[1]) != 'DRV8833PWP']
    else:
        sibling_symbols = []
    combined_library = sx.loads('(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor"))')
    combined_library.append(lib)
    combined_library.extend(sibling_symbols)
    symbol_path.write_text(sx.dumps(combined_library) + '\n', encoding='utf8')
    (DEST / 'sym-lib-table').write_text(
        '(sym_lib_table (lib (name "Review") (type "KiCad") '
        '(uri "${KIPRJMOD}/drv8833-review.kicad_sym") (options "") (descr "Isolated DRV8833 and TPS61088 review symbols")))\n',
        encoding='utf8')
    project = json.loads((ROOT / 'hardware/popcalc.kicad_pro').read_text(encoding='utf8'))
    project['erc']['erc_exclusions'] = []
    expanded = copy.deepcopy(project)
    for rule in ('single_global_label', 'four_way_junction', 'simulation_model_issue', 'footprint_filter'):
        expanded['erc']['rule_severities'][rule] = 'warning'
    (DEST / 'drv8833-review.kicad_pro').write_text(json.dumps(project, indent=2) + '\n', encoding='utf8')
    expdir = DEST / 'validation-expanded'
    expdir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p, expdir / p.name)
    (expdir / 'drv8833-review.kicad_pro').write_text(json.dumps(expanded, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
    make_schematic()
