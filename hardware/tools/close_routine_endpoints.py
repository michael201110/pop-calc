"""Complete existing RF and dry-contact input interfaces, not unapproved ICs.

Keeps all GPIO assignments and every existing pin connectivity group. RF is a
direct connector to the module's existing matched feed, not a duplicate matching
network. The contact is a functional service input, never trusted exam isolation.
PCB bytes, placements, routing, geometry and charging are protected.
"""
import argparse
import copy
import csv
import io
import json
from pathlib import Path
import shutil

from phase27_sch_common import H, ROOT, kids, one, load, save, std_symbol, legacy_symbol_from, settings, erc_summary
import phase27_complete_endpoints as e
import complete_existing_passives as v

OUT = Path('D:/popcalc-offload/routine-endpoint-closure-20261026')
RF_LAND = 'Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical'
JST_LAND = 'popcalc:JST_ACH_BM02B_2P_MechanicalPads'
PARTS = {
    'J59': dict(value='U.FL-R-SMT-1(80)', mpn='U.FL-R-SMT-1(80)', manufacturer='Hirose', footprint=RF_LAND,
                datasheet='https://www.hirose.com/product/p/CL0331-0472-2-80'),
    'J58': dict(value='BM02B-ACHSS-GAN-ETF', mpn='BM02B-ACHSS-GAN-ETF', manufacturer='JST', footprint=JST_LAND,
                datasheet='https://www.jst-mfg.com/product/pdf/eng/eACH.pdf'),
    'R84': dict(value='10k 1%', mpn='RC0603FR-0710KL', manufacturer='Yageo', footprint='Resistor_SMD:R_0603_1608Metric',
                datasheet='https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-0710KL'),
    'R85': dict(value='1k 1%', mpn='RC0603FR-071KL', manufacturer='Yageo', footprint='Resistor_SMD:R_0603_1608Metric',
                datasheet='https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-071KL'),
    'C47': dict(value='100nF 16V X7R', mpn='CC0603KRX7R7BB104', manufacturer='Yageo', footprint='Capacitor_SMD:C_0603_1608Metric',
                datasheet='https://www.yageogroup.com/download/specsheet/CC0603KRX7R7BB104'),
}


def properties(builder):
    for symbol in builder.objs:
        if e.tag(symbol) != 'symbol':
            continue
        props = {str(p[1]): p for p in kids(symbol, 'property')}
        ref = str(props['Reference'][2])
        if ref not in PARTS:
            continue
        part = PARTS[ref]
        props['Datasheet'][2] = part['datasheet']
        for field, value in [('MPN', part['mpn']), ('Manufacturer', part['manufacturer'])]:
            prop = copy.deepcopy(props['Footprint'])
            prop[1], prop[2] = field, value
            symbol.append(prop)


def drop_stub(tree, point):
    wires = [w for w in kids(tree, 'wire') if any(tuple(p[1:3]) == point for p in one(w, 'pts')[1:])]
    assert len(wires) == 1, point
    ends = {tuple(p[1:3]) for p in one(wires[0], 'pts')[1:]}
    labels = [x for x in kids(tree, 'label') if tuple(one(x, 'at')[1:3]) in ends]
    assert len(labels) == 1
    tree.remove(wires[0]); tree.remove(labels[0])


