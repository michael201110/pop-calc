"""Stage/optionally integrate the verified CSI connector, with control pins pending.

No camera power-on is authorized by this partial circuit. Pin 11, 13 and 14
remain visibly unconnected pending the enable and I2C isolation design.
The PCB, charging hardware and Fusion documents are not modified.
"""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import shutil
import subprocess

import sexpdata as sx

from phase27_sch_common import ROOT, H, load, save, kids, one, ensure_lib, std_symbol, sha
from phase27_complete_endpoints import Builder, SHEET_UUIDS, netlist_semantics

PCB_SHA = 'ef1d6da0fee85824aff4cd2791104d94faa49d4c32f9577fe09e25dbfc90f26e'
NAME = 'Amphenol_SFW15R_1x15_P1.00mm_Horizontal'
FP = 'Connector_popcalc:' + NAME
FP_SOURCE = H / 'rev1/proposals/camera-module2-host-review/Connector_popcalc_review.pretty' / (NAME + '.kicad_mod')
PIN_NETS = ['GND', 'CSI_DATAN0', 'CSI_DATAP0', 'GND', 'CSI_DATAN1', 'CSI_DATAP1', 'GND',
            'CSI_CLKN', 'CSI_CLKP', 'GND', 'CAM_ENABLE_PENDING', None,
            'CAM_SCL_PENDING', 'CAM_SDA_PENDING', 'CAM_3V3']
CSI = {'2': '/CSI_DATAN0', '3': '/CSI_DATAP0', '5': '/CSI_DATAN1', '6': '/CSI_DATAP1',
       '8': '/CSI_CLKN', '9': '/CSI_CLKP'}


def run(label, command, logdir):
    p = subprocess.run([str(c) for c in command], cwd=ROOT, capture_output=True,
                       text=True, encoding='utf8', errors='replace')
    (logdir / (label + '.log')).write_text(p.stdout + p.stderr, encoding='utf8')
    assert p.returncode == 0, (label, p.stdout, p.stderr)


def pinmap(nets):
    return {pin: name for name, members in nets.items() for pin in members}


def modify_camera(path):
    b = Builder('sc0023_camera_production', path, SHEET_UUIDS['camera'])
    ensure_lib(b.tree, std_symbol('Connector_Generic:Conn_01x15'))
    existing = {str(p[2]) for s in kids(b.tree, 'symbol') for p in kids(s, 'property') if p[1] == 'Reference'}
    assert 'J60' not in existing
    lib = 'Connector_Generic:Conn_01x15'
    at = (139.7, 93.98)
    sym = b.add(lib, 'J60', 'SC0023 CAMERA FPC - CONTROL PENDING', FP, at,
                [str(n) for n in range(1, 16)])
    for prop in kids(sym, 'property'):
        if prop[1] == 'Datasheet':
            prop[2] = 'https://www.amphenol-cs.com/product/sfw15r1ste1lf.html'
    sym.append(sx.loads('(property "MPN" "SFW15R-1STE1LF" (at 139.7 93.98 0) (effects (font (size 1 1)) (hide yes)))'))
    for n, net in enumerate(PIN_NETS, 1):
        if net is None:
            b.nc(lib, at, 0, str(n), f'J60/nc{n}')
        else:
            b.stub(lib, at, 0, str(n), net, f'J60/p{n}')
    note = next(n for n in kids(b.tree, 'text') if str(n[1]).startswith('SELECTED: Seeed114992267'))
    note[1] = ('SC0023 CAMERA MODULE 2: J60 connector is a PARTIAL integration.\n'
               'J60 carries CSI differential lanes, ground and U5 switched 3.3V.\n'
               'Pins 11 ENABLE, 13 SCL and 14 SDA remain PENDING and are not connected to the processor.\n'
               'Do not power the module until the control circuit, isolation and sequence are verified.\n'
               'Confirm FFC contact orientation, MIPI routing and powered-off pin behavior on real hardware.\n'
               'GPIO26/27 reservations and motor/position circuitry are unchanged.\n'
               'Rear-facing moving flex, motor drive and mechanical fit remain unqualified.')
    old_ids = {str(one(x, 'uuid')[1]) for x in b.tree if isinstance(x, list) and one(x, 'uuid')}
    new_ids = [str(one(x, 'uuid')[1]) for x in b.objs if one(x, 'uuid')]
    assert len(new_ids) == len(set(new_ids)) and old_ids.isdisjoint(new_ids)
    b.tree.extend(b.objs)
    save(path, b.tree)


