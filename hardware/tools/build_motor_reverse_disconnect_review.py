"""Build an isolated reverse-blocking motor-supply disconnect study.

This does not edit the production design. The back-to-back FET topology is a
candidate architecture; motor-side regenerative-energy handling is unresolved.
"""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'hardware/rev1/proposals/phase27-drv8833-motor-review'
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin'
sys.path.insert(0, str(ROOT / 'hardware/tools'))
from kicad_native import Sheet, q, one, children


def main():
    s = Sheet('motor-reverse-disconnect-review',
              'Isolated motor VM reverse-blocking disconnect study', 1)
    s.id = '9c9a1596-8091-5d21-9c4c-0e43f2647752'
    s.title = 'Isolated DRV8833 VM reverse-blocking disconnect study'
    # Two p-channel MOSFETs, common-source. Both body diodes face the common
    # source, so the pair blocks either current direction with both gates off.
    s.component('Transistor_FET:Q_PMOS_GSD', 'Q1', 'AO3407A candidate A; MPN not approved',
                86.36, 93.98, {'1': 'FET_GATE', '2': 'FET_SOURCE', '3': 'BOOST_6V'},
                footprint='', mpn='AO3407A')
    s.component('Transistor_FET:Q_PMOS_GSD', 'Q2', 'AO3407A candidate B; MPN not approved',
                144.78, 93.98, {'1': 'FET_GATE', '2': 'FET_SOURCE', '3': 'DRIVER_VM'},
                footprint='', mpn='AO3407A')
    # Default-off gate drive: gate follows the common source; NPN pulls gate low
    # only when an explicit external request is asserted.
    s.component('Device:R', 'R1', '100k gate-to-source pull-up; provisional',
                109.22, 137.16, {'1': 'FET_GATE', '2': 'FET_SOURCE'}, footprint='')
    s.component('Transistor_BJT:Q_NPN_BCE', 'Q3', 'NPN gate sink; part unselected',
                177.8, 137.16, {'1': 'GATE_SINK_BASE', '2': 'FET_GATE', '3': 'GND'}, footprint='')
    s.component('Device:R', 'R2', '10k request base resistor; provisional',
                53.34, 137.16, {'1': 'DISC_EN_REQ', '2': 'GATE_SINK_BASE'}, footprint='')
    s.component('Device:R', 'R3', '100k request default-off pulldown; provisional',
                53.34, 162.56, {'1': 'GATE_SINK_BASE', '2': 'GND'}, footprint='')
    # Preserve the existing review's DRV8833 default sleep state independently.
    s.component('Device:R', 'R4', '100k DRV8833 nSLEEP pulldown; retained',
                53.34, 187.96, {'1': 'NSLEEP_EXT', '2': 'GND'}, footprint='')
    # Deliberately unselected and DNP. A motor-side clamp is needed only if the
    # measured energy/transient requires it; this placeholder is not protection.
    s.component('Device:D_TVS', 'D1', 'DNP VM clamp placeholder; voltage/energy TBD',
                177.8, 187.96, {'1': 'DRIVER_VM', '2': 'GND'}, footprint='')
    s.component('Device:C', 'C1', 'DRV8833-side local VM capacitance; select from tests',
                208.28, 137.16, {'1': 'DRIVER_VM', '2': 'GND'}, footprint='')
    s.component('Connector_Generic:Conn_01x02', 'J1', 'TPS61085 study output', 25.4, 73.66,
                {'1': 'BOOST_6V', '2': 'GND'}, footprint='')
    s.component('Connector_Generic:Conn_01x02', 'J2', 'DRV8833 VM input boundary', 208.28, 73.66,
                {'1': 'DRIVER_VM', '2': 'GND'}, footprint='')
    s.component('Connector_Generic:Conn_01x03', 'J3', 'External requests; no GPIO assigned', 25.4, 218.44,
                {'1': 'DISC_EN_REQ', '2': 'NSLEEP_EXT', '3': 'GND'}, footprint='')
    for ref, net, x in [('FL1', 'BOOST_6V', 25.4), ('FL2', 'DRIVER_VM', 76.2), ('FL3', 'GND', 127.0)]:
        s.component('power:PWR_FLAG', ref, 'review ERC marker', x, 241.3, {'1': net}, footprint='')

    s.text('ISOLATED STUDY ONLY — no production, PCB, battery, charger, GPIO, or motor connection.', 18, 12, 1.15)
    s.text('Q1/Q2 candidate AO3407A; pins G=1, S=2, D=3 per AOSMD SOT23 top view. Generic footprint still needs land audit.', 18, 18, 1.0)
    s.text('OFF: Q3 off, R1 makes both MOSFET VGS approximately zero; anti-series body diodes block both directions.', 18, 24, 1.0)
    s.text('ON: explicit DISC_EN_REQ turns Q3 on and pulls both gates down. Default request is low through R3.', 18, 30, 1.0)
    s.text('DRV8833 nSLEEP stays a separate input with its existing 100k pulldown (R4); low means Hi-Z/coast, not brake.', 18, 36, 1.0)
    s.text('TPS61085 EN-low is not isolation: VIN can still feed its output through L1 and D1. This switch sits after that output.', 18, 42, 1.0)
    s.text('REGENERATION: opening Q1/Q2 blocks motor-return current into the boost, but energy remains at DRIVER_VM.', 18, 48, 1.0)
    s.text('That local rail can rise and exceed DRV8833 limits. D1 is DNP/unselected; it is not a qualified clamp or brake.', 18, 54, 1.0)
    s.text('Before opening during a commanded stop: evaluate DRV8833 brake (AINx=BINx=1, nSLEEP high) while VM is present,', 18, 60, 1.0)
    s.text('then coast/sleep and isolate only after measured energy decays. Emergency power loss/backdrive still needs clamp validation.', 18, 66, 1.0)
    s.text('AO3407A data sheet: VDS=-30V, VGS=+/-20V absolute max, ID=-4.3A at TA=25C, RDS(on)<=78mOhm at VGS=-4.5V.', 18, 72, 1.0)
    s.text('These are manufacturer conditions/ratings, not board-level current or transient guarantees. Check clamp, gate protection, SOA,', 18, 78, 1.0)
    s.text('body-diode orientation, bidirectional leakage, inrush, thermal/layout, package lands and fault behavior. No safe stop claimed.', 18, 84, 1.0)
    p = P / 'motor-reverse-disconnect-review.kicad_sch'
    header = f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{s.id}") (paper "A3") (title_block (title {q(s.title)}) (date "2026-10-27") (rev "isolated study; not for fabrication"))'
    p.write_text(header + ' (lib_symbols ' + ''.join(__import__('sexpdata').dumps(x) for x in s.libs.values()) + ')\n' + '\n'.join(s.objects) + ' (embedded_fonts no))\n', encoding='utf8')
    project = json.loads((ROOT / 'hardware/popcalc.kicad_pro').read_text(encoding='utf8'))
    project['erc']['erc_exclusions'] = []
    (P / 'motor-reverse-disconnect-review.kicad_pro').write_text(json.dumps(project, indent=2) + '\n', encoding='utf8')
    cli = K / 'kicad-cli.exe'
    for args in [
        ['sch', 'export', 'netlist', '-o', P / 'motor-reverse-disconnect-review.net', p],
        ['sch', 'erc', '--format', 'json', '-o', P / 'motor-reverse-disconnect-erc.json', p],
    ]:
        r = subprocess.run([str(cli), *map(str, args)], cwd=ROOT, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stdout + r.stderr)
    subprocess.run([sys.executable, str(Path(__file__).with_name('test_motor_reverse_disconnect_review.py')),
                    str(P / 'motor-reverse-disconnect-review.net'), str(P / 'motor-reverse-disconnect-erc.json')],
                   cwd=ROOT, check=True)
    print('PASS: isolated back-to-back switch netlist and default-off/nSLEEP/regen checks')


if __name__ == '__main__':
    main()
