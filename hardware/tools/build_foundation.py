"""Rebuild the initial schematic draft, explicitly (overwrites generated schematics).

Requires Python 3 + sexpdata and KiCad 10 symbol libraries. Native KiCad files are
the editable design; do not run this after hand editing without reviewing diffs.
All module pin numbers come from Waveshare ESP32-P4-Module V1.1 schematic U1.
"""
from pathlib import Path
import copy, csv, json, math, os, uuid
import sexpdata as sx

ROOT = Path(__file__).resolve().parents[1]
if (ROOT/'docs/phase2-summary.json').exists():
    raise SystemExit('Phase 1 generator is historical and would erase Phase 2 work. Edit the native KiCad files instead.')
KICAD = Path(os.environ.get('KICAD10_SYMBOL_DIR', Path.home() / 'AppData/Local/Programs/KiCad/10.0/share/kicad/symbols'))
def uid(key): return str(uuid.uuid5(uuid.NAMESPACE_URL, 'popcalc-hardware-foundation/'+key))
def q(s): return json.dumps(str(s), ensure_ascii=False)
def tag(x): return str(x[0]) if isinstance(x,list) and x else ''
def children(x,k): return [v for v in x if tag(v)==k]
def one(x,k): return next(v for v in x if tag(v)==k)
def eff(size=1.0): return f'(effects (font (size {size} {size})))'
def prop(n,v,x,y,hide=False):
    return f'(property {q(n)} {q(v)} (at {x} {y} 0) {eff()}'+(' (hide yes)' if hide else '')+')'

cache={}
library_files={}
def library(libid):
    if libid in cache:return cache[libid]
    lib,name=libid.split(':')
    if lib not in library_files:library_files[lib]=sx.loads((KICAD/(lib+'.kicad_sym')).read_text(encoding='utf8'))
    data=library_files[lib]
    d=copy.deepcopy(next(x for x in data if tag(x)=='symbol' and x[1]==name))
    ext=children(d,'extends')
    if ext:
        parent=copy.deepcopy(library(lib+':'+ext[0][1])); pn=str(parent[1]).split(':')[-1]
        for z in children(parent,'symbol'):
            z[1]=str(z[1]).replace(pn+'_',name+'_',1);d.append(z)
        d.remove(ext[0])
    d[1]=libid;cache[libid]=d;return d

# Explicit, reviewable external 88-pad module map, never the bare MCU pin map.
names=['GND','LNA_OUT','GND','C6_U0RXD','C6_U0TXD','C6_IO15','C6_IO14','C6_IO13','C6_IO9','C6_IO8','C6_IO7','C6_IO6','C6_IO5','C6_IO4','GND']
names += [f'GPIO{i}' for i in range(1,14)]
names += [f'GPIO{i}' for i in range(20,24)] + ['GND']
names += ['DSI_DATAP1','DSI_DATAN1','DSI_CLKN','DSI_CLKP','DSI_DATAP0','DSI_DATAN0','GND','CSI_DATAN0','CSI_DATAP0','CSI_CLKP','CSI_CLKN','CSI_DATAN1','CSI_DATAP1','GND','DM','DP','GPIO24','GPIO25','GND']
names += [f'GPIO{i}' for i in range(26,39)] + ['VFB_VO4']
names += [f'GPIO{i}' for i in range(39,55)] + ['GND','VBAT','ESP_3V3','ESP_3V3','CHIP_PU','GPIO0']
assert len(names)==88
groups=[list(range(1,16))+[33,40,47,52,66,83,84,85,86,87,88,16],list(range(17,33))+list(range(50,52))+list(range(53,66)),list(range(34,40))+list(range(41,47))+[48,49]+list(range(67,83))]
assert sorted(sum(groups,[]))==list(range(1,89))
module='popcalc:Waveshare_ESP32_P4_Module_V1_1'
parts=[]
pinmeta={}
for un,nums in enumerate(groups,1):
    half=math.ceil(len(nums)/2);height=(half+1)*2.54
    block=f'(symbol "Waveshare_ESP32_P4_Module_V1_1_{un}_1" (rectangle (start -20.32 {height/2}) (end 20.32 {-height/2}) (stroke (width 0.254) (type default)) (fill (type background)))'
    for i,num in enumerate(nums):
        side=0 if i<half else 1; j=i%half; x=-25.4 if not side else 25.4;y=round(height/2-2.54*(j+1),4);a=0 if not side else 180
        name=names[num-1]
        typ='power_in' if name in ['GND','VBAT','ESP_3V3'] else 'input' if name=='CHIP_PU' else 'power_out' if name=='VFB_VO4' else 'passive' if name=='LNA_OUT' else 'bidirectional'
        pinmeta[num]=(un,x,y,a)
        block+=f'(pin {typ} line (at {x} {y} {a}) (length 5.08) (name {q(name)} {eff(.9)}) (number "{num}" {eff(.9)}))'
    parts.append(block+')')