def modify_fp_table(path):
    table = load(path)
    assert not any(str(one(e, 'name')[1]) == 'Connector_popcalc' for e in kids(table, 'lib'))
    table.append(sx.loads('(lib (name "Connector_popcalc") (type "KiCad") '
                          '(uri "${KIPRJMOD}/libraries/footprints/popcalc.pretty") '
                          '(options "") (descr "Local verified connector land patterns"))'))
    save(path, table)


def modify_bom(path):
    with path.open(encoding='utf8', newline='') as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    assert not any(r['reference'] == 'J60' for r in rows)
    row = {f: '' for f in fields}
    row.update(reference='J60', quantity='1', description='15-position 1.0 mm bottom-contact camera FPC connector',
               manufacturer_part_number='SFW15R-1STE1LF', footprint=FP,
               supplier='Amphenol / DigiKey or Mouser; no order', indicative_unit_price='UNKNOWN',
               availability='Check current distributor stock',
               datasheet='https://www.amphenol-cs.com/product/sfw15r1ste1lf.html',
               verification_status='PARTIAL schematic: CSI/ground/switched rail connected; enable and I2C pending; cable orientation and physical fit unverified',
               approved_alternatives='NONE APPROVED', board='main')
    rows.append(row)
    with path.open('w', encoding='utf8', newline='') as stream:
        w = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        w.writeheader(); w.writerows(rows)


def erc(cli, root, output, label):
    path = output / (label + '.json')
    run(label, [cli, 'sch', 'erc', '--format', 'json', '-o', path, root], output)
    data = json.loads(path.read_text(encoding='utf8'))
    findings = [v for s in data['sheets'] for v in s['violations']]
    return dict(severities=dict(Counter(v['severity'] for v in findings)),
                types=dict(Counter(v['type'] for v in findings)))


