"""Record the documented GT911 touchscreen target in both BOMs, without CAD edits."""
import csv
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
H = ROOT / 'hardware'


def main():
    evidence = Path('D:/popcalc-offload/touch-display-selection-20261026')
    evidence.mkdir(parents=True, exist_ok=False)
    boms = [H / 'rev1/bom.csv', H / 'docs/prototype-bom.csv']
    protected = [H / 'popcalc.kicad_pcb', H / 'popcalc.kicad_sch',
                 *sorted((H / 'schematics').glob('*.kicad_sch'))]
    hashes = lambda: {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    before = hashes()
    original = {p: p.read_bytes() for p in boms}
    changes = []
    try:
        for index, path in enumerate(boms):
            shutil.copy2(path, evidence / f'{index}-bom-before.csv')
            with path.open(encoding='utf8', newline='') as stream:
                reader = csv.DictReader(stream)
                fields, rows = reader.fieldnames, list(reader)
            matches = [r for r in rows if r['reference'] == 'EXT_LCD']
            assert len(matches) == 1
            row = matches[0]
            assert '8N20' in row['manufacturer_part_number']
            previous = dict(row)
            row.update(description='3.5 inch 480x800 MIPI DSI display with bonded GT911 capacitive touch',
                       manufacturer_part_number='TFT-H035B22WVIST7C20 V3-1 (engineering target; supplied revision unconfirmed)',
                       supplier='HOTHMI manufacturer shop; capacitive option; exact revision must be confirmed',
                       indicative_unit_price='USD26 historical capacitive-option listing; not a quotation',
                       availability='Exact part/revision stock not confirmed',
                       datasheet='https://www.hothmi.com/wp-content/uploads/2026/06/hothmi-3.5-inch-sunlight-readable-tft-mipi-st7701s.pdf',
                       verification_status='Engineering target selected for touchscreen requirement; exact supplier revision, mechanical fit, power/backlight maxima, reset sequencing and ESP32-P4 operation remain unverified',
                       approved_alternatives='Previous non-touch 8N20 does not satisfy current primary-touch requirement')
            with path.open('w', encoding='utf8', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)
            with path.open(encoding='utf8', newline='') as stream:
                assert list(csv.DictReader(stream)) == rows
            changes.append(dict(path=str(path.relative_to(ROOT)), before=previous, after=dict(row)))
        assert before == hashes(), 'Schematic or PCB changed'
        result = dict(changes=changes, protected_hashes=before, schematic_changed=False,
                      PCB_changed=False, exact_revision_stock_confirmed=False,
                      mechanical_fit_verified=False, physical_test=False, charging_enabled=False)
        (evidence / 'result.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
        print(json.dumps(result, indent=2))
    except Exception:
        for p, data in original.items():
            p.write_bytes(data)
        raise


if __name__ == '__main__':
    main()