raw=f'(symbol "Waveshare_ESP32_P4_Module_V1_1" (pin_names (offset 1.016)) (in_bom yes) (on_board yes) {prop("Reference","U",0,25)} {prop("Value","Waveshare ESP32-P4-Module V1.1",0,22)} {prop("Footprint","",0,0,True)} {prop("Datasheet","https://files.waveshare.com/wiki/ESP32-P4-Module/ESP32-P4-Module-datasheet.pdf",0,0,True)} {prop("Description","88-pad module, base 16MB flash variant; 32MB in-package PSRAM; three units. Footprint awaiting land-pattern verification.",0,0,True)} '+''.join(parts)+')'
md=sx.loads(raw);mcache=copy.deepcopy(md);mcache[1]=module;cache[module]=mcache
(ROOT/'libraries/symbols/popcalc.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "popcalc_foundation")\n'+raw+'\n)',encoding='utf8')
(ROOT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "popcalc") (type "KiCad") (uri "${KIPRJMOD}/libraries/symbols/popcalc.kicad_sym") (options "") (descr "Verified Waveshare V1.1 external module pins")))\n')
(ROOT/'fp-lib-table').write_text('(fp_lib_table (version 7))\n')

class Sheet:
    def __init__(self,name,title,number):
        self.name,self.title,self.number=name,title,number;self.id=uid(name);self.objects=[];self.libs={};self.ports={};self.count=0
    def add(self,s): self.objects.append(s)
    def oid(self):self.count+=1;return uid(self.name+'/'+str(self.count))
    def text(self,s,x,y,size=1.27):self.add(f'(text {q(s)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left top)) (uuid "{self.oid()}"))')
    def wire(self,a,b):
        if a!=b:self.add(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid "{self.oid()}"))')
    def label(self,n,p,a=0,right=False):self.add(f'(label {q(n)} (at {p[0]} {p[1]} {a}) (effects (font (size .95 .95)) (justify {"right" if right else "left"} bottom)) (uuid "{self.oid()}"))')
    def net(self,n,p,a=0,length=5.08):
        # a points from connection into symbol; extend in opposite direction.
        ang=math.radians(a);e=(round(p[0]-length*math.cos(ang),4),round(p[1]+length*math.sin(ang),4))
        self.wire(p,e);self.label(n,e,right=(a==0))
    def nc(self,p):self.add(f'(no_connect (at {p[0]} {p[1]}) (uuid "{self.oid()}"))')
    def port(self,n,x,y):
        self.ports[n]=(x,y)
        anchor=(round(x+30.48,4),y)
        self.add(f'(hierarchical_label {q(n)} (shape passive) (at {anchor[0]} {y} 0) (effects (font (size 1.0 1.0)) (justify left)) (uuid "{self.oid()}"))')
        self.wire(anchor,(x,y));self.label(n,(x,y),right=True)
    def symbol(self,libid,ref,value,x,y,unit=1,footprint=None,mpn=None,refpos=None):
        d=library(libid);self.libs[libid]=d;ids=self.oid();ps={}
        if refpos is None:refpos=(x+8,y-7)
        props=prop('Reference',ref,*refpos)+prop('Value',value,refpos[0],refpos[1]+1.7)
        if footprint is None:
            fp=next((p[2] for p in children(d,'property') if p[1]=='Footprint'),'')
        else:fp=footprint
        props+=prop('Footprint',fp,x,y,True)
        ds=next((p[2] for p in children(d,'property') if p[1]=='Datasheet'),'')
        props+=prop('Datasheet',ds,x,y,True)
        if mpn:props+=prop('MPN',mpn,x,y,True)
        pins=''
        for sub in children(d,'symbol'):
            suffix=str(sub[1]).rsplit('_',2);u=int(suffix[-2])
            if u not in (0,unit):continue
            for p in children(sub,'pin'):
                at=one(p,'at');num=one(p,'number')[1];ps[str(num)]=(round(x+float(at[1]),4),round(y-float(at[2]),4),float(at[3]))
                pins+=f'(pin {q(num)} (uuid "{uid(ids+str(num))}"))'
        path=f'/{uid("popcalc")}/{self.id}' if self.name!='popcalc' else f'/{self.id}'
        self.add(f'(symbol (lib_id {q(libid)}) (at {x} {y} 0) (unit {unit}) (in_bom yes) (on_board yes) (dnp no) (uuid "{ids}") {props} {pins} (instances (project "popcalc" (path "{path}" (reference {q(ref)}) (unit {unit})))))')
        return ps
    def connect(self,pins,mapping):
        occupied=set()
        for pin,net in mapping.items():
            v=pins[str(pin)];p=v[:2]
            if p in occupied:continue
            occupied.add(p)
            if net is None:self.nc(p)
            else:self.net(net,p,v[2])
    def component(self,lib,ref,val,x,y,nets,**kwargs):
        p=self.symbol(lib,ref,val,x,y,**kwargs);self.connect(p,nets);return p
    def save(self):
        header=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{self.id}") (paper "A3") (title_block (title {q(self.title)}) (date "2026-10-19") (rev "0.1 - engineering draft") (company "pop!calc") (comment 1 "NOT FOR FABRICATION - unresolved interfaces documented in docs/"))'
        libs='(lib_symbols '+''.join(sx.dumps(x) for x in self.libs.values())+')'
        inst=f'(sheet_instances (path "/" (page "{self.number}")))' if self.name=='popcalc' else ''
        p=ROOT/(self.name+'.kicad_sch' if self.name=='popcalc' else 'schematics/'+self.name+'.kicad_sch')
        p.write_text(header+libs+'\n'+'\n'.join(self.objects)+inst+' (embedded_fonts no))\n',encoding='utf8')

