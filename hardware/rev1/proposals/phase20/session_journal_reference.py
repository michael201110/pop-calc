"""REVIEW ONLY host reference for a bounded raw session journal.

Not a firmware backend, flash-encryption implementation or approved format.
Opaque bytes preserve the existing SessionJournal framing/exact representations.
NOR model exposes erase/program granules for deterministic power-cut tests.
"""
import struct,zlib
SLOT=65536
SLOTS=8
MAX_PAYLOAD=32768
HEADER=64
COMMIT_AT=HEADER+MAX_PAYLOAD
MAGIC=b'PC20JNL\0'
COMMIT=b'COMMIT20'
VERSION=1
FORMAT=struct.Struct('<8sHHQIII')

class StorageError(Exception):pass
class Corrupt(StorageError):pass
class Unsupported(StorageError):pass
class Missing(StorageError):pass

class Nor:
    def __init__(self,data=None):
        self.data=bytearray(b'\xff'*(SLOT*SLOTS) if data is None else data)
        if len(self.data)!=SLOT*SLOTS:raise ValueError('partition extent')
        self.available=True
        self.erases=[0]*(SLOT*SLOTS//4096)
    def read(self,off,size):
        if not self.available:raise StorageError('unavailable')
        if off<0 or size<0 or off+size>len(self.data):raise StorageError('extent')
        return bytes(self.data[off:off+size])
    def erase(self,off):
        if not self.available:raise StorageError('unavailable')
        if off%4096 or off<0 or off+4096>len(self.data):raise StorageError('erase alignment/extent')
        self.data[off:off+4096]=b'\xff'*4096;self.erases[off//4096]+=1
    def program(self,off,data):
        old=self.read(off,len(data))
        if off%16 or len(data)%16:raise StorageError('program alignment')
        if any((a&b)!=b for a,b in zip(old,data)):raise StorageError('not erased')
        self.data[off:off+len(data)]=data

class Journal:
    def __init__(self,flash):self.flash=flash
    def scan(self):
        records=[];damaged=False;future=False
        for i in range(SLOTS):
            off=i*SLOT;raw=self.flash.read(off,HEADER)
            if raw==b'\xff'*HEADER:continue
            damaged=True
            magic,version,hsize,gen,length,crc,hcrc=FORMAT.unpack(raw[:FORMAT.size])
            if magic!=MAGIC or hsize!=HEADER or zlib.crc32(raw[:28])!=hcrc:continue
            if gen==0:continue
            end=self.flash.read(off+COMMIT_AT,16)
            if end!=COMMIT+struct.pack('<Q',gen):continue
            if version!=VERSION:future=True;continue
            if length>MAX_PAYLOAD:continue
            data=self.flash.read(off+HEADER,length)
            if zlib.crc32(data)!=crc:continue
            records.append((gen,i,data))
        return sorted(records),damaged,future
    def load(self):
        records,damaged,future=self.scan()
        if not records:
            if future:raise Unsupported('no readable version')
            if damaged:raise Corrupt('no valid committed record')
            raise Missing('empty partition')
        return records[-1][2]
    def plan(self,payload):
        if len(payload)>MAX_PAYLOAD:raise ValueError('session too large')
        records,_,future=self.scan()
        if future:raise Unsupported('refuse writes over future committed schema')
        gen=records[-1][0]+1 if records else 1
        if gen>2**64-1:raise StorageError('generation exhausted')
        latest=records[-1][1] if records else -1
        present={r[1] for r in records}
        target=next((i for i in range(SLOTS) if i not in present),records[0][1] if records else 0)
        if target==latest:raise StorageError('would erase current record')
        off=target*SLOT
        prefix=struct.pack('<8sHHQII',MAGIC,VERSION,HEADER,gen,len(payload),zlib.crc32(payload))
        hdr=prefix+struct.pack('<I',zlib.crc32(prefix));hdr+=b'\xff'*(HEADER-len(hdr))
        padded=payload+b'\xff'*((-len(payload))%16)
        ops=[('erase',off+n,b'') for n in range(0,SLOT,4096)]
        for base,data in [(off,hdr),(off+HEADER,padded)]:
            ops += [('program',base+n,data[n:n+16]) for n in range(0,len(data),16)]
        ops.append(('program',off+COMMIT_AT,COMMIT+struct.pack('<Q',gen)))
        return ops
    def apply(self,op):
        kind,off,data=op
        if kind=='erase':self.flash.erase(off)
        elif kind=='program':self.flash.program(off,data)
        else:raise ValueError('operation')
    def save(self,payload):
        for op in self.plan(payload):self.apply(op)
        if self.load()!=payload:raise StorageError('verification failed')
