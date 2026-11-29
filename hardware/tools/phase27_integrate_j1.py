"""Apply the owner's connector-only approval, with exact recoverable backups.

One-shot production metadata change; never loads or saves the PCB.
"""
from pathlib import Path
import csv
import hashlib
import io
import json
import shutil
import sexpdata as sx

R = Path(__file__).resolve().parents[2]
BACKUP = Path(r'D:\popcalc-offload\phase27-j1-approved\before')
LAND = 'Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal'
DRAWING = 'https://gct.co/files/drawings/usb4105.pdf'
SCHEMATIC = R / 'hardware/schematics/usb.kicad_sch'
FILES = [SCHEMATIC, R / 'hardware/rev1/bom.csv', R / 'hardware/docs/prototype-bom.csv']
tag = lambda x: str(x[0]) if isinstance(x, list) and x else ''


def main():
    assert not BACKUP.exists(), 'Recovery directory already exists; inspect rather than overwrite.'
    baseline = json.loads((R / 'hardware/validation/phase27-current/source-after.json').read_text())
    for name, digest in baseline.items():
        assert hashlib.sha256((R / name).read_bytes()).hexdigest() == digest, name
    raw = SCHEMATIC.read_bytes()
    text = raw.decode('utf8')
    # Limit replacements to this existing instance; no S-expression reserialization.
    marker = '(uuid "af087c26-a8ff-50f5-a4d7-d51a5bbe507c")'
    index = text.index(marker)
    start = text.rfind('\t(symbol', 0, index)
    end = text.index('\n\t(symbol', index)
    old = text[start:end]
    new = old
    for name, before, after in [('Value', 'USB-C 16P (MPN TBD)', 'USB4105-GF-A'),
                                ('Footprint', '', LAND),
                                ('Datasheet', 'https://www.usb.org/sites/default/files/documents/usb_type-c.zip', DRAWING)]:
        needle = f'(property "{name}" "{before}"'
        assert new.count(needle) == 1
        new = new.replace(needle, f'(property "{name}" "{after}"', 1)
    assert '(property "MPN"' not in old
    props = ''.join(f'\n\t\t(property "{name}" "{value}" (at 63.5 88.9 0) (effects (font (size 1 1))) (hide yes))'
                    for name, value in [('MPN', 'USB4105-GF-A'), ('Manufacturer', 'GCT')])
    new = new.replace('\n\t\t(pin "A1"', props + '\n\t\t(pin "A1"', 1)
    old_tree, new_tree = sx.loads(old), sx.loads(new)
    structural = lambda tree: [x for x in tree if tag(x) != 'property']
    assert structural(old_tree) == structural(new_tree), 'Unexpected instance geometry/pin/UUID change'
    replacements = {SCHEMATIC: (text[:start] + new + text[end:]).encode('utf8')}
    for path in FILES[1:]:
        original = path.read_bytes()
        rows = list(csv.DictReader(io.StringIO(original.decode('utf8'))))
        row = next(x for x in rows if x['reference'] == 'J1')
        assert row['description'] == 'USB-C 16P (MPN TBD)' and not row['footprint']
        row.update(description='USB-C USB2 16P GCT USB4105-GF-A', manufacturer_part_number='USB4105-GF-A',
                   footprint=LAND, datasheet=DRAWING,
                   verification_status='OWNER APPROVED CONNECTOR ONLY; manufacturer B4 land/pin checks passed; physical fit and whole-port qualification pending')
        # Preserve all other lines and newline convention exactly.
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=list(row), lineterminator='')
        writer.writerow(row)
        lines = original.splitlines(keepends=True)
        matches = [i for i, line in enumerate(lines) if line.startswith(b'J1,')]
        assert len(matches) == 1
        i = matches[0]
        ending = b'\r\n' if lines[i].endswith(b'\r\n') else b'\n'
        lines[i] = stream.getvalue().encode('utf8') + ending
        replacements[path] = b''.join(lines)
    BACKUP.mkdir(parents=True)
    for path in FILES:
        dest = BACKUP / path.relative_to(R)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
        assert dest.read_bytes() == path.read_bytes()
    shutil.copytree(R / 'hardware/validation/phase27-current', BACKUP / 'electrical-audit')
    (BACKUP / 'protected-before.json').write_text(json.dumps(baseline, indent=2) + '\n')
    for path, content in replacements.items():
        path.write_bytes(content)
    assert hashlib.sha256((R / 'hardware/popcalc.kicad_pcb').read_bytes()).hexdigest() == baseline['hardware/popcalc.kicad_pcb']
    print('Applied connector-only metadata; exact originals and audit preserved at', BACKUP)


if __name__ == '__main__':
    main()