P=Sheet('processor','Processor | verified Waveshare V1.1 module',2)
W=Sheet('power','Power | preliminary charger and bench supply',3)
U=Sheet('usb','USB-C | USB 2.0 device / serial-JTAG',4)
D=Sheet('display','Display and touch | provisional interface',5)
K=Sheet('keypad','Keypad | 49-key diode matrix',6)
C=Sheet('camera','Retractable camera | provisional interface',7)
S=Sheet('storage','Storage and expansion | reserved interfaces',8)
B=Sheet('debug','Debug | boot, reset and service access',9)
E=Sheet('exam','Exam mode | provisions and limitations',10)
sheets=[P,W,U,D,K,C,S,B,E]

rowgp=[20,21,22,23,28,29,30];colgp=[2,3,4,5,7,8,9]
alloc={**{f'GPIO{g}':f'KEY_ROW{i}' for i,g in enumerate(rowgp)},**{f'GPIO{g}':f'KEY_COL{i}' for i,g in enumerate(colgp)}}
alloc.update({'GPIO10':'CTRL_SDA','GPIO11':'CTRL_SCL','GPIO12':'TOUCH_INT_N','GPIO13':'TOUCH_RST_N','GPIO24':'USB_FS_DM','GPIO25':'USB_FS_DP','GPIO26':'CAM_PWDN','GPIO27':'CAM_RESET_N','GPIO31':'CAM_PWR_EN','GPIO32':'LCD_RESET_N','GPIO33':'LCD_BL_PWM','GPIO35':'P4_BOOT_N','GPIO49':'BAT_SENSE','GPIO50':'EXAM_LED_EN','GPIO51':'CAM_POSITION_N','GPIO52':'EXAM_SENSE_N','GPIO53':'EXP_GPIO'})
alloc.update({f'GPIO{g}':n for g,n in zip([39,40,41,42,43,44],['SD_D0','SD_D1','SD_D2','SD_D3','SD_CLK','SD_CMD'])})
alloc.update({'C6_U0RXD':'C6_UART_RX','C6_U0TXD':'C6_UART_TX','C6_IO9':'C6_BOOT_N','C6_IO8':'C6_BOOT_EN','LNA_OUT':'RF_ANT_50R','CHIP_PU':'P4_EN'})
for name in names:
    if name.startswith(('DSI_','CSI_')):alloc[name]=name
mapping={}
for i,name in enumerate(names,1):
    mapping[i]='GND' if name=='GND' else '+3V3' if name in ('ESP_3V3','VBAT') else alloc.get(name)
