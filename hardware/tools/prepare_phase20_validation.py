"""Expanded ERC only on separate copies, and native IDF partition revalidation."""
from pathlib import Path
import hashlib,json,shutil,struct,subprocess,sys
H=Path(__file__).resolve().parents[1];R=H.parent;V=H/'validation/phase20'
for label,source in [('before',V/'before'),('final',H)]:
    dest=V/('expanded-'+label);dest.mkdir(exist_ok=True)
    for p in [source/'popcalc.kicad_sch',source/'popcalc.kicad_pro',source/'fp-lib-table',source/'sym-lib-table',
              *list((source/'schematics').glob('*.kicad_sch')),*list((source/'libraries').rglob('*'))]:
        if p.is_file():
            t=dest/p.relative_to(source);t.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,t)
    p=dest/'popcalc.kicad_pro';d=json.loads(p.read_text())
    for key in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']:d['erc']['rule_severities'][key]='warning'
    p.write_text(json.dumps(d,indent=2)+'\n')
src=H/'rev1/proposals/phase19d/16mb-session-journal.csv'
gen=R/'.tools/idf/components/partition_table/gen_esp32part.py';binary=V/'partitions.bin'
subprocess.run([sys.executable,str(gen),'--flash-size','16MB',str(src),str(binary)],check=True)
subprocess.run([sys.executable,str(gen),str(binary),str(V/'partition-roundtrip.csv')],check=True)
b=binary.read_bytes();records=[]
for off in range(0,len(b),32):
    if b[off:off+2]!=b'\xaa\x50':break
    _,typ,sub,addr,size,name,flags=struct.unpack('<HBBII16sI',b[off:off+32]);name=name.split(b'\0')[0].decode()
    assert addr%4096==size%4096==0
    if typ==0:assert addr%65536==0
    records.append(dict(name=name,type=typ,subtype=sub,offset=addr,bytes=size,flags=flags))
assert len(records)==10
assert all(a['offset']+a['bytes']<=c['offset'] for a,c in zip(records,records[1:]))
assert records[-1]['offset']+records[-1]['bytes']==16*1024**2
assert next(r for r in records if r['name']=='session_data')['bytes']==524288
i=len(records)*32;assert b[i:i+2]==b'\xeb\xeb' and b[i+16:i+32]==hashlib.md5(b[:i]).digest()
(V/'partition-validation.json').write_text(json.dumps(dict(status='PASS',tool='Existing ESP-IDF6.1.0 gen_esp32part.py',
    source=str(src),source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),partitions=records,
    firmware_configuration_modified=False,security_enabled=False),indent=2)+'\n')
print('Prepared diagnostic copies and revalidated unchanged19D partition proposal.')
