"""Exact metadata for existing33R NOR series parts; no SI/routing qualification."""
import argparse
import csv
import json
from pathlib import Path
import phase27_resistor_parts as core

OUT=Path('D:/popcalc-offload/phase27-flash-series')
REFS={'R404':33,'R405':33,'R406':33}
PARTS={33:'RC0603FR-0733RL'}
STATUS='ROUTINE PASSIVE SELECTION:33R1%0603; value/net/PCB unchanged; SI tuning and assembly qualification pending'


def configure():
    core.OUT=OUT;core.BEFORE=OUT/'before'
    core.BASELINE_DIR=Path('D:/popcalc-offload/phase27-flash-pullups/electrical-audit')
    core.MANUFACTURER='Yageo';core.EXPECTED_SHEETS=1
    core.REF_VALUES=REFS;core.PARTS_BY_OHMS=PARTS;core.STATUS=STATUS


def prepare():
    import phase27_resistor_specs as specs
    OUT.mkdir(parents=True,exist_ok=True)
    specs.OUT=OUT
    result=specs.fetch(('RC0603FR-0733RL',('33 Ohms',33)))
    assert result['verified'],result
    (OUT/'manufacturer-specs.json').write_text(json.dumps([result],indent=2),encoding='utf8')
    conn=json.loads((core.BASELINE_DIR/'connectivity.json').read_text())
    expected={'R404':{'1':'FLASH_CLK','2':'/Storage and expansion/NOR_CLK'},
              'R405':{'1':'FLASH_MOSI','2':'/Storage and expansion/NOR_MOSI'},
              'R406':{'1':'/Storage and expansion/NOR_MISO','2':'FLASH_MISO'}}
    assert all(conn[r]['pins']==pins and conn[r]['value']=='33R 1% SI series' for r,pins in expected.items())
    (OUT/'application-review.json').write_text(json.dumps(dict(
        exact_source_connections=expected,source_value_ohm=33,MPN=PARTS[33],
        role='Existing series elements on CLK, MOSI and MISO; NOT aCS series resistor.',
        package_max_mm=[1.7,.9,.55],resistance_tolerance_fraction=.01,
        rated_power_W_at70C=.1,
        limits=['Value retained as drawn; no measured edge-rate/impedance or driver output model supplied.',
                'R406 lies on flashDO-to-moduleMISO path; placement must follow the actual signal source, not copy CLK routing.',
                'Do not infer75V operating allowance at33R: power-limited voltage is sqrt(P*R).',
                'GPIO short/fault power and pulse behaviour are not qualified by nominal part selection.',
                'Stock IPC land and reflow/hand assembly remain separate fabrication checks.'],
        SI_qualified=False,PCB_changed=False,physical_tested=False),indent=2),encoding='utf8')


def verify():
    core.verify()
    conn=json.loads((OUT/'electrical-audit/connectivity.json').read_text())
    records=[]
    for name in core.BOMS:
        with (core.ROOT/name).open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
        byref={r['reference']:r for r in rows}
        assert len(rows)==len(byref)==203 and len(conn)==198
        assert set(conn)<=set(byref) and len(set(byref)-set(conn))==5
        assert all(byref[r]['manufacturer_part_number']==PARTS[REFS[r]] for r in REFS)
        assert not byref['C401']['manufacturer_part_number'] and not byref['C402']['manufacturer_part_number']
        records.append(dict(path=name,rows=203,source_refs=198,external_placeholders=5,
                            unselected_flash_passives=['C401','C402'],sha256=core.digest(core.ROOT/name)))
    (OUT/'bom-coverage.json').write_text(json.dumps(records,indent=2),encoding='utf8')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--prepare-specs',action='store_true')
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args();configure()
    if args.prepare_specs:prepare()
    elif args.apply:core.apply()
    else:verify()