def main(output, apply):
    output.mkdir(parents=True, exist_ok=False)
    cli = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'
    pcb = H / 'popcalc.kicad_pcb'
    assert sha(pcb) == PCB_SHA
    changed = [H / 'schematics/camera.kicad_sch', H / 'fp-lib-table', H / 'rev1/bom.csv', H / 'docs/prototype-bom.csv']
    baseline = {p: sha(p) for p in changed}
    destination_fp = H / 'libraries/footprints/popcalc.pretty' / (NAME + '.kicad_mod')
    assert not destination_fp.exists()
    staged = output / 'project'; staged.mkdir()
    for p in [H / 'popcalc.kicad_sch', H / 'popcalc.kicad_pro', H / 'fp-lib-table', H / 'sym-lib-table',
              *sorted((H / 'schematics').glob('*.kicad_sch'))]:
        dest = staged / p.relative_to(H); dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, dest)
    shutil.copytree(H / 'libraries', staged / 'libraries')
    for p in [H / 'rev1/bom.csv', H / 'docs/prototype-bom.csv']:
        dest = staged / p.relative_to(H); dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, dest)
    before_net = output / 'before.net'
    run('before-net', [cli, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', before_net, H / 'popcalc.kicad_sch'], output)
    before_components, before_nets = netlist_semantics(before_net)
    assert len(before_components) == 208 and 'J60' not in before_components
    modify_camera(staged / 'schematics/camera.kicad_sch')
    modify_fp_table(staged / 'fp-lib-table')
    shutil.copy2(FP_SOURCE, staged / 'libraries/footprints/popcalc.pretty' / (NAME + '.kicad_mod'))
    for p in ['rev1/bom.csv', 'docs/prototype-bom.csv']:
        modify_bom(staged / p)
    after_net = output / 'after.net'
    run('after-net', [cli, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', after_net, staged / 'popcalc.kicad_sch'], output)
    components, nets = netlist_semantics(after_net)
    assert set(components) - set(before_components) == {'J60'} and len(components) == 209
    assert all(components[ref] == value for ref, value in before_components.items()), 'Existing value or footprint changed'
    assert components['J60'][1] == FP
    oldpins, newpins = pinmap(before_nets), pinmap(nets)
    assert all(newpins[pin] == net for pin, net in oldpins.items()), 'Existing physical net assignment changed'
    assert set(newpins) - set(oldpins) == {('J60', str(i)) for i in range(1, 16)}
    assert {pin for pin in newpins if pin[0] == 'J60'} == {('J60', str(i)) for i in range(1, 16)}
    for pin, net in CSI.items(): assert newpins['J60', pin] == net, (pin, newpins['J60', pin], net)
    for pin in ['1', '4', '7', '10']: assert newpins['J60', pin] == 'GND'
    assert newpins['J60', '15'] == '/Retractable camera/CAM_3V3'
    for pin, label in [('11', 'CAM_ENABLE_PENDING'), ('13', 'CAM_SCL_PENDING'), ('14', 'CAM_SDA_PENDING')]:
        assert newpins['J60', pin].endswith('/' + label) and len(nets[newpins['J60', pin]]) == 1
    assert 'unconnected-(J60-' in newpins['J60', '12']
    default = erc(cli, staged / 'popcalc.kicad_sch', output, 'erc-default')
    expanded = output / 'expanded'; shutil.copytree(staged, expanded)
    prj = expanded / 'popcalc.kicad_pro'; cfg = json.loads(prj.read_text(encoding='utf8'))
    for key in ['single_global_label', 'four_way_junction', 'simulation_model_issue', 'footprint_filter']:
        cfg['erc']['rule_severities'][key] = 'warning'
    prj.write_text(json.dumps(cfg, indent=2) + '\n', encoding='utf8')
    strict = erc(cli, expanded / 'popcalc.kicad_sch', output, 'erc-expanded')
    assert default['severities'].get('error', 0) == strict['severities'].get('error', 0) == 0
    assert strict['types'].get('footprint_filter', 0) == 0
    assert set(default['types']) <= {'isolated_pin_label'} and set(strict['types']) <= {'isolated_pin_label'}
    assert default['severities'].get('warning', 0) <= 133 and strict['severities'].get('warning', 0) <= 133
    assert all(sha(p) == digest for p, digest in baseline.items()) and sha(pcb) == PCB_SHA
    result = dict(before_components=len(before_components), after_components=len(components),
                  existing_pin_assignments_unchanged=True, new_pin_assignments={str(i):newpins['J60',str(i)] for i in range(1,16)},
                  default_ERC=default, expanded_ERC=strict, applied=False,
                  PCB_sha256=sha(pcb), charging_enabled=False, camera_functional=False,
                  limitations=['Enable and I2C intentionally pending', 'Power sequencing, off-state behavior and physical camera fit unverified'])
    if apply:
        backup = output / 'before'; backup.mkdir()
        for p in changed:
            dest = backup / p.relative_to(H); dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, dest)
        try:
            for p in changed: shutil.copy2(staged / p.relative_to(H), p)
            shutil.copy2(FP_SOURCE, destination_fp)
            assert sha(pcb) == PCB_SHA
        except Exception:
            for p in changed: shutil.copy2(backup / p.relative_to(H), p)
            if destination_fp.exists(): destination_fp.unlink()
            raise
        result['applied'] = True
    (output / 'result.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    main(args.output.resolve(), args.apply)