def apply():
    assert not OUT.exists(), 'One-shot recovery exists; do not overwrite'
    OUT.mkdir(parents=True)
    v.OUT = OUT
    cli = settings()/'kicad-cli.exe'
    files = [H/'popcalc.kicad_sch', *sorted((H/'schematics').glob('*.kicad_sch')),
             H/'rev1/bom.csv', H/'docs/prototype-bom.csv', H/'popcalc.kicad_pcb',
             H/'popcalc.kicad_pro', H/'libraries/symbols/popcalc.kicad_sym']
    before = {str(p.relative_to(ROOT)): v.digest(p) for p in files}
    for path in files:
        dest = OUT/'before'/path.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(path, dest)
    v.run('net-before', [cli, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', OUT/'before.net', H/'popcalc.kicad_sch'])
    baseline, old_nets = e.netlist_semantics(OUT/'before.net')
    assert not (set(PARTS) & set(baseline))
    changed = {'hardware/popcalc.kicad_sch', 'hardware/schematics/processor.kicad_sch',
               'hardware/schematics/exam.kicad_sch', 'hardware/rev1/bom.csv', 'hardware/docs/prototype-bom.csv'}
    try:
        p = H/'schematics/processor.kicad_sch'
        b = e.Builder('processor', p, e.SHEET_UUIDS['processor'])
        b.embed([std_symbol('Connector:Conn_Coaxial')])
        at = (147.32, 99.06)
        symbol = b.add('Connector:Conn_Coaxial', 'J59', PARTS['J59']['value'], RF_LAND, at, ['1','2'], angle=180)
        e.move_fields(symbol, 160.02, 90.17, 92.71)
        b.stub('Connector:Conn_Coaxial', at, 180, '1', 'RF_ANT_50R', 'J59/1')
        b.stub('Connector:Conn_Coaxial', at, 180, '2', 'GND', 'J59/2')
        b.note('J59: external 50-ohm 2.4GHz antenna interface; select antenna/coax/window before RF use.\n'
               'Waveshare V1.1 drawing: R99=0R feeds module pad2 LNA_OUT; onboard socket path R75=NC.\n'
               'Do not assume the module socket is connected. Verify actual module revision/link population.\n'
               'No duplicate carrier matching network: module already contains C115/L5 and DNP shunt options.\n'
               'Route this feed to a fabrication-derived 50-ohm geometry over continuous ground; no impedance verified.\n'
               'Keep Hirose no-conductor area; allow coax mating/tool access. No antenna/RF/EMC qualification.',
               (25.4, 106.68), 'RF-implementation-note')
        # The feed terminates on this sheet; its former root port is redundant.
        port = next(h for h in kids(b.tree, 'hierarchical_label') if h[1] == 'RF_ANT_50R')
        drop_stub(b.tree, tuple(one(port, 'at')[1:3])); b.tree.remove(port)
        properties(b); b.commit()
        root = load(H/'popcalc.kicad_sch')
        sheet = next(s for s in kids(root, 'sheet') if any(p[1:3] == ['Sheetfile','schematics/processor.kicad_sch'] for p in kids(s,'property')))
        pin = next(p for p in kids(sheet, 'pin') if p[1] == 'RF_ANT_50R')
        drop_stub(root, tuple(one(pin,'at')[1:3])); sheet.remove(pin)
        save(H/'popcalc.kicad_sch', root)

        p = H/'schematics/exam.kicad_sch'
        b = e.Builder('exam', p, e.SHEET_UUIDS['exam'])
        b.embed([legacy_symbol_from(H/'libraries/symbols/popcalc.kicad_sym', 'JST_ACH_2P', 'popcalc:JST_ACH_2P'),
                 std_symbol('Device:R'), std_symbol('Device:C')])
        at = (101.6, 241.3)
        b.add('popcalc:JST_ACH_2P', 'J58', PARTS['J58']['value'], JST_LAND, at, ['1','2'])
        b.stub('popcalc:JST_ACH_2P', at, 0, '1', 'EXAM_SENSE_RAW', 'J58/1')
        b.stub('popcalc:JST_ACH_2P', at, 0, '2', 'GND', 'J58/2')
        b.two('Device:R', 'R85', PARTS['R85']['value'], PARTS['R85']['footprint'], (127,236.22), 'EXAM_SENSE_RAW','EXAM_SENSE_N')
        b.two('Device:R', 'R84', PARTS['R84']['value'], PARTS['R84']['footprint'], (152.4,228.6), '+3V3','EXAM_SENSE_N')
        b.two('Device:C', 'C47', PARTS['C47']['value'], PARTS['C47']['footprint'], (190.5,236.22), 'EXAM_SENSE_N','GND')
        b.note('J58: internal floating normally-open DRY CONTACT ONLY. 1 contact / 2 GND; never inject an external voltage.\n'
               'Existing GPIO52/module pad80 input retained; VDD_IO_6 is fed by ESP_3V3 in module V1.1 drawing.\n'
               'R84 pull-up10k, R85 series1k, C47 nominal100nF. Open=HIGH, closed=LOW. Firmware must debounce.\n'
               'This is a functional service/mode request, NOT trusted exam detection or radio/camera isolation.\n'
               'External contact/harness, ESD/EMC, physical assembly and actual-module power-state tests remain pending.',
               (25.4,260.35), 'contact-implementation-note')
        properties(b); b.commit()
        for bom in [H/'rev1/bom.csv', H/'docs/prototype-bom.csv']:
            original = bom.read_bytes()
            rows = list(csv.DictReader(io.StringIO(original.decode('utf8'))))
            headers = list(rows[0])
            stream = io.StringIO(newline='')
            writer = csv.DictWriter(stream, fieldnames=headers, lineterminator='\r\n')
            for ref, part in PARTS.items():
                row = {key: '' for key in headers}
                row.update(reference=ref, quantity='1', description=part['value'], manufacturer_part_number=part['mpn'],
                           footprint=part['footprint'], supplier='Manufacturer/distributor; no order',
                           indicative_unit_price='UNKNOWN', availability='NOT CONFIRMED', datasheet=part['datasheet'],
                           verification_status='EXACT ROUTINE ENDPOINT PART; documented interface; PCB layout/assembly/physical qualification pending',
                           approved_alternatives='NONE APPROVED', board='main')
                writer.writerow(row)
            assert original.endswith(b'\n')
            bom.write_bytes(original + stream.getvalue().encode('utf8'))
        v.run('net-after', [cli,'sch','export','netlist','--format','kicadsexpr','-o',OUT/'after.net',H/'popcalc.kicad_sch'])
        components, nets = e.netlist_semantics(OUT/'after.net')
        assert set(components) == set(baseline) | set(PARTS)
        assert {r: components[r] for r in baseline} == baseline
        old_pins = {p for pins in old_nets.values() for p in pins}
        restricted = {frozenset(pins & old_pins) for pins in nets.values() if pins & old_pins}
        assert restricted == set(old_nets.values()), 'existing connections changed'
        assert nets['/Processor/RF_ANT_50R'] == {('U1','2'),('J59','1')}
        assert nets['/EXAM_SENSE_N'] == {('U1','80'),('R84','2'),('R85','2'),('C47','1')}
        assert nets['/Exam mode/EXAM_SENSE_RAW'] == {('J58','1'),('R85','1')}
        assert {('R84','1')} <= nets['+3V3']
        assert {('J59','2'),('J58','2'),('C47','2')} <= nets['GND']
        for path in files:
            if path.relative_to(ROOT).as_posix() not in changed:
                assert v.digest(path) == before[str(path.relative_to(ROOT))], path
        v.run('erc', [cli,'sch','erc','--format','json','-o',OUT/'erc.json',H/'popcalc.kicad_sch'])
        assert erc_summary(OUT/'erc.json')[0]['error'] == 0
    except Exception:
        for path in files:
            if v.digest(path) != before[str(path.relative_to(ROOT))]:
                shutil.copy2(OUT/'before'/path.relative_to(ROOT),path)
        raise
    result = dict(added_references=PARTS, components=len(components), old_pin_memberships_preserved=len(old_pins),
                  rf_net_renamed=['/RF_ANT_50R','/Processor/RF_ANT_50R'], erc=erc_summary(OUT/'erc.json'),
                  pcb_unchanged_sha256=v.digest(H/'popcalc.kicad_pcb'), charging_enabled=False,
                  changed_files=sorted(changed),
                  source_after={str(p.relative_to(ROOT)):v.digest(p) for p in files})
    (OUT/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k not in ('added_references','source_after')},indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true')
    if parser.parse_args().apply:
        apply()
    else:
        result=json.loads((OUT/'result.json').read_text(encoding='utf8'))
        for path, expected in result['source_after'].items():
            assert v.digest(ROOT/path)==expected,('source changed',path)
        print('Verified routine RF/contact endpoints and protected PCB.')
