"""Promote the owner-authorized documented camera replacement; metadata only."""
import csv
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
H = ROOT / 'hardware'


def main():
    recovery = Path('D:/popcalc-offload/camera-selection-20261026')
    recovery.mkdir(parents=True, exist_ok=False)
    paths = [H / 'rev1/bom.csv', H / 'docs/prototype-bom.csv']
    protected = [H / 'popcalc.kicad_pcb', H / 'popcalc.kicad_sch', *sorted((H / 'schematics').glob('*.kicad_sch'))]
    hashes = lambda: {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    before = hashes()
    changes = []
    for index, path in enumerate(paths):
        original = path.read_bytes()
        shutil.copy2(path, recovery / f'{index}-bom-before.csv')
        with path.open(encoding='utf8', newline='') as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        matching = [r for r in rows if r['reference'] == 'EXT_CAMERA']
        assert len(matching) == 1
        row = matching[0]
        assert row['manufacturer_part_number'] == '114992267', 'Unexpected selection; stop for review'
        old = dict(row)
        row.update(
            description='Raspberry Pi Camera Module 2 standard IMX219 complete carrier; moving cable/fit pending',
            manufacturer_part_number='SC0023',
            supplier='Mouser UK 358-SC0023; no order',
            indicative_unit_price='See dated sourcing report; not a quotation',
            availability='Mouser listing checked 2026-10-26; stock changes',
            datasheet='https://datasheets.raspberrypi.com/camera/camera-module-2-schematics.pdf',
            verification_status='SELECTED under owner replacement authority; public 15-pin 1mm CSI contract; production host circuit, driver, power and mechanical fit pending',
            approved_alternatives='Seeed 114992267 retired: incomplete raw-head interface documentation',
        )
        with path.open('w', encoding='utf8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        updated = list(csv.DictReader(path.open(encoding='utf8', newline='')))
        assert len(updated) == len(rows)
        assert all(a == b for a, b in zip(rows, updated))
        changes.append(dict(path=str(path.relative_to(ROOT)), before=old, after=dict(row)))
    assert before == hashes(), 'Protected engineering source changed'
    result = dict(changes=changes, protected_hashes=before, schematic_changed=False, PCB_changed=False,
                  charging_enabled=False, physical_validation=False)
    (recovery / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