for un,(x,y) in enumerate([(88.9,66.04),(215.9,66.04),(342.9,66.04)],1):
    p=P.symbol(module,'U1','Waveshare P4 Module V1.1',x,y,unit=un,footprint='',mpn='ESP32-P4-Module (16MB flash)',refpos=(x-20.32,29.21))
    P.connect(p,{n:mapping[int(n)] for n in p})
P.text('V1.1, base 16MB flash variant; 32MB PSRAM. No external C6.\nAll 88 external pads represented once across U1A/B/C.\nFootprint deliberately unassigned: official land pattern not yet verified.',25.4,106.68)
P.text('Internal reservations (no external loads): GPIO0/1 crystal; GPIO6 C6 GPIO2;\nGPIO14-19 C6 SDIO; GPIO54 C6 CHIP_PU.\nGPIO34,36-38 straps left untouched. VFB_VO4 is an output, left unused.',25.4,127)
P.text('VBAT pad 84 is the P4 LP supply: tied to regulated +3V3 here.\nNEVER connect raw 1-cell Li-ion to module VBAT or ESP_3V3.\nOn-module core regulator, flash, clocks, decoupling and RF matching not duplicated.',25.4,149.86)
P.component('Device:C','C1','10uF 10V X5R',203.2,124.46,{'1':'+3V3','2':'GND'},footprint='Capacitor_SMD:C_0805_2012Metric')
P.component('Device:C','C2','100nF 10V X7R',246.38,124.46,{'1':'+3V3','2':'GND'},footprint='Capacitor_SMD:C_0603_1608Metric')
P.text('Carrier bypass proposal; confirm effective capacitance and transient response.\nRF_ANT_50R is a module pad feed, not a PCB antenna.\nNo RF path or antenna has been designed. No wireless operation until reviewed.',190.5,149.86)
# Export all allocated signal nets as actual hierarchical ports.
for i,n in enumerate(sorted(set(alloc.values()))):P.port(n,25.4+(i//15)*91.44,180.34+(i%15)*5.08)

# Charger foundation. OUT is intentionally not +3V3; regulator remains to design.
W.text('LAB DRAFT: charger disabled by default. Battery must be a protected 1S 4.2V pack\nwith qualified 10k NTC. Pack, connector, charge rate and thermal design not released.\nSYS_RAW is about battery voltage or 4.4V on USB; it MUST NOT feed the module directly.',25.4,20.32)
W.component('Battery_Management:BQ24074RGT','U2','BQ24074RGTR',114.3,76.2,{'1':'PACK_NTC','2':'PACK_P','3':'PACK_P','4':'CHG_DISABLE','5':'GND','6':'GND','7':'CHG_PGOOD_N','8':'GND','9':'CHG_STATUS_N','10':'SYS_RAW','11':'SYS_RAW','12':'CHG_ILIM','13':'USB_VBUS','14':None,'15':None,'16':'CHG_ISET','17':'GND'},mpn='BQ24074RGTR',refpos=(99.06,50.8))
for ref,x,y,val,a,b in [('R1',45.72,68.58,'3.09k 1%','CHG_ILIM','GND'),('R2',45.72,96.52,'8.87k 1%','CHG_ISET','GND'),('R3',180.34,53.34,'10k','SYS_RAW','CHG_DISABLE')]:W.component('Device:R',ref,val,x,y,{'1':a,'2':b},footprint='Resistor_SMD:R_0603_1608Metric')
for ref,x,a,val in [('C3',76.2,'USB_VBUS','4.7uF 10V X5R'),('C4',157.48,'SYS_RAW','10uF 10V X5R'),('C5',205.74,'PACK_P','10uF 10V X5R')]:W.component('Device:C',ref,val,x,124.46,{'1':a,'2':'GND'},footprint='Capacitor_SMD:C_0805_2012Metric')
W.component('Connector_Generic:Conn_01x03','J2','Protected pack + / GND / NTC',307.34,55.88,{'1':'PACK_P','2':'GND','3':'PACK_NTC'},footprint='',refpos=(287.02,43.18))
W.component('Jumper:Jumper_2_Open','JP1','LAB charge enable',243.84,83.82,{'1':'CHG_DISABLE','2':'GND'},footprint='',refpos=(233.68,73.66))
W.text('JP1 open = charging disabled; closing enables lab charge.\nEN1=EN2=0: input capped to USB100 mode.\nR2 proposes ~100mA fast charge (890 / 8870).\nR1 programs ~500mA only if EN mode is changed; mode fixed here.\nTMR open: default safety timers. ITERM open: default 10%.\nUSB suspend/current advertisement handling remains to design.',238.76,104.14)
W.component('Connector_Generic:Conn_01x02','J3','BENCH 3.3V ONLY / GND',104.14,180.34,{'1':'+3V3','2':'GND'},footprint='',refpos=(76.2,167.64))
for ref,val,x,net in [('#FLG01','PWR_FLAG',132.08,'+3V3'),('#FLG02','PWR_FLAG',157.48,'GND')]:W.component('power:PWR_FLAG',ref,val,x,180.34,{'1':net},refpos=(x-5.08,170.18))
W.component('power:+3V3','#PWR01','+3V3',187.96,180.34,{'1':'+3V3'},refpos=(185.42,172.72))
W.component('power:GND','#PWR02','GND',213.36,180.34,{'1':'GND'},refpos=(210.82,172.72))
W.text('No regulator fitted between SYS_RAW and +3V3.\nCandidate: TPS63070 buck-boost; verify peak load vs Vin, inductor,\ncompensation/application values, UVLO and quiescent current first.\nJ3 is the sole +3V3 source in this revision; flags describe that external source.\nDo not attach another 3.3V source simultaneously.',25.4,205.74)
W.component('Jumper:Jumper_2_Open','JP2','LAB monitor enable',294.64,147.32,{'1':'PACK_P','2':'BAT_MON_IN'},footprint='',refpos=(281.94,137.16))
W.component('Device:R','R4','1M 1%',294.64,175.26,{'1':'BAT_MON_IN','2':'BAT_SENSE'},footprint='Resistor_SMD:R_0603_1608Metric')
W.component('Device:R','R5','1M 1%',342.9,175.26,{'1':'BAT_SENSE','2':'GND'},footprint='Resistor_SMD:R_0603_1608Metric')
W.component('Device:C','C6','100nF',381,175.26,{'1':'BAT_SENSE','2':'GND'},footprint='Capacitor_SMD:C_0603_1608Metric')
W.text('Battery monitor draft: 1:2 divider, <=2.1V at 4.2V pack.\n500k source impedance: characterize ADC settling/calibration.\nJP2 OPEN by default; close only while J3 powers +3V3.\nAutomatic unpowered-ADC isolation remains to design.\n~2.1uA static divider draw when enabled.',259.08,205.74)
for i,n in enumerate(['USB_VBUS','BAT_SENSE']):W.port(n,25.4,256.54+i*5.08)

# USB-C sink/device only. No VBUS sourcing or invented dual-role path.
U.text('USB 2.0 DEVICE / SINK ONLY. Default P4 serial/JTAG PHY on GPIO24/25.\nHS OTG DM/DP module pads 48/49 remain unconnected; no USB host or PD.\nConnector MPN and footprint awaiting enclosure alignment and mechanical drawing.',25.4,20.32)
U.component('Connector:USB_C_Receptacle_USB2.0_16P','J1','USB-C 16P (MPN TBD)',63.5,88.9,{'A1':'GND','A4':'USB_VBUS','A5':'USB_CC1','A6':'USB_FS_DP','A7':'USB_FS_DM','A8':None,'A9':'USB_VBUS','A12':'GND','B1':'GND','B4':'USB_VBUS','B5':'USB_CC2','B6':'USB_FS_DP','B7':'USB_FS_DM','B8':None,'B9':'USB_VBUS','B12':'GND','SH':'GND'},footprint='',refpos=(45.72,60.96))
for ref,x,net in [('R6',127,'USB_CC1'),('R7',170.18,'USB_CC2')]:U.component('Device:R',ref,'5.1k 1% Rd',x,73.66,{'1':net,'2':'GND'},footprint='Resistor_SMD:R_0603_1608Metric')
U.component('Power_Protection:USBLC6-2SC6','U3','USBLC6-2SC6',142.24,121.92,{'1':'USB_FS_DP','2':'GND','3':'USB_FS_DM','4':'USB_FS_DM','5':'USB_VBUS','6':'USB_FS_DP'},mpn='USBLC6-2SC6',refpos=(152.4,106.68))
U.component('Device:C','C7','100nF 10V',210.82,121.92,{'1':'USB_VBUS','2':'GND'},footprint='Capacitor_SMD:C_0603_1608Metric')
U.component('power:PWR_FLAG','#FLG03','PWR_FLAG',254,73.66,{'1':'USB_VBUS'},refpos=(248.92,63.5))
U.text('Separate 5.1k Rd on CC1 and CC2. Both USB2 data orientations tied.\nUSBLC6: pins 1/6 D+, 3/4 D-, 2 GND, 5 VBUS. Place adjacent to connector.\nPreliminary shield-to-ground bond: revisit EMC with metal sleeve.\nCC ESD/overvoltage, VBUS surge and fuse selection remain open.\nGPIO24/25 direct PHY path: tune optional series damping only after layout review.',25.4,160.02)
for i,n in enumerate(['USB_VBUS','USB_FS_DM','USB_FS_DP']):U.port(n,25.4,215.9+i*7.62)

# Keyboard: actual 7x7 switch-diode network. Physical shape independent of matrix.
K.text('49 independently assignable keys; coordinates are electrical, not a commercial keymap.\nScan one row low, other rows Hi-Z; columns pulled up. Diode anode at column side, cathode at row.\nSleep: all rows low, LP columns inputs for wake. Debounce in firmware (~5-20ms, characterize).',20.32,15.24)
for r in range(7):
    for c in range(7):
        x=38.1+c*50.8;y=53.34+r*27.94;idx=r*7+c+1
        a=K.symbol('Device:D_Small',f'D{idx}', '1N4148W',x,y,footprint='Diode_SMD:D_SOD-123',mpn='1N4148W',refpos=(x-6.35,y-7.62))
        b=K.symbol('Switch:SW_Push',f'SW{idx}',f'K_R{r}_C{c}',x+16.51,y,footprint='',refpos=(x+8.89,y-7.62))
        K.wire(a['2'][:2],b['1'][:2]);K.net(f'KEY_ROW{r}',a['1'][:2],0,2.54);K.net(f'KEY_COL{c}',b['2'][:2],180,2.54)
for c in range(7):
    K.component('Device:R',f'R{20+c}','47k',38.1+c*50.8,256.54,{'1':'+3V3','2':f'KEY_COL{c}'},footprint='Resistor_SMD:R_0603_1608Metric',refpos=(43.18+c*50.8,250.19))
for i,n in enumerate([f'KEY_ROW{j}' for j in range(7)]+[f'KEY_COL{j}' for j in range(7)]):K.port(n,20.32+(i%7)*50.8,281.94+(i//7)*10.16)

# Provisional sheets use ports/stubs and engineering notes, not fake connectors.
displaynets=[n for n in alloc.values() if n.startswith('DSI_')]+['CTRL_SDA','CTRL_SCL','TOUCH_INT_N','TOUCH_RST_N','LCD_RESET_N','LCD_BL_PWM']
cameranets=[n for n in alloc.values() if n.startswith('CSI_')]+['CTRL_SDA','CTRL_SCL','CAM_PWDN','CAM_RESET_N','CAM_PWR_EN','CAM_POSITION_N']
storagenets=['SD_D0','SD_D1','SD_D2','SD_D3','SD_CLK','SD_CMD','CTRL_SDA','CTRL_SCL','EXP_GPIO']
for sheet,nets,notes in [(D,displaynets,'PROVISIONAL - panel and connector not selected.\nTarget 3.2-3.5 inch portrait IPS, capacitive touch; fit 77mm sleeve and key area.\nVerified exposed 2-lane MIPI DSI preferred over GPIO-heavy RGB.\nRGB is possible via GPIO matrix but conflicts with this keypad/storage allocation; no RGB bus reserved.\nRequire full panel datasheet, init sequence/driver, supply rails, backlight current,\nFPC mating side/pitch/pinout, active area and stack height before connector design.\nTouch bus pullups/voltage/addresses depend on selected controller.\nNo display power, backlight driver or touch pullups fitted.'),(C,cameranets,'PROVISIONAL - no camera sensor, flex or motor selected.\nVerified exposed 2-lane CSI plus proposed GPIO control.\nRequire P4 ISP/driver-compatible sensor, lens focus for text, clock, rails and I2C address.\nCAM_PWR_EN is a request for a future load switch, not implemented isolation.\nCAM_POSITION_N reserves an active-low position detector input; sensor TBD.\nDesign hardware camera rail disconnection AND signal isolation to avoid backfeed.\nNo motor drive: mechanism, stall current, end stops and pinch protection unresolved.\nRear-facing retractable top-edge assembly needs flex bend-life/EMI/clearance study.'),(S,storagenets,'PROVISIONAL - no microSD connector or expansion header fitted.\nModule V1.1 flash: GD25Q128ESIG, 16MB. No external PSRAM required.\nSD 4-bit candidate: GPIO39 D0,40 D1,41 D2,42 D3,43 CLK,44 CMD\n(matches official Waveshare carrier). Add card detect, ESD, decoupling and\nCMD/DAT pullups only after socket and 3.3V-only mode selection.\nGPIO45-48 spare, no Ethernet allocated. Shared I2C bus address/pullup review pending.\nExternal flash not allocated; assess onboard capacity and card power first.')]:
    sheet.text(notes,25.4,25.4)
    for i,n in enumerate(nets):sheet.port(n,25.4,106.68+i*7.62)

# Debug: separate local controls; no duplicate RC already implemented internally on C6.
B.text('P4 download: hold BOOT (GPIO35) low, pulse RESET (CHIP_PU) low.\nP4 programming/debug over USB-C serial/JTAG, default GPIO24/25.\nExternal UART/JTAG header deferred pending strap review; no auto-reset transistors.\nC6 service UART uses 3.3V adapter only; disconnect adapter power lead.',25.4,20.32)
B.component('Device:R','R8','10k',68.58,73.66,{'1':'+3V3','2':'P4_EN'},footprint='Resistor_SMD:R_0603_1608Metric')
B.component('Device:C','C8','1uF',116.84,73.66,{'1':'P4_EN','2':'GND'},footprint='Capacitor_SMD:C_0603_1608Metric')
B.component('Switch:SW_Push','SW50','P4_RESET',78.74,116.84,{'1':'P4_EN','2':'GND'},footprint='')
B.component('Device:R','R9','10k',172.72,73.66,{'1':'+3V3','2':'P4_BOOT_N'},footprint='Resistor_SMD:R_0603_1608Metric')
B.component('Switch:SW_Push','SW51','P4_BOOT',177.8,116.84,{'1':'P4_BOOT_N','2':'GND'},footprint='')
B.component('Device:R','R10','10k',274.32,73.66,{'1':'+3V3','2':'C6_BOOT_EN'},footprint='Resistor_SMD:R_0603_1608Metric')
B.component('Switch:SW_Push','SW52','C6_BOOT',279.4,116.84,{'1':'C6_BOOT_N','2':'GND'},footprint='')
B.component('Connector_Generic:Conn_01x03','J4','C6 RX / TX / GND',350.52,73.66,{'1':'C6_UART_RX','2':'C6_UART_TX','3':'GND'},footprint='',refpos=(330.2,55.88))
B.text('C6 GPIO8 pulled high; hold GPIO9 low at reset for C6 download.\nC6 CHIP_PU is internally driven by P4 GPIO54 with onboard 10k/1uF.\nNo independent C6 reset output driver added. P4 firmware must control GPIO54\nfor C6 service; standalone hardware reset access is unresolved.\nC6 UART TX includes an onboard 499-ohm series resistor.',25.4,149.86)
for i,n in enumerate(['P4_EN','P4_BOOT_N','C6_BOOT_EN','C6_BOOT_N','C6_UART_RX','C6_UART_TX']):B.port(n,25.4,213.36+i*7.62)
for i,n in enumerate(['P4_EN','P4_BOOT_N','C6_UART_TX','C6_UART_RX','GND']):B.component('Connector:TestPoint',f'TP{i+1}',n,213.36+i*35.56,190.5,{'1':n},footprint='TestPoint:TestPoint_Pad_D1.0mm',refpos=(208.28+i*35.56,180.34))

E.text('PROVISIONAL - no claim of examination-board approval.\nCamera hardware isolation must cut every sensor rail and address I/O backfeed.\nModule C6 shares ESP_3V3 with P4; external independent wireless power cut\nis NOT available on this module. Holding GPIO54/C6 reset low is a firmware\nrestriction, not independent tamper-resistant radio power isolation.\nHardware exam verification needs a defined threat model, independent authority,\nphysical service procedure, fail-safe state and authority-approved indication.\nConsider another module/custom processor board if separate RF supply is mandatory.\nNo exam lock, persistent trusted state, or security certification is implemented.',25.4,25.4)
E.component('Device:R','R11','1k (indicator draft)',86.36,152.4,{'1':'EXAM_LED_EN','2':'EXAM_LED_A'},footprint='Resistor_SMD:R_0603_1608Metric')
E.component('Device:LED','D50','Exam request (colour TBD)',154.94,152.4,{'1':'GND','2':'EXAM_LED_A'},footprint='',refpos=(144.78,139.7))
E.text('Software-driven LED indicates a request only, not trusted exam verification.\nEXAM_SENSE_N reserved for a future physical mode input; no switch selected.',25.4,190.5)
for i,n in enumerate(['EXAM_LED_EN','EXAM_SENSE_N']):E.port(n,25.4,228.6+i*7.62)

T=Sheet('popcalc','pop!calc | hardware system overview',1)
T.text('pop!calc | initial electrical foundation',20.32,15.24,2.54)
T.text('Open editable project in KiCad 10. Draft interfaces are explicit; this is not a battery-powered or fabrication-ready design.\nGlobal +3V3/GND are shared; all cross-sheet signals use hierarchical ports and same-name top-sheet net stubs.',20.32,25.4)
# A2 overview gives every port an uncluttered top-level connection.
for idx,sh in enumerate(sheets):
    col=idx%3;row=idx//3;x=35.56+col*177.8;y=[53.34,195.58,304.8][row]
    count=len(sh.ports);height=max(40.64,math.ceil(count/2)*3.81+10.16);width=111.76
    sid=sh.id;pinstr=''
    for j,n in enumerate(sh.ports):
        side=j%2;level=j//2;px=x if side==0 else x+width;py=round(y+7.62+level*3.81,4);ang=180 if side==0 else 0
        pinstr+=f'(pin {q(n)} passive (at {px} {py} {ang}) (effects (font (size .85 .85)) (justify {"left" if side==0 else "right"})) (uuid "{uid(sh.name+"/port/"+n)}"))'
        e=(px-5.08 if not side else px+5.08,py);T.wire((px,py),e);T.label(n,e,right=not side)
    title=prop('Sheetname',sh.title.split(' | ')[0],x,y-2.54).replace('(font (size 1.0 1.0))','(font (size 1.0 1.0)) (justify left)')
    fileprop=prop('Sheetfile','schematics/'+sh.name+'.kicad_sch',x,y+height+2.54).replace('(font (size 1.0 1.0))','(font (size 1.0 1.0)) (justify left)')
    T.add(f'(sheet (at {x} {y}) (size {width} {height}) (stroke (width .254) (type default)) (fill (color 0 0 0 0)) (uuid "{sid}") {title} {fileprop} {pinstr} (instances (project "popcalc" (path "/{T.id}" (page "{sh.number}")))))')
T.text('Power path: USB_VBUS -> BQ24074 -> SYS_RAW -> [buck-boost TBD] -> +3V3. Current draft +3V3 comes only from J3 regulated bench input.\nMechanical target only: 162 x 77 x 13-14 mm sleeve/cartridge. No fixed PCB outline or routed tracks.\nRead docs/design-decisions.md and docs/validation.md before continuing.',25.4,370.84)
for idx,sh in enumerate(sheets):
    if sh is not W:
        for z,(lib,val,net,px) in enumerate([('power:+3V3','+3V3','+3V3',375.92),('power:GND','GND','GND',398.78)]):
            sh.component(lib,f'#PWR{10+idx*2+z:02}',val,px,238.76,{'1':net},refpos=(px-3.81,228.6))
    sh.save()
    if sh is K:
        kp=ROOT/'schematics/keypad.kicad_sch';kp.write_text(kp.read_text(encoding='utf8').replace('(paper "A3")','(paper "A2")'),encoding='utf8')
T.save();top=ROOT/'popcalc.kicad_sch';top.write_text(top.read_text(encoding='utf8').replace('(paper "A3")','(paper "A2")'),encoding='utf8')

# Save an audit map used by independent netlist checks; no fabrication footprint implied.
with (ROOT/'docs/module-pin-map.csv').open('w',newline='',encoding='utf8') as f:
    w=csv.writer(f);w.writerow(['module_pad','manufacturer_name','unit','net_or_external_NC'])
    for i,n in enumerate(names,1):w.writerow([i,n,pinmeta[i][0],mapping[i] or 'NC - intentionally unused on carrier'])
(ROOT/'docs/gpio-plan.json').write_text(json.dumps(alloc,indent=2)+'\n')
project=json.loads((KICAD.parent/'template/kicad.kicad_pro').read_text())
project['meta']['filename']='popcalc.kicad_pro';project['text_variables']={'DESIGN_STATUS':'Engineering draft - not for fabrication'}
if not (ROOT/'popcalc.kicad_pro').exists():(ROOT/'popcalc.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
print('Generated 10 native sheets, custom 88-pad symbol, tables and pin audit data.')
