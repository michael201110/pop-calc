"""Apply manufacturer-published capacitor renames, proving connectivity unchanged.

One-shot metadata correction under owner replacement authority. This does not
qualify effective capacitance, stability, procurement stock or charging.
"""
import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess

from phase27_sch_common import ROOT, H, load, save, kids, one, sha, settings
from phase27_complete_endpoints import netlist_semantics

PARTS = {
    'C9': ('TMK107BBJ106MA-T', 'MSAST168BB5106MTNA01', 'Capacitor_SMD:C_0603_1608Metric'),
    'C17': ('TMK107BBJ106MA-T', 'MSAST168BB5106MTNA01', 'Capacitor_SMD:C_0603_1608Metric'),
    'C12': ('TMK105B7104MV-FR', 'MSAST105SB7104MFNB25', 'Capacitor_SMD:C_0402_1005Metric'),
}


def main(output):
    output.mkdir(parents=True, exist_ok=False)
    power = H / 'schematics/power.kicad_sch'
    boms = [H / 'rev1/bom.csv', H / 'docs/prototype-bom.csv']
    changed = [power, *boms]
    protected = [H / 'popcalc.kicad_pcb', H / 'popcalc.kicad_pro', H / 'popcalc.kicad_sch',
                 *[p for p in (H / 'schematics').glob('*.kicad_sch') if p != power]]
    before = {str(p.relative_to(ROOT)): sha(p) for p in protected}
    assert sha(H / 'popcalc.kicad_pcb') == 'ef1d6da0fee85824aff4cd2791104d94faa49d4c32f9577fe09e25dbfc90f26e'
    backups = output / 'before'
    for p in changed:
        dst = backups / p.relative_to(ROOT)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)

    def export(name):
        path = output / f'{name}.net'
        command = [str(settings() / 'kicad-cli.exe'), 'sch', 'export', 'netlist',
                   '--format', 'kicadsexpr', '-o', str(path), str(H / 'popcalc.kicad_sch')]
        r = subprocess.run(command, capture_output=True, text=True, encoding='utf8', errors='replace')
        (output / f'{name}.log').write_text(r.stdout + r.stderr, encoding='utf8')
        assert r.returncode == 0, (command, r.stderr)
        return netlist_semantics(path)

    initial = export('before')
    try:
        tree = load(power)
        changed_fields = []
        for ref, (old, new, footprint) in PARTS.items():
            sym = next(s for s in kids(tree, 'symbol') if any(
                p[1:3] == ['Reference', ref] for p in kids(s, 'property')))
            props = {str(p[1]): p for p in kids(sym, 'property')}
            assert props['MPN'][2] == old, (ref, props['MPN'])
            assert props['Footprint'][2] == footprint
            url = f'https://ds.yuden.co.jp/TYCOMPAS/eu/detail?pn={new}&u=M'
            props['MPN'][2] = new
            props['Datasheet'][2] = url
            changed_fields.append(dict(reference=ref, old=old, new=new, footprint=footprint, source=url))
        save(power, tree)
        for p in boms:
            with p.open(encoding='utf8', newline='') as stream:
                reader = csv.DictReader(stream)
                fields, rows = reader.fieldnames, list(reader)
            for ref, (old, new, footprint) in PARTS.items():
                found = [r for r in rows if r['reference'] == ref]
                assert len(found) == 1
                row = found[0]
                assert row['manufacturer_part_number'].startswith(old)
                assert row['footprint'] == footprint
                row.update(manufacturer_part_number=new,
                           datasheet=f'https://ds.yuden.co.jp/TYCOMPAS/eu/detail?pn={new}&u=M',
                           verification_status='Manufacturer-published preferred general-equipment rename; nominal value/package preserved; effective capacitance, assembly and power-stage qualification pending',
                           supplier='Taiyo Yuden / distributor; no order',
                           indicative_unit_price='UNKNOWN', availability='Stock not confirmed')
            with p.open('w', encoding='utf8', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)
        final = export('after')
        assert initial == final, 'Components/values/footprints or physical connectivity changed'
        assert before == {str(p.relative_to(ROOT)): sha(p) for p in protected}
        result = dict(changes=changed_fields, component_count=len(final[0]),
                      pin_memberships=sum(len(v) for v in final[1].values()),
                      native_connectivity_and_nominal_parts_unchanged=True,
                      protected_hashes=before, PCB_changed=False, charging_enabled=False,
                      effective_capacitance_qualified=False, physical_validation=False)
        (output / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
        print(json.dumps(result, indent=2))
    except Exception:
        for p in changed:
            shutil.copy2(backups / p.relative_to(ROOT), p)
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    main(parser.parse_args().output.resolve())
