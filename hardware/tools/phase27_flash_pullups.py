"""Exact metadata for four existing NOR pull-ups; no signal/PCB changes."""
import argparse
import hashlib
import json
from pathlib import Path
import phase27_resistor_parts as core

OUT=Path('D:/popcalc-offload/phase27-flash-pullups')
REFS={'R401':10000,'R402':10000,'R403':10000,'R407':47000}
PARTS={10000:'RC0603FR-0710KL',47000:'RC0603FR-0747KL'}
STATUS='ROUTINE PASSIVE SELECTION:1%0603 pull-up; value/net/PCB unchanged; power-state/strap/assembly qualification pending'


def configure():
    core.OUT=OUT
    core.BEFORE=OUT/'before'
    core.BASELINE_DIR=Path('D:/popcalc-offload/phase27-discharge-parts/electrical-audit')
    core.MANUFACTURER='Yageo'
    core.EXPECTED_SHEETS=1
    core.REF_VALUES=REFS
    core.PARTS_BY_OHMS=PARTS
    core.STATUS=STATUS


def prepare_specs():
    # Reuse verbatim, already reviewed manufacturer PDFs, not proposal choices.
    import phase27_resistor_specs as specs
    import shutil
    OUT.mkdir(parents=True,exist_ok=True)
    for value,mpn in PARTS.items():
        source=Path('D:/popcalc-offload/phase27-resistor-parts')/(mpn+'.pdf') if value==10000 else Path('D:/popcalc-offload/phase27-key-pullups/YAGEO-RC0603FR-0747KL.pdf')
        dest=OUT/(mpn+'.pdf')
        if dest.exists():
            assert dest.read_bytes()==source.read_bytes()
        else:
            shutil.copy2(source,dest)
    specs.OUT=OUT
    data=[specs.fetch((mpn,('10 kOhms' if value==10000 else '47 kOhms',value))) for value,mpn in PARTS.items()]
    assert all(x['verified'] for x in data)
    (OUT/'manufacturer-specs.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    conn=json.loads((core.BASELINE_DIR/'connectivity.json').read_text())
    expected={'R401':'FLASH_CS_N','R402':'/Storage and expansion/NOR_WP_N',
              'R403':'/Storage and expansion/NOR_HOLD_N','R407':'FLASH_MISO'}
    rows=[]
    for ref,value in REFS.items():
        assert conn[ref]['pins']=={'1':'+3V3','2':expected[ref]}
        rmin=value*.99*(1-100e-6*45)
        rows.append({'ref':ref,'screen_voltage_V':5.5,'Rmin_ohm':rmin,
                     'max_low_current_A':5.5/rmin,'max_dissipation_W':5.5**2/rmin})
        assert rows[-1]['max_dissipation_W']<.1
    (OUT/'normal-load-screen.json').write_text(json.dumps({
        'rows':rows,'voltage_is_assumed_screen_not_rail_or_fault_rating':True,
        'scope':'25..70C resistor drift plus1% tolerance; no transient or GPIO/backfeed proof',
        'physical_tested':False,'PCB_changed':False},indent=2),encoding='utf8')


def verify_boms():
    import phase27_bom_reconcile as bom
    connection=json.loads((OUT/'electrical-audit/connectivity.json').read_text())
    results=[]
    for name in core.BOMS:
        raw=(core.ROOT/name).read_bytes()
        columns,rows=bom.parse(raw)
        expected=bom.additions(connection,columns)
        for row in expected:
            ref=row['reference']
            if ref in REFS:
                row.update(manufacturer_part_number=PARTS[REFS[ref]],
                           datasheet=core.url(ref),verification_status=STATUS)
        bom.validate(rows,connection,expected)
        # Preserve the complete193-row prefix predating the flash BOM repair.
        assert raw.startswith((bom.OUT/'before'/name).read_bytes())
        results.append({'path':name,'rows':len(rows),'sha256':core.digest(core.ROOT/name)})
    (OUT/'bom-coverage.json').write_text(json.dumps({'BOMs':results,
        'production_refs':198,'external_placeholders':5,'unselected_flash_passives':5,
        'prior193_rows_byte_preserved':True,'procurement_release':False},indent=2),encoding='utf8')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--prepare-specs',action='store_true')
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    configure()
    if args.prepare_specs:
        prepare_specs()
    elif args.apply:
        # Explicitly bind current reconciled BOMs before the metadata change.
        import phase27_bom_reconcile
        phase27_bom_reconcile.main()
        core.apply()
    else:
        core.verify()
        verify_boms()
