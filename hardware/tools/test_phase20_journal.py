"""Fault-injection tests for REVIEW ONLY host NOR reference; no device execution."""
from pathlib import Path
import importlib.util,json,struct,zlib
R=Path(__file__).resolve().parents[2]
p=R/'hardware/rev1/proposals/phase20/session_journal_reference.py'
spec=importlib.util.spec_from_file_location('reference',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
checks=0
def check(value):
    global checks
    assert value;checks+=1
def raises(kind,fn):
    global checks
    try:fn()
    except kind:checks+=1
    else:raise AssertionError('expected '+kind.__name__)
f=m.Nor();j=m.Journal(f);raises(m.Missing,j.load)
old=b'opaque existing session journal: exact=1/3, sqrt(2)'
j.save(old);check(m.Journal(m.Nor(f.data)).load()==old)
j.save(b'newer');check(j.load()==b'newer')
payload=bytes(range(256))*128;check(len(payload)==m.MAX_PAYLOAD)
# Every operation-prefix is a restart point. Progressively applying one plan
# covers all prefix cuts without repeatedly replaying it (including all sectors).
ops=j.plan(payload);prefix_cases=0;partial_cases=0
for op in ops:
    check(m.Journal(m.Nor(f.data)).load()==b'newer');prefix_cases+=1
    kind,off,data=op
    # A torn write/erase is NOT assumed atomic, including the commit record.
    if kind=='erase':pieces=(1,1024,4095);size=4096
    elif off% m.SLOT in (0,m.COMMIT_AT):pieces=range(1,16);size=16
    else:pieces=(1,7,15) if off % m.SLOT==m.HEADER else ();size=16
    original=f.data[off:off+size]
    for cut in pieces:
        if kind=='erase':f.data[off:off+cut]=b'\xff'*cut
        else:f.data[off:off+cut]=data[:cut]
        check(m.Journal(m.Nor(f.data)).load()==b'newer');partial_cases+=1
        f.data[off:off+size]=original
    j.apply(op)
check(j.load()==payload);check(m.Journal(m.Nor(f.data)).load()==payload)
# Bounded malformed data never becomes an allocation request.
raises(ValueError,lambda:j.save(b'x'*(m.MAX_PAYLOAD+1)));check(j.load()==payload)
raises(m.StorageError,lambda:f.program(3,b'0'*16))
raises(m.StorageError,lambda:f.erase(1))
f.available=False;raises(m.StorageError,j.load);raises(m.StorageError,lambda:j.save(b'test'));f.available=True
check(j.load()==payload)
# Corrupt current payload: recover prior record, not a silent empty calculator.
records,_,_=j.scan();_,slot,_=records[-1];f.data[slot*m.SLOT+m.HEADER]^=1;check(j.load()==b'newer')
# Invalid length and missing commit are rejected even if header checksum is valid.
base=slot*m.SLOT;prefix=struct.pack('<8sHHQII',m.MAGIC,m.VERSION,m.HEADER,3,0xffffffff,0)
f.data[base:base+32]=prefix+struct.pack('<I',zlib.crc32(prefix));check(j.load()==b'newer')
# Future committed schema preserves a readable older record and blocks writes.
prefix=struct.pack('<8sHHQII',m.MAGIC,2,m.HEADER,3,0,0)
f.data[base:base+32]=prefix+struct.pack('<I',zlib.crc32(prefix));check(j.load()==b'newer')
raises(m.Unsupported,lambda:j.save(b'must not overwrite future schema'))
# Full log rotates old slots, keeps newest, and balances sector erasure.
g=m.Nor();k=m.Journal(g)
for n in range(40):k.save(str(n).encode());check(k.load()==str(n).encode())
check(len(k.scan()[0])==8);check(max(g.erases)-min(g.erases)<=1)
# Exercise interrupted recycling of a NONEMPTY old slot, not just first-use erasure.
for op in k.plan(b'40'):
    check(m.Journal(m.Nor(g.data)).load()==b'39');prefix_cases+=1
    if op[0]=='erase':
        off=op[1];old_sector=g.data[off:off+4096]
        for cut in (1,1024,4095):
            g.data[off:off+cut]=b'\xff'*cut
            check(m.Journal(m.Nor(g.data)).load()==b'39');partial_cases+=1
            g.data[off:off+4096]=old_sector
    k.apply(op)
check(k.load()==b'40')
for i in range(m.SLOTS):g.data[i*m.SLOT+m.HEADER]^=1
raises(m.Corrupt,k.load)
h=m.Nor();l=m.Journal(h);l.save(b'a'*m.MAX_PAYLOAD);l.save(b'b'*m.MAX_PAYLOAD)
check(l.load()==b'b'*m.MAX_PAYLOAD);check(len(l.scan()[0])==2)
# Generation overflow fails before erasing any record.
records,_,_=l.scan();_,slot,_=records[-1];base=slot*m.SLOT
prefix=struct.pack('<8sHHQII',m.MAGIC,m.VERSION,m.HEADER,2**64-1,m.MAX_PAYLOAD,zlib.crc32(b'b'*m.MAX_PAYLOAD))
h.data[base:base+32]=prefix+struct.pack('<I',zlib.crc32(prefix))
h.data[base+m.COMMIT_AT:base+m.COMMIT_AT+16]=m.COMMIT+struct.pack('<Q',2**64-1)
old_flash=bytes(h.data);raises(m.StorageError,lambda:l.save(b'overflow'));check(bytes(h.data)==old_flash)
result=dict(status='PASS',scope='Host NOR model and review-only adapter; not ESP-IDF, encryption or physical flash validation',
 assertions=checks,power_cut_operation_prefixes=prefix_cases,torn_operation_cases=partial_cases,
 max_payload_bytes=m.MAX_PAYLOAD,partition_bytes=m.SLOT*m.SLOTS,erase_sector=4096,write_alignment=16,
 production_backend_implemented=False,firmware_modified=False)
(R/'hardware/validation/phase20/journal-tests.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
