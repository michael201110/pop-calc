"""Generate a reference-level procurement review from the fresh native netlist.

This deliberately does not guess MPNs from resistor values or promote proposal
parts into a production BOM. Re-run the electrical audit if production changed.
"""
from pathlib import Path
import csv
import hashlib
import json
import sys
import sexpdata as sx

R = Path(__file__).resolve().parents[2]
POWER_ANNOTATIONS = '--power-annotations' in sys.argv
FLASH_SERIES = '--flash-series' in sys.argv or POWER_ANNOTATIONS
FLASH_PULLUPS = '--flash-pullups' in sys.argv or FLASH_SERIES
DISCHARGE_PARTS = '--discharge-parts' in sys.argv or FLASH_PULLUPS
RESISTOR_PARTS = '--resistor-parts' in sys.argv or DISCHARGE_PARTS
KEY_PULLUPS = '--key-pullups' in sys.argv or RESISTOR_PARTS
V = Path('D:/popcalc-offload/phase27-flash-pullups/electrical-audit') if FLASH_PULLUPS else Path('D:/popcalc-offload/phase27-discharge-parts/electrical-audit') if DISCHARGE_PARTS else Path('D:/popcalc-offload/phase27-resistor-parts/electrical-audit') if RESISTOR_PARTS else Path('D:/popcalc-offload/phase27-key-pullups/electrical-audit') if KEY_PULLUPS else R / ('hardware/validation/phase27-j1-approved' if '--approved-j1' in sys.argv else
         'hardware/validation/phase27-current' if '--current' in sys.argv else
         'hardware/validation/phase27-electrical')
if FLASH_SERIES: V = Path('D:/popcalc-offload/phase27-flash-series/electrical-audit')
if POWER_ANNOTATIONS: V = Path('D:/popcalc-offload/phase27-power-annotations/electrical-audit')
tag = lambda x: str(x[0]) if isinstance(x, list) and x else ''
one = lambda x, key: next(y for y in x if tag(y) == key)
baseline = json.loads((V / 'source-after.json').read_text())
for name, digest in baseline.items():
    assert hashlib.sha256((R / name).read_bytes()).hexdigest() == digest, 'Stale electrical audit: ' + name
root = sx.loads((V / 'production.net').read_text(encoding='utf8'))
rows = []
for component in one(root, 'components')[1:]:
    ref = one(component, 'ref')[1]
    fields = {one(f, 'name')[1]: f[2] if len(f) > 2 else ''
        for block in component if tag(block) == 'fields' for f in block[1:] if tag(f) == 'field'}
    footprint = next((x[1] for x in component if tag(x) == 'footprint'), '')
    status = 'COPPER TEST FEATURE; no separately purchased part' if ref.startswith('TP') else \
        'PART/FOOTPRINT SELECTION REQUIRED' if not footprint else \
        'SOURCE MPN PRESENT; full manufacturer/suffix/lot and release approval not established' if fields.get('MPN') else \
        'NO EXPLICIT MPN FIELD; do not order from value alone'
    if ref == 'J1' and ('--approved-j1' in sys.argv or KEY_PULLUPS):
        assert fields.get('MPN') == 'USB4105-GF-A'
        status = 'OWNER APPROVED CONNECTOR ONLY; physical mating/assembly and whole-port qualification pending'
    if KEY_PULLUPS and ref in {'R' + str(i) for i in range(20, 27)}:
        assert fields.get('MPN') == 'RC0603FR-0747KL'
        status = 'ROUTINE PASSIVE SELECTION; nominal value/net/footprint unchanged; assembly/physical qualification pending'
    if RESISTOR_PARTS:
        from phase27_resistor_parts import REF_VALUES, PARTS_BY_OHMS
        if ref in REF_VALUES:
            assert fields.get('MPN') == PARTS_BY_OHMS[REF_VALUES[ref]]
            status = 'ROUTINE PASSIVE SELECTION; nominal value/net/footprint unchanged; circuit/thermal/assembly qualification pending'
    if DISCHARGE_PARTS and ref in {'R43', 'R44', 'R45'}:
        assert fields.get('MPN') == 'CRCW0603100RFKEAHP'
        status = 'ROUTINE HP RESISTOR SELECTION; nominal100R/net/footprint unchanged; actual land/thermal/discharge timing qualification pending'
    if FLASH_PULLUPS:
        from phase27_flash_pullups import REFS, PARTS
        if ref in REFS:
            assert fields.get('MPN') == PARTS[REFS[ref]]
            status = 'ROUTINE NOR PULL-UP SELECTION; nominal value/net/footprint unchanged; strap/power-state/assembly qualification pending'
    if FLASH_SERIES:
        from phase27_flash_series import REFS, PARTS
        if ref in REFS:
            assert fields.get('MPN') == PARTS[REFS[ref]]
            status = 'ROUTINE NOR SERIES SELECTION; existing33R1%/net/footprint unchanged; SI tuning and assembly qualification pending'
    rows.append(dict(reference=ref, schematic_value=one(component, 'value')[1],
        explicit_MPN_field=fields.get('MPN', ''), assigned_footprint=footprint,
        source_datasheet_field=next((x[1] for x in component if tag(x) == 'datasheet'), fields.get('Datasheet', '')), procurement_review_status=status,
        price='UNKNOWN', released_for_order='NO',
        assembly_note='JP1 OPEN; no charge-enable shunt' if ref == 'JP1' else ''))
audit = json.loads((V / 'audit.json').read_text())
assert len(rows) == audit['production_components'] == len({r['reference'] for r in rows})
unassigned = sum(not r['assigned_footprint'] for r in rows)
assert unassigned == len(audit['native']['unassigned'])
path = V / 'prototype-parts-review.csv'
with path.open('w', encoding='utf8', newline='') as output:
    writer = csv.DictWriter(output, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
print(json.dumps(dict(rows=len(rows), explicit_MPN_fields=sum(bool(r['explicit_MPN_field']) for r in rows),
    unassigned_footprints=unassigned, output=str(path), production_modified=False, procurement_release=False)))
