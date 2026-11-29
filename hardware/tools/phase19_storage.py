"""Append the selected microSD endpoint without regenerating any existing sheet.

Use system Python. PCB is intentionally not synchronised/placed/routed here.
"""
from kicad_native import *
import hashlib

V=ROOT/'validation/phase19/schematic-closure'
path=ROOT/'schematics/storage.kicad_sch'
data=sx.loads(path.read_text(encoding='utf8'))
assert not any(tag(x)=='symbol' and any(tag(y)=='property' and y[1]=='Reference' and y[2]=='J5' for y in x) for x in data), 'Already applied'
before=hashlib.sha256((ROOT/'popcalc.kicad_pcb').read_bytes()).hexdigest()

# Copy the standard single contact-detect microSD symbol, using manufacturer's
# actual pad identifiers. CD closes to P6/VSS when inserted, not to DAT3.
symbol=copy.deepcopy(library('Connector:Micro_SD_Card_Det1'))
symbol[1]='popcalc:MEM2085_00_115_00_A'
for sub in children(symbol,'symbol'):
    sub[1]=str(sub[1]).replace('Micro_SD_Card_Det1','MEM2085_00_115_00_A')
    for pin in children(sub,'pin'):
        number=one(pin,'number');number[1]='CD' if number[1]=='9' else 'GND' if number[1]=='SH' else 'P'+number[1]
for prop_ in children(symbol,'property'):
    if prop_[1]=='Value':prop_[2]='MEM2085-00-115-00-A'
    if prop_[1]=='Footprint':prop_[2]=''
    if prop_[1]=='Datasheet':prop_[2]='https://gct.co/files/drawings/mem2085.pdf'
cache[symbol[1]]=symbol
libpath=ROOT/'libraries/symbols/popcalc.kicad_sym'
lib=sx.loads(libpath.read_text(encoding='utf8'))
assert not any(tag(x)=='symbol' and x[1]=='MEM2085_00_115_00_A' for x in lib)
saved=copy.deepcopy(symbol);saved[1]='MEM2085_00_115_00_A';lib.append(saved)
libpath.write_text(sx.dumps(lib)+'\n',encoding='utf8')

W=Sheet('storage','Storage and expansion',8);W.count=19000
W.component(symbol[1],'J5','GCT MEM2085-00-115-00-A',152.4,83.82,
    {'P1':'SD_D2','P2':'SD_D3','P3':'SD_CMD','P4':'+3V3','P5':'SD_CLK','P6':'GND',
     'P7':'SD_D0','P8':'SD_D1','CD':'EXP_GPIO','GND':'GND'},
    footprint='',mpn='MEM2085-00-115-00-A',refpos=(139.7,58.42))
for ref,x,y,net in [('R46',223.52,76.2,'SD_CMD'),('R47',254,76.2,'SD_D0'),
    ('R48',284.48,76.2,'SD_D1'),('R49',314.96,76.2,'SD_D2'),
    ('R50',345.44,76.2,'SD_D3'),('R51',223.52,119.38,'EXP_GPIO')]:
    W.component('Device:R',ref,'10k 1%',x,y,{'1':'+3V3','2':net},footprint='Resistor_SMD:R_0603_1608Metric')
for ref,x,value,fp in [('C22',264.16,'100nF 10V X7R','Capacitor_SMD:C_0603_1608Metric'),
    ('C23',307.34,'10uF 10V X5R','Capacitor_SMD:C_0805_2012Metric')]:
    W.component('Device:C',ref,value,x,119.38,{'1':'+3V3','2':'GND'},footprint=fp)

# Reuse the existing design's ST two-channel protection type, not a new
# independently selected family. These are an engineering circuit proposal;
# physical ESD/clamp/rail-injection and signal integrity remain unqualified.
for ref,x,a,b in [('U7',116.84,'SD_CMD','SD_D0'),('U8',208.28,'SD_CLK','SD_D1'),('U9',299.72,'SD_D2','SD_D3')]:
    W.component('Power_Protection:USBLC6-2SC6',ref,'USBLC6-2SC6',x,205.74,
        {'1':a,'6':a,'3':b,'4':b,'2':'GND','5':'+3V3'},
        footprint='Package_TO_SOT_SMD:SOT-23-6',mpn='USBLC6-2SC6',refpos=(x-10.16,190.5))
W.text('MICROSD ELECTRICAL ENDPOINT | initial firmware mode: native SDMMC 1-bit, 20MHz maximum until measured.\nAll DAT0-3 and CMD have 10k pull-ups, including lines unused in 1-bit mode. CLK has no pull-up.\nExisting GPIO39-44 wiring retained: 1-bit firmware must drive CLK/CMD/DAT0 only.\nSocket CD (not DAT3) closes to P6/GND on insertion; EXP_GPIO / P4 GPIO53 is now SD card detect, active LOW.\n+3V3 powers card continuously; no card power switching or exam isolation claimed.\nVerify GPIO39-48 IO-domain supply/firmware sequencing before enabling host signals. No 1.8V/UHS mode.\nJ5 exact footprint remains pending manufacturer land transcription; do not substitute another socket footprint.\nST protection repeats existing U3 family; validate connector-side short returns, rail injection and SI on hardware.',76.2,248.92,1.05)

# Preserve existing power symbols, hierarchical pins, wiring and all UUIDs.
libs=one(data,'lib_symbols')
for name,definition in W.libs.items():
    if not any(tag(x)=='symbol' and x[1]==name for x in libs):libs.append(definition)
for x in data:
    if tag(x)=='text' and 'no microSD connector' in x[1]:
        x[1]='PHASE19: selected GCT MEM2085 endpoint added below; initially1-bit native SDMMC.\nModule V1.1 contains GD25Q128ESIG16MB boot flash; W25Q256JVEIQ selected candidate is NOT integrated.\nResolve module boot-bus access/variant and VDDO_FLASH before any additional flash circuit.\nIn-package PSRAM is volatile. I2C expansion remains reserved. See phase19-schematic-closure.md.'
data.extend(sx.loads(x) for x in W.objects)
path.write_text(sx.dumps(data)+'\n',encoding='utf8')
assert hashlib.sha256((ROOT/'popcalc.kicad_pcb').read_bytes()).hexdigest()==before
print('Added J5, R46-51, C22-23, U7-9 to storage schematic only; PCB untouched')
