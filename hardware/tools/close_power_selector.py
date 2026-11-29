"""Select a surface-mount version of the existing three-pin source selector.

Preserve 1 REG / 2 SYS / 3 BENCH, no automatic source selection, no charge
permission, no PCB edits. --apply is one-shot and backed up on D:.
"""
import argparse
import copy
import csv
import io
import json
from pathlib import Path
import shutil

from phase27_sch_common import H, ROOT, kids, one, load, save
from phase27_complete_endpoints import netlist_semantics
from complete_existing_passives import digest, run as _run
import complete_existing_passives as validation

OUT = Path('D:/popcalc-offload/jp3-smt-selector-20261026/implementation')
LAND = 'popcalc:Samtec_TSM-103-01-L-SH_1x03_P2.54mm_Horizontal'
MPN = 'TSM-103-01-L-SH'
URL = 'https://suddendocs.samtec.com/prints/tsm-1xx-xx-xxx-sh-xx-xxx-x-xx-mkt.pdf'
SHUNT = 'SNT-100-BK-G'
SYM = 'Power_Source_Selector_3P_SMT'


def footprint():
    # Samtec recommended PCB layout, revision B, 6/7/2022, Fig.1.
    # Its page2 uses identical paste openings with a 0.152 mm stencil note.
    # Origin = middle land center. No -A/-LC options, thus no fixing holes.
    lines = [f'''(footprint "{LAND.split(':')[1]}" (version 20241229) (generator "pcbnew")
      (layer "F.Cu")
      (descr "Samtec TSM-103-01-L-SH; manufacturer Rev B copper; no -A or -LC. 1 REG,2 SYS,3 BENCH. Reserve mating/tool access; mechanical/current qualification pending.")
      (tags "Samtec TSM SMT source selector 2.54 horizontal") (attr smd)
      (fp_text reference "REF**" (at 0 3) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
      (fp_text value "{MPN}" (at 0 4.5) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
      (fp_text user "ONE SHUNT ONLY" (at 0 -14.5) (layer "Dwgs.User") (effects (font (size 0.8 0.8) (thickness 0.12))))
      (fp_text user "MATE / WITHDRAW" (at 0 -16) (layer "Dwgs.User") (effects (font (size 0.8 0.8) (thickness 0.12))))
      (fp_rect (start -3.81 -6.803) (end 3.81 -3.753) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))
      (fp_rect (start -3.95 -6.94) (end 3.95 -3.61) (stroke (width 0.12) (type default)) (fill none) (layer "F.SilkS"))
      (fp_rect (start -4.2 -13.2) (end 4.2 2.1) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))
      (fp_line (start -4.5 -6.803) (end 4.5 -6.803) (stroke (width 0.1) (type dash)) (layer "Dwgs.User"))
      (fp_text user "Manufacturer PCB-edge reference; not Edge.Cuts" (at 0 -18) (layer "Dwgs.User") (effects (font (size 0.7 0.7) (thickness 0.1))))''']
    for number, x in enumerate((-2.54, 0, 2.54), 1):
        lines.append(f'(pad "{number}" smd rect (at {x} 0) (size 1.27 3.18) (layers "F.Cu" "F.Paste" "F.Mask"))')
        lines.append(f'(fp_line (start {x} -6.803) (end {x} -12.643) (stroke (width 0.64) (type default)) (layer "F.Fab"))')
        lines.append(f'(fp_line (start {x} -3.753) (end {x} 0) (stroke (width 0.64) (type default)) (layer "F.Fab"))')
    lines.append(')')
    return '\n'.join(lines)+'\n'


