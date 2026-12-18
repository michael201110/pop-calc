"""Local, read-only native electrical and assembly-source checks. No exports for fab."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import xml.etree.ElementTree as ET


def main():
    repository = Path(__file__).resolve().parents[2]
    hardware = repository / 'hardware'
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, help='separate disposable report directory')
    parser.add_argument('--kicad-bin', type=Path, default=Path(os.environ['LOCALAPPDATA']) / 'Programs/KiCad/10.0/bin')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    cli = str(args.kicad_bin / 'kicad-cli.exe')
    board = hardware / 'popcalc.kicad_pcb'
    sch = hardware / 'popcalc.kicad_sch'
    before = hashlib.sha256(board.read_bytes()).hexdigest()
    commands = [
        [cli, 'pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'front',
         '--exclude-dnp', '--smd-only', '-o', str(out/'front-positions-review.csv'), str(board)],
        [cli, 'pcb', 'drc', '--refill-zones', '--all-track-errors', '--schematic-parity', '--severity-all', '--format', 'json', '-o', str(out/'drc.json'), str(board)],
        [cli, 'sch', 'erc', '--severity-all', '--format', 'json', '-o', str(out/'erc.json'), str(sch)],
        [cli, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', str(out/'netlist.xml'), str(sch)],
    ]
    for command in commands:
        subprocess.run(command, cwd=hardware, check=True)
    drc = json.loads((out/'drc.json').read_text(encoding='utf-8-sig'))
    erc = json.loads((out/'erc.json').read_text(encoding='utf-8-sig'))
    listed = {}
    for comp in ET.parse(out/'netlist.xml').findall('./components/comp'):
        props = {p.get('name') for p in comp.findall('property')}
        fields = {f.get('name'): f.text for f in comp.findall('fields/field')}
        mpn = fields.get('MPN')
        if not mpn or mpn.startswith('PCB_FEATURE_') or props & {'dnp','exclude_from_bom','exclude_from_board'}:
            continue
        listed[comp.get('ref')] = (mpn, comp.findtext('footprint'))
    rows = list(csv.DictReader((repository/'docs/assembly-sourcing-review.csv').open(encoding='utf-8-sig', newline='')))
    recorded = {r['Designator']: (r['Specified MPN'], r['Footprint']) for r in rows}
    hand = {r['Designator'] for r in rows if r['Path'].startswith('HAND ASSEMBLY')}
    with (out/'front-positions-review.csv').open(encoding='utf-8-sig', newline='') as f:
        poses = list(csv.DictReader(f))
    pose_refs = {p['Ref'] for p in poses}
    machines = set(listed) - hand
    codes = {}
    conflicts = []
    for row in rows:
        if row['Designator'] not in machines:
            continue
        code = row['Exact JLCPCB part'].strip()
        part = row['Exact orderable MPN'].strip()
        if (not re.fullmatch(r'C[1-9][0-9]+', code) or not part
                or part != row['Specified MPN'] or codes.setdefault(code, part) != part):
            conflicts.append(row['Designator'])
    positions_ok = (hand == {'U1'} and pose_refs == machines and len(poses) == len(machines)
                    and all(p['Side'] == 'top' for p in poses))
    socket_poses = [p for p in poses if p['Ref'] == 'J60']
    socket_ok = (codes.get('C52722651') == '0510-GX-15PWB-GF-RB'
                 and any(r['Designator'] == 'J60' and r['Exact JLCPCB part'] == 'C52722651' for r in rows)
                 and len(socket_poses) == 1
                 and tuple(float(socket_poses[0][key]) for key in ('PosX', 'PosY', 'Rot')) == (109.6, -69.58, 0))
    scan = '''import json, pcbnew as k, sys
b=k.LoadBoard(sys.argv[1]); fs=list(b.GetFootprints()); vs=[v for v in b.GetTracks() if isinstance(v,k.PCB_VIA)]
pads=list(b.FindFootprintByReference('U1').Pads())
j=b.FindFootprintByReference('J60')
jp=list(j.Pads())
expected=['GND','CSI_DATAN0','CSI_DATAP0','GND','CSI_DATAN1','CSI_DATAP1','GND','CSI_CLKN','CSI_CLKP','GND','CAM_ENABLE','unconnected-(J60-Pin_4-Pad4)','CAM_I2C_SCL','CAM_I2C_SDA','CAM_3V3']
pinmap={int(p.GetNumber()): (p.GetNetname().split('/')[-1],p.GetPosition().x,p.GetPosition().y) for p in jp if p.GetNumber()}
socket=(j.GetValue()=='0510-GX-15PWB-GF-RB' and len(jp)==17
 and pinmap=={n:(net,105600000+n*500000,67980000) for n,net in enumerate(reversed(expected),1)}
 and sorted((p.GetPosition().x,p.GetPosition().y) for p in jp if not p.GetNumber())==[(105155000,70480000),(114045000,70480000)]
 and all((p.GetSize().x,p.GetSize().y)==((300000,800000) if p.GetNumber() else (350000,800000)) for p in jp)
 and all(all(p.GetLayerSet().Contains(layer) for layer in (k.F_Cu,k.F_Mask,k.F_Paste)) for p in jp))
coverage={}
for f in fs:
 if f.GetAttributes() & k.FP_DNP: continue
 fpads=list(f.Pads())
 has_smd=any(p.GetAttribute()!=k.PAD_ATTRIB_PTH for p in fpads)
 if not has_smd: continue
 paste=any(p.GetLayerSet().Contains(k.F_Paste) for p in fpads) or any(i.GetLayer()==k.F_Paste for i in f.GraphicalItems())
 mask=any(p.GetLayerSet().Contains(k.F_Mask) for p in fpads) or any(i.GetLayer()==k.F_Mask for i in f.GraphicalItems())
 coverage[f.GetReference()]=bool(paste and mask)
print(json.dumps(dict(j60_socket=socket, u1_hand_lands=len(pads)==88 and all(p.GetLayerSet().Contains(k.F_Cu) and p.GetLayerSet().Contains(k.F_Mask) and not p.GetLayerSet().Contains(k.F_Paste) for p in pads), layers=b.GetCopperLayerCount(), footprints=len(fs), rear=sum(f.IsFlipped() for f in fs), via_count=len(vs),
 through_only=all(v.GetViaType()==k.VIATYPE_THROUGH for v in vs),
 paste_mask_coverage=coverage,
 dnp=[f.GetReference() for f in fs if f.GetAttributes() & k.FP_DNP])))'''
    native = subprocess.check_output([str(args.kicad_bin/'python.exe'), '-c', scan, str(board)],cwd=hardware,text=True)
    facts = json.loads(native)
    after = hashlib.sha256(board.read_bytes()).hexdigest()
    result = {
        'source_board_sha256': after,
        'board_unchanged_during_check': before == after,
        'native_violations': len(drc['violations']),
        'native_unconnected': len(drc['unconnected_items']),
        'native_parity': len(drc['schematic_parity']),
        'native_erc': sum(len(s['violations']) for s in erc['sheets']),
        'ignored_board_checks': drc.get('ignored_checks', []),
        'ignored_schematic_checks': erc.get('ignored_checks', []),
        'board': facts,
        'sourcing_reference_and_mpn_match': listed == recorded and len(recorded) == len(rows),
        'assembly_reference_count': len(listed),
        'machine_placements': len(poses),
        'hand_fitted_references': sorted(hand),
        'machine_positions_match': positions_ok,
        'j60_order_code_and_pose': socket_ok,
        'machine_paste_mask_coverage_ok': all(facts.get('paste_mask_coverage', {}).get(ref, False) for ref in machines),
        'exact_catalogue_count_not_live_stock': sum(bool(r['Exact JLCPCB part']) for r in rows),
        'catalogue_conflicts': conflicts,
        'machine_order_codes': len(codes),
        'hardware_qualified': False,
        'scope': 'Native DRC/ERC, schematic, actual source and catalogue mapping only. Stack/CAM, allocation, placement preview, dynamic flex and physical tests are separate.'
    }
    passed = (result['board_unchanged_during_check'] and not any(result[k] for k in ('native_violations','native_unconnected','native_parity','native_erc','ignored_board_checks','ignored_schematic_checks'))
              and not conflicts and positions_ok and socket_ok and result['machine_paste_mask_coverage_ok'] and facts['u1_hand_lands'] and facts['layers'] == 4 and facts['rear'] == 0 and facts['through_only'] and facts['dnp'] == [] and facts['j60_socket'] and result['sourcing_reference_and_mpn_match'])
    result['local_checks_pass'] = passed
    (out/'summary.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
