"""Review-only flash budgets and partition proposals, never firmware settings."""
from pathlib import Path
import hashlib,json,struct,subprocess,sys
R=Path(__file__).resolve().parents[2];V=R/'hardware/validation/phase19c'
OUT=R/'hardware/rev1/flash-proposals';OUT.mkdir(exist_ok=True)
app=R/'firmware/build-rev3/popcalc.bin'
tool=R/'.tools/idf/components/partition_table/gen_esp32part.py'
assert app.exists() and tool.exists()
schemes={'ota4-assets6':[("ota_0","app","ota_0",0x50000,0x400000),("ota_1","app","ota_1",0x450000,0x400000),
    ("assets","data","spiffs",0x850000,0x600000),("userdata","data","spiffs",0xe50000,0x1b0000)],
 'ota6-assets3':[("ota_0","app","ota_0",0x50000,0x600000),("ota_1","app","ota_1",0x650000,0x600000),
    ("assets","data","spiffs",0xc50000,0x300000),("userdata","data","spiffs",0xf50000,0xb0000)],
 'factory3-ota3-assets5':[("factory","app","factory",0x50000,0x300000),("ota_0","app","ota_0",0x350000,0x300000),
    ("ota_1","app","ota_1",0x650000,0x300000),("assets","data","spiffs",0x950000,0x500000),
    ("userdata","data","spiffs",0xe50000,0x1b0000)]}
header=[('nvs','data','nvs',0x9000,0x40000),('otadata','data','ota',0x49000,0x2000),('phy_init','data','phy',0x4b000,0x1000)]
rows=[]
for name,body in schemes.items():
    entries=header+body;last=0x9000
    for label,typ,sub,off,size in entries:
        assert off>=last and off%0x1000==0 and size%0x1000==0
        if typ=='app':assert off%0x10000==0 and app.stat().st_size<size
        last=off+size
    assert last==0x1000000
    p=OUT/(name+'.csv')
    p.write_text('# REVIEW PROPOSAL ONLY; not selected or applied. Existing data needs an explicit migration plan.\n'
        '# Name,Type,SubType,Offset,Size,Flags\n'+''.join(f'{a},{b},{c},0x{d:x},0x{e:x},\n' for a,b,c,d,e in entries))
    cmd=[sys.executable,str(tool),'--flash-size','16MB',str(p),str(OUT/(name+'.bin'))]
    done=subprocess.run(cmd,capture_output=True,text=True);assert done.returncode==0,done.stderr
    # Parse generated native binary independently; reject altered addresses/sizes.
    raw=(OUT/(name+'.bin')).read_bytes();decoded=[]
    for i in range(0,len(raw),32):
        magic,typ,sub,off,size,label,flags=struct.unpack('<HBBII16sI',raw[i:i+32])
        if magic!=0x50aa:break
        decoded.append((label.rstrip(b'\0').decode(),off,size))
    assert decoded==[(a,d,e) for a,b,c,d,e in entries]
    rows.append({'name':name,'entries':[{'name':a,'type':b,'subtype':c,'offset':d,'size':e} for a,b,c,d,e in entries],
                 'ends_at':last,'binary_sha256':hashlib.sha256(raw).hexdigest(),
                 'validation':'ESP-IDF generator accepted; independent binary round-trip passed',
                 'generator_output':done.stderr.strip()})
report={'artifact':'Existing build-rev3; not rebuilt/flashed','app_bytes':app.stat().st_size,
 'app_sha256':hashlib.sha256(app.read_bytes()).hexdigest(),
 'actual_NVS_bytes':24576,'two_maximum_session_blobs_bytes':2*32768,
 'NVS_finding':'Current partition cannot hold two worst-case blobs even before metadata. Proposals reserve256KiB; wear/power-loss behavior still needs tests.',
 'future_budget_assumptions_MiB':{'application_per_slot':4,'fonts':2,'icons_and_UI_assets':1,'help_and_localization':1,'asset_growth_margin':2},
 'assumptions_not_measured_requirements':True,'proposals':rows,'firmware_configuration_modified':False,
 'recommendation':'Retain16MB subject to approval; begin with4MiB dual OTA app +6MiB assets proposal and measure compressed/multilingual content before freezing.'}
(V/'flash-budget.json').write_text(json.dumps(report,indent=2)+'\n')
print('Three review-only16MB schemes accepted by ESP-IDF and binary-round-trip checked; firmware unchanged.')