def apply():
    assert not OUT.exists(), 'One-shot recovery exists; inspect instead of overwriting'
    OUT.mkdir(parents=True)
    validation.OUT = OUT
    from phase27_sch_common import settings
    cli = settings()/'kicad-cli.exe'
    sch = H/'schematics/power.kicad_sch'
    library = H/'libraries/symbols/popcalc.kicad_sym'
    land = H/'libraries/footprints/popcalc.pretty'/(LAND.split(':')[1]+'.kicad_mod')
    assert not land.exists()
    boms = [H/'rev1/bom.csv', H/'docs/prototype-bom.csv']
    files = [sch, library, *boms, H/'popcalc.kicad_pcb']
    before = {str(p.relative_to(ROOT)): digest(p) for p in files}
    for p in files:
        dest = OUT/'before'/p.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)
    _run('net-before', [cli, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', OUT/'before.net', H/'popcalc.kicad_sch'])
    try:
        tree = load(sch)
        instance = next(s for s in kids(tree, 'symbol')
                        if any(p[1:3] == ['Reference', 'JP3'] for p in kids(s, 'property')))
        props = {str(p[1]): p for p in kids(instance, 'property')}
        old_lib_id = str(one(instance, 'lib_id')[1])
        assert old_lib_id == 'Connector_Generic:Conn_01x03'
        old_embedded = next(s for s in kids(one(tree, 'lib_symbols'), 'symbol') if s[1] == old_lib_id)
        symbol = copy.deepcopy(old_embedded)
        symbol[1] = SYM
        for sub in kids(symbol, 'symbol'):
            sub[1] = str(sub[1]).replace('Conn_01x03', SYM)
        for p in kids(symbol, 'property'):
            if p[1] in ('Footprint', 'ki_fp_filters'):
                p[2] = LAND
            if p[1] == 'Value':
                p[2] = SYM
        lib = load(library)
        assert not any(s[1] == SYM for s in kids(lib, 'symbol'))
        lib.append(symbol)
        embedded = copy.deepcopy(symbol)
        embedded[1] = 'popcalc:'+SYM
        one(tree, 'lib_symbols').append(embedded)
        one(instance, 'lib_id')[1] = 'popcalc:'+SYM
        props['Footprint'][2] = LAND
        props['Datasheet'][2] = URL
        for field, value in [('MPN', MPN), ('Manufacturer', 'Samtec'),
                             ('Mating_part', SHUNT),
                             ('Assembly', 'ONE shunt: 1-2 REG normal OR 2-3 BENCH only with all power disconnected. Never both. Not JP1.')]:
            p = copy.deepcopy(props['Footprint'])
            p[1], p[2] = field, value
            instance.append(p)
        # Preserve existing on-sheet operational instructions. New metadata is
        # hidden, avoiding a drawing change outside this package assignment.
        save(library, lib)
        save(sch, tree)
        land.write_text(footprint(), encoding='utf8')
        for bom in boms:
            with bom.open(encoding='utf8', newline='') as f:
                rows = list(csv.DictReader(f))
            headers = list(rows[0])
            row = next(r for r in rows if r['reference'] == 'JP3')
            assert not row['manufacturer_part_number']
            row.update(manufacturer_part_number=MPN, footprint=LAND, datasheet=URL,
                       verification_status='EXACT SMT HEADER SELECTED; manufacturer Rev B land; same 3 nets; one SNT-100-BK-G shunt only. Mating/retention/whole-load/thermal/fit qualification pending')
            assert not any(r['reference'] == 'EXT_JP3_SHUNT' for r in rows)
            shunt = {k: '' for k in headers}
            shunt.update(reference='EXT_JP3_SHUNT', quantity='1',
                         description='One removable gold source-selector shunt; NEVER fit to JP1',
                         manufacturer_part_number=SHUNT, footprint='ASSEMBLY ONLY - no separate PCB footprint',
                         supplier='Samtec / distributor; no order', indicative_unit_price='UNKNOWN',
                         availability='NOT CONFIRMED', datasheet='https://suddendocs.samtec.com/catalog_english/snt.pdf',
                         verification_status='Manufacturer lists TSM mating; SNT/TSW 4.3A rating is not a measured SNT/TSM load rating; fit/thermal/handling pending',
                         approved_alternatives='NONE APPROVED', board='assembly')
            rows.append(shunt)
            with bom.open('w', encoding='utf8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=headers)
                writer.writeheader(); writer.writerows(rows)
        _run('net-after', [cli, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', OUT/'after.net', H/'popcalc.kicad_sch'])
        a, an = netlist_semantics(OUT/'before.net')
        b, bn = netlist_semantics(OUT/'after.net')
        assert an == bn and set(a) == set(b)
        assert a['JP3'][0] == b['JP3'][0] and b['JP3'][1] == LAND
        assert {r: v for r, v in a.items() if r != 'JP3'} == {r: v for r, v in b.items() if r != 'JP3'}
        assert digest(H/'popcalc.kicad_pcb') == before['hardware\\popcalc.kicad_pcb']
        _run('erc', [cli, 'sch', 'erc', '--format', 'json', '-o', OUT/'erc.json', H/'popcalc.kicad_sch'])
        from phase27_sch_common import erc_summary
        assert erc_summary(OUT/'erc.json')[0]['error'] == 0
    except Exception:
        for p in files:
            shutil.copy2(OUT/'before'/p.relative_to(ROOT), p)
        if land.exists():
            land.unlink()
        raise
    result = dict(MPN=MPN, footprint=LAND, mating_part=SHUNT,
                  pins={'1': '/Power/REG_3V3', '2': '+3V3', '3': '/Power/BENCH_3V3'},
                  copper_pad_mm=[1.27, 3.18], pitch_mm=2.54,
                  changed_files=[str(p.relative_to(ROOT)) for p in [sch, library, land, *boms]],
                  pcb_unchanged_sha256=digest(H/'popcalc.kicad_pcb'),
                  connectivity_unchanged=True, charging_enabled=False,
                  erc=erc_summary(OUT/'erc.json'), physical_fit_qualified=False,
                  source_after={str(p.relative_to(ROOT)): digest(p) for p in [*files, land]})
    (OUT/'result.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print(json.dumps({k: v for k, v in result.items() if k != 'source_after'}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    if parser.parse_args().apply:
        apply()
    else:
        result = json.loads((OUT/'result.json').read_text(encoding='utf8'))
        for path, expected in result['source_after'].items():
            assert digest(ROOT/path) == expected, ('source changed', path)
        print('Verified exact JP3 SMT selection and unchanged PCB.')
