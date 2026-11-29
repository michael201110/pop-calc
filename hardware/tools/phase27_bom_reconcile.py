"""Recover ten omitted, already drawn flash references in both production BOMs.

No part is inferred from a passive value or copied from the isolated proposal.
No schematic/PCB data changes. Existing BOM bytes are retained as a prefix.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
BASELINE=Path('D:/popcalc-offload/phase27-discharge-parts/electrical-audit')
OUT=Path('D:/popcalc-offload/phase27-bom-reconcile')
BOMS=['hardware/rev1/bom.csv','hardware/docs/prototype-bom.csv']
MISSING={'U401','C401','C402',*['R'+str(i) for i in range(401,408)]}
EXTERNAL={'EXT_ANT','EXT_CAMERA','EXT_LCD','EXT_LCD_MATE','EXT_PACK'}
DESCRIPTIONS={'J1':'USB-C USB2 16P GCT USB4105-GF-A'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse(raw):
    reader=csv.DictReader(io.StringIO(raw.decode('utf8')))
    assert reader.fieldnames and len(reader.fieldnames)==len(set(reader.fieldnames)), 'Duplicate/missing CSV header'
    rows=list(reader)
    assert len(rows)==len({r['reference'] for r in rows}), 'Duplicate BOM reference'
    assert all(set(r)==set(reader.fieldnames) and None not in r.values() for r in rows), 'Malformed row'
    return reader.fieldnames,{r['reference']:r for r in rows}


def additions(connection,columns):
    result=[]
    assert connection['U401']['value']=='W25Q512JVEIM'
    for ref in sorted(MISSING):
        item=connection[ref]
        row={k:'' for k in columns}
        row.update(reference=ref,quantity='1',description=item['value'],footprint=item['footprint'],
                   supplier='Manufacturer/distributor RFQ; no order',indicative_unit_price='UNKNOWN',
                   availability='NOT CONFIRMED',approved_alternatives='NONE APPROVED',board='main',
                   verification_status='DRAWN IN PRODUCTION; exact passive MPN unselected; proposal candidates not adopted')
        if ref=='U401':
            row.update(manufacturer_part_number=item['value'],
                       verification_status='SOURCE DEVICE VALUE:W25Q512JVEIM; electrical/physical/assembly release pending')
        result.append(row)
    return result


def validate(rows,connection,expected_new):
    assert set(rows)==set(connection)|EXTERNAL, 'Missing production ref or unexpected BOM-only object'
    for ref,item in connection.items():
        assert rows[ref]['description']==DESCRIPTIONS.get(ref,item['value']), ('Value mismatch',ref)
        assert rows[ref]['footprint']==item['footprint'], ('Footprint mismatch',ref)
        assert rows[ref]['quantity']=='1', ('Quantity mismatch',ref)
        if ref=='J1':
            assert item['value']==rows[ref]['manufacturer_part_number']=='USB4105-GF-A'
    for row in expected_new:
        assert rows[row['reference']]==row, ('Unreviewed flash BOM metadata',row['reference'])


def main(apply=False):
    protected=json.loads((BASELINE/'source-after.json').read_text())
    assert all(sha(ROOT/p)==h for p,h in protected.items()), 'Stale schematic baseline'
    connection=json.loads((BASELINE/'connectivity.json').read_text())
    assert len(connection)==198
    plans=[]
    if apply:
        assert not (OUT/'before').exists(), 'One-shot: recovery already exists; run verify'
        for name in BOMS:
            raw=(ROOT/name).read_bytes()
            columns,rows=parse(raw)
            assert set(connection)-set(rows)==MISSING
            assert set(rows)-set(connection)==EXTERNAL
            new=additions(connection,columns)
            stream=io.StringIO(newline='')
            newline='\r\n' if b'\r\n' in raw else '\n'
            assert raw.endswith(newline.encode())
            writer=csv.DictWriter(stream,fieldnames=columns,lineterminator=newline)
            writer.writerows(new)
            candidate=raw+stream.getvalue().encode('utf8')
            _,updated=parse(candidate)
            validate(updated,connection,new)
            plans.append((name,raw,candidate))
        # Both complete candidates validate before any working file is written.
        for name,raw,candidate in plans:
            dest=OUT/'before'/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(raw)
        for name,raw,candidate in plans:
            (ROOT/name).write_bytes(candidate)
    checks=[]
    for name in BOMS:
        previous=(OUT/'before'/name).read_bytes()
        current=(ROOT/name).read_bytes()
        columns,old=parse(previous)
        _,rows=parse(current)
        validate(rows,connection,additions(connection,columns))
        assert current.startswith(previous), 'Existing BOM bytes changed'
        assert set(rows)-set(old)==MISSING
        assert all(rows[ref]==row for ref,row in old.items())
        checks.append({'path':name,'old_rows':len(old),'current_rows':len(rows),
                       'sha256':sha(ROOT/name),'before_sha256':sha(OUT/'before'/name),
                       'all_existing_rows_byte_preserved':True,'all_198_production_refs_present':True})
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    report={'status':'PASS:production reference coverage restored; not procurement release',
            'tool_sha256':sha(Path(__file__)),
            'production_refs':198,'external_placeholders':sorted(EXTERNAL),'added_refs':sorted(MISSING),
            'added_passives_without_approved_exact_MPN':sorted(MISSING-{'U401'}),
            'boms':checks,'production_source_hashes':protected,
            'circuit_PCB_or_part_selection_changed':False,'manufacturing_release':False,
            'limits':['Both BOMs contain five external placeholders, not purchased qualified parts',
                      'Passive MPNs in the isolated flash proposal are not automatically approved',
                      'U401 MPN copies exact existing schematic device value, not a new selection',
                      'Price, stock, lifecycle, physical fit and electrical qualification remain separate']}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--apply',action='store_true')
    main(parser.parse_args().apply)
