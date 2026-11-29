"""Apply reviewed Phase 2 schematic changes (not a general regeneration tool).

Rebuilds only power.kicad_sch; other sheets are edited as parsed native objects.
Run once on the Phase 1 baseline. Re-run only after restoring that baseline.
"""
from kicad_native import *
if (ROOT/'docs/phase2-summary.json').exists():
    raise SystemExit('Phase 2 is already applied. This historical one-time script is not a regeneration tool.')

def load(name):return sx.loads((ROOT/name).read_text(encoding='utf8'))
def write(name,data):(ROOT/name).write_text(sx.dumps(data)+'\n',encoding='utf8')
def parsed(text):return sx.loads(text)
def stage(name,title,number):
    native=load('schematics/'+name+'.kicad_sch');s=Sheet(name,title,number);s.count=2000
    s.objects=[sx.dumps(x) for x in native if isinstance(x,list) and tag(x) not in ['kicad_sch','version','generator','generator_version','uuid','paper','title_block','lib_symbols','embedded_fonts']]
    s.libs={str(x[1]):x for x in children(one(native,'lib_symbols'),'symbol')}
    return s,native
def custom_symbol(name,pins,description,datasheet):
    # pins = number, manufacturer name, electrical type, side, index
    symbol=f'(symbol {q(name)} (pin_names (offset 1.016)) (in_bom yes) (on_board yes) {prop("Reference","U",0,24)} {prop("Value",name,0,21)} {prop("Footprint","",0,0,True)} {prop("Datasheet",datasheet,0,0,True)} {prop("Description",description,0,0,True)} (symbol {q(name+"_0_1")} (rectangle (start -15.24 20.32) (end 15.24 -20.32) (stroke (width .254) (type default)) (fill (type background)))) (symbol {q(name+"_1_1")} '
    for num,pn,ty,side,i in pins:
        x=-20.32 if side=='L' else 20.32;y=17.78-i*5.08;a=0 if side=='L' else 180
        symbol+=f'(pin {ty} line (at {x} {y} {a}) (length 5.08) (name {q(pn)} {eff()}) (number {q(num)} {eff()}))'
    d=parsed(symbol+'))');cd=copy.deepcopy(d);cd[1]='popcalc:'+name;cache[cd[1]]=cd
    lib=load('libraries/symbols/popcalc.kicad_sym')
    existing=next((x for x in lib if tag(x)=='symbol' and x[1]==name),None)
    if existing is None:
        lib.append(d);write('libraries/symbols/popcalc.kicad_sym',lib)
    return 'popcalc:'+name

tps=custom_symbol('TPS63070_RNM15',[
 ('12','VIN','power_in','L',0),('13','VIN','power_in','L',1),('11','L1','passive','L',2),('14','EN','input','L',3),('1','PS_SYNC','input','L',4),('15','VSEL','input','L',5),('4','GND','power_in','L',6),('10','PGND','power_in','L',7),
 ('7','VOUT','power_out','R',0),('8','VOUT','passive','R',1),('9','L2','passive','R',2),('5','FB','input','R',3),('2','PG','open_collector','R',4),('3','VAUX','passive','R',5),('6','FB2','passive','R',6)],
 'TI TPS63070 adjustable buck-boost; 15 numbered terminals including PGND pad10. No extra EP16. Footprint pending official RNM land-pattern review.',
 'https://www.ti.com/lit/ds/symlink/tps63070.pdf')

W=Sheet('power','Battery power | charger, buck-boost and isolated bench input',3)
W.text('PHASE 2 - INITIAL BATTERY POWER CIRCUIT | READ docs/power-budget.md\nProtected 1S 4.2V Li-ion pack + qualified 10k NTC REQUIRED. Pack/connector not released.\nNo unprotected cell connection. USB500 power is shared with charging; battery supplements peaks.',25.4,15.24)
W.component('Battery_Management:BQ24074RGT','U2','BQ24074RGTR',111.76,81.28,{'1':'PACK_NTC','2':'PACK_P','3':'PACK_P','4':'CHG_DISABLE','5':'USB_EN2','6':'USB_EN1','7':'CHG_PGOOD_N','8':'GND','9':'CHG_STATUS_N','10':'SYS_RAW','11':'SYS_RAW','12':'CHG_ILIM','13':'USB_VBUS','14':'CHG_TMR','15':None,'16':'CHG_ISET','17':'GND'},mpn='BQ24074RGTR',refpos=(99.06,53.34))
W.component('Connector_Generic:Conn_01x03','J2','Protected pack + / GND / NTC',190.5,60.96,{'1':'PACK_P','2':'GND','3':'PACK_NTC'},footprint='',refpos=(175.26,45.72))
for ref,x,y,val,a,b in [('R1',38.1,78.74,'3.09k 1%','CHG_ILIM','GND'),('R2',38.1,109.22,'1.78k 1%','CHG_ISET','GND'),('R3',175.26,88.9,'10k','SYS_RAW','CHG_DISABLE'),('R36',63.5,144.78,'100k','USB_EN1','GND'),('R37',101.6,144.78,'100k','USB_EN2','GND'),('R38',139.7,144.78,'68.1k 1%','CHG_TMR','GND')]:W.component('Device:R',ref,val,x,y,{'1':a,'2':b},footprint='Resistor_SMD:R_0603_1608Metric')
W.component('Jumper:Jumper_2_Open','JP1','LAB charge enable',187.96,116.84,{'1':'CHG_DISABLE','2':'GND'},footprint='',refpos=(180.34,106.68))
for ref,x,net,val in [('C3',38.1,'USB_VBUS','4.7uF 10V'),('C4',93.98,'SYS_RAW','10uF 10V'),('C5',149.86,'PACK_P','10uF 10V')]:W.component('Device:C',ref,val,x,182.88,{'1':net,'2':'GND'},footprint='Capacitor_SMD:C_0805_2012Metric')
W.text('JP1 OPEN: charge disabled until pack/NTC qualification.\nR2: 890/1780 = 0.50A charge setting; input/system budget can reduce it.\nEN2 EN1: 00 USB100; 01 USB500; 10 resistor limit (~0.50A); 11 suspend.\n100k pulldowns default 00; firmware may select 01 only after USB permission.\n68.1k TMR: ~9.08h nominal before adaptive slowing; ITERM open = 10%.\nNo Type-C current advertisement detector/PD. Do not force 1.5A USB input.\nPack must provide cell protection and fault-current/wire protection.',25.4,210.82)

W.text('TPS63070RNMR | 3.3V buck-boost | TI datasheet Sections 6, 9.2, 11\n3.3067V nominal; 1.0A continuous planning load, 1.5A transient target.\nOperating envelope and stability must be bench tested; no 2A guarantee at low cell.',254,15.24)
W.component(tps,'U4','TPS63070RNMR',350.52,83.82,{'12':'SYS_RAW','13':'SYS_RAW','11':'REG_L1','14':'REG_EN','1':'REG_PFM','15':'GND','4':'GND','10':'GND','7':'REG_3V3','8':'REG_3V3','9':'REG_L2','5':'REG_FB','2':'REG_PG','3':'REG_VAUX','6':None},mpn='TPS63070RNMR',footprint='',refpos=(337.82,53.34))
W.component('Device:L','L1','1.5uH XFL4020-152ME',464.82,76.2,{'1':'REG_L1','2':'REG_L2'},footprint='',mpn='XFL4020-152ME',refpos=(469.9,66.04))
for ref,x,y,val,a,b in [('R30',302.26,139.7,'470k 1%','REG_3V3','REG_FB'),('R31',350.52,139.7,'150k 1%','REG_FB','GND'),('R32',401.32,139.7,'10k','SYS_RAW','REG_PFM'),('R33',452.12,139.7,'1M 1%','SYS_RAW','REG_EN'),('R34',502.92,139.7,'300k 1%','REG_EN','GND'),('R35',548.64,139.7,'100k','REG_3V3','REG_PG')]:W.component('Device:R',ref,val,x,y,{'1':a,'2':b},footprint='Resistor_SMD:R_0603_1608Metric')
W.component('Switch:SW_SPST','SW53','OFF when closed',452.12,175.26,{'1':'REG_EN','2':'GND'},footprint='',refpos=(444.5,165.1))
caps=[('C9',279.4,'SYS_RAW','10uF 25V near VIN','TMK107BBJ106MA-T','0603'),('C10',327.66,'SYS_RAW','10uF 25V','GRM21BC71E106ME11','0805'),('C11',375.92,'SYS_RAW','10uF 25V','GRM21BC71E106ME11','0805'),('C12',424.18,'REG_VAUX','100nF 25V','TMK105B7104MV-FR','0402')]
for ref,x,net,val,mpn,pkg in caps:W.component('Device:C',ref,val,x,200.66,{'1':net,'2':'GND'},footprint={'0603':'Capacitor_SMD:C_0603_1608Metric','0805':'Capacitor_SMD:C_0805_2012Metric','0402':'Capacitor_SMD:C_0402_1005Metric'}[pkg],mpn=mpn)
for i in range(4):W.component('Device:C',f'C{13+i}','22uF 16V',279.4+i*48.26,238.76,{'1':'REG_3V3','2':'GND'},mpn='GRM21BC81C226ME44',footprint='Capacitor_SMD:C_0805_2012Metric')
W.component('Device:C','C17','10uF 25V near VOUT',472.44,238.76,{'1':'REG_3V3','2':'GND'},mpn='TMK107BBJ106MA-T',footprint='Capacitor_SMD:C_0603_1608Metric')
W.component('Connector:TestPoint','TP6','REG_PG',528.32,238.76,{'1':'REG_PG'},footprint='TestPoint:TestPoint_Pad_D1.0mm',refpos=(523.24,228.6))
W.text('PS/SYNC high via 10k = PFM/PWM automatic (pin table and Section 8.4.5).\nVSEL grounded; FB2 deliberately NC; VAUX has its own 100nF, NO external load.\nCout nominal 98uF: 4x22uF + near-pin 10uF; verify effective C and loop response.\nEN divider: ~3.03V falling / 3.47V rising at SYS_RAW, BEFORE tolerance.\nSW53 pulls EN low for hardware OFF. Protection pack must still guard the cell.\nSource module rails remain +3V3 only: never connect SYS_RAW to U1.\nRNM15 and Coilcraft footprints deliberately unassigned pending pad review.',254,269.24)

# Automatic high-side monitor: PMOS blocks pack-to-divider with +3V3 off.
W.text('AUTOMATIC BATTERY MONITOR | replaces manual JP2\nQ1 source=PACK_P; drain=BAT_MON_IN; its body diode blocks forward pack feed while OFF.\nQ2 turns on with +3V3 and pulls Q1 gate low. Reverse/body-diode orientation audited.',25.4,269.24)
W.component('Transistor_FET:Q_PMOS_GSD','Q1','DMP2035U-7',78.74,312.42,{'1':'MON_GATE','2':'PACK_P','3':'BAT_MON_IN'},mpn='DMP2035U-7',footprint='Package_TO_SOT_SMD:SOT-23',refpos=(83.82,302.26))
W.component('Transistor_FET:2N7002','Q2','2N7002 (Nexperia)',172.72,312.42,{'1':'+3V3','2':'GND','3':'MON_GATE'},mpn='2N7002',footprint='Package_TO_SOT_SMD:SOT-23',refpos=(177.8,302.26))
for ref,x,val,a,b in [('R39',38.1,'100k','PACK_P','MON_GATE'),('R40',129.54,'100k','+3V3','GND'),('R4',38.1,'1M 1%','BAT_MON_IN','BAT_SENSE'),('R5',101.6,'1M 1%','BAT_SENSE','GND')]:W.component('Device:R',ref,val,x,312.42 if ref in ['R39','R40'] else 353.06,{'1':a,'2':b},footprint='Resistor_SMD:R_0603_1608Metric')
W.component('Device:C','C6','100nF',160.02,353.06,{'1':'BAT_SENSE','2':'GND'},footprint='Capacitor_SMD:C_0603_1608Metric')
W.text('ADC <=2.1V at 4.2V cell; ~50ms RC, allow >=250ms after power-up.\nOff leakage and ADC calibration require measurement; open Q1 is not galvanic isolation.\nDivider draws ~2.1uA only when ON; Q1 gate pullup draws <=42uA when ON.',25.4,375.92)

# Safe bench selection: no hard-paralleled regulator and lab output.
W.text('CONTROLLED BENCH INPUT / REGULATOR SELECT\nJP3 accepts ONE shunt: 1-2 battery regulator; 2-3 regulated bench input.\nMove shunt only unpowered; never bridge all 3 pins. +3V3 flag describes selected source.',254,322.58)
W.component('Connector_Generic:Conn_01x02','J3','BENCH 3.3V ONLY / GND',289.56,365.76,{'1':'BENCH_3V3','2':'GND'},footprint='',refpos=(276.86,353.06))
W.component('Connector_Generic:Conn_01x03','JP3','1 REG / 2 SYS / 3 BENCH',393.7,365.76,{'1':'REG_3V3','2':'+3V3','3':'BENCH_3V3'},footprint='Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',refpos=(378.46,353.06))
for ref,x,net in [('#FLG01',462.28,'+3V3'),('#FLG02',492.76,'GND')]:W.component('power:PWR_FLAG',ref,'PWR_FLAG',x,365.76,{'1':net},refpos=(x-5.08,355.6))
W.component('power:+3V3','#PWR01','+3V3',528.32,365.76,{'1':'+3V3'},refpos=(523.24,355.6))
W.component('power:GND','#PWR02','GND',558.8,365.76,{'1':'GND'},refpos=(553.72,355.6))
for i,n in enumerate(['USB_VBUS','BAT_SENSE','USB_EN1','USB_EN2']):W.port(n,25.4+(i%2)*96.52,251.46+(i//2)*7.62)
W.save();p=ROOT/'schematics/power.kicad_sch';p.write_text(p.read_text(encoding='utf8').replace('(paper "A3")','(paper "A2")'))

# Peripheral-domain switches: actual power test points; no invented panel/sensor connector.
for name,no,ref,crefs,rref,enable,rail,tp in [('camera',7,'U5',['C18','C19'],'R41','CAM_PWR_EN','CAM_3V3','TP7'),('display',5,'U6',['C20','C21'],'R42','LCD_PWR_EN','LCD_3V3','TP8')]:
    sh,native=stage(name,name.title()+' | provisional endpoint, default-off 3.3V domain',no)
    sh.component('Power_Management:TPS22919DCK',ref,'TPS22919DCKR',226.06,142.24,{'1':'+3V3','2':'GND','3':enable,'4':None,'5':rail,'6':rail},mpn='TPS22919DCKR',refpos=(210.82,124.46))
    for cref,x,net in zip(crefs,[180.34,287.02],['+3V3',rail]):sh.component('Device:C',cref,'1uF 10V',x,165.1,{'1':net,'2':'GND'},footprint='Capacitor_SMD:C_0603_1608Metric')
    sh.component('Device:R',rref,'100k default OFF',226.06,195.58,{'1':enable,'2':'GND'},footprint='Resistor_SMD:R_0603_1608Metric')
    sh.component('Connector:TestPoint',tp,rail,325.12,165.1,{'1':rail},footprint='TestPoint:TestPoint_Pad_D1.0mm',refpos=(320.04,154.94))
    sh.text('Verified load switch: IN1 / GND2 / ON3 / NC4 / QOD5 / OUT6.\nQOD tied to output for discharge. 100k ON pulldown defaults OFF.\nThis is ONE 3.3V precursor rail, not all sensor/panel supplies.\nEndpoint signal backfeed, further rails and sequence remain unresolved.\nTPS22919 is self-protected, NOT a reverse-current blocking barrier.',165.1,213.36)
    if name=='display':sh.port(enable,25.4,203.2)
    # Remove obsolete sentences without disturbing remaining source notes.
    sh.objects=[v.replace('No display power, backlight driver or touch pullups fitted.','3.3V domain switch added; backlight driver and touch pullups remain pending.').replace('No motor drive: mechanism, stall current, end stops and pinch protection unresolved.','No motor drive: mechanism, stall current, end stops and pinch protection unresolved.').replace('CAM_PWR_EN is a request for a future load switch, not implemented isolation.','CAM_PWR_EN controls U5 precursor rail; full multi-rail and signal isolation pending.') for v in sh.objects]
    if name=='display':sh.text('Electrical prototype recommendation: HOTHMI TFT-H035B22WVIST7C20.\nST7701S / GT911, 480x800. Exact V3-1/V3-2 touch assembly/FPC\nand backlight circuit must be confirmed before connector implementation.\nSee docs/display-selection.md: 92.5-93mm height conflicts with key/camera budget.',165.1,83.82)
    sh.save()

# Allocate three genuinely spare P4 GPIOs, keeping the keyboard and all internal links unchanged.
P,native=stage('processor','Processor | verified V1.1 module and Phase 2 power controls',2)
lib=one(native,'lib_symbols');mod=next(z for z in lib if tag(z)=='symbol' and z[1]=='popcalc:Waveshare_ESP32_P4_Module_V1_1')
u=next(z for z in native if tag(z)=='symbol' and one(z,'lib_id')[1]=='popcalc:Waveshare_ESP32_P4_Module_V1_1' and one(z,'unit')[1]==3);at=one(u,'at')
for num,net in [('73','USB_EN1'),('74','USB_EN2'),('75','LCD_PWR_EN')]:
    pin=next(p for z in children(mod,'symbol') for p in children(z,'pin') if one(p,'number')[1]==num)
    pa=one(pin,'at');point=(round(float(at[1])+float(pa[1]),4),round(float(at[2])-float(pa[2]),4))
    P.objects=[v for v in P.objects if not (tag(parsed(v))=='no_connect' and tuple(one(parsed(v),'at')[1:3])==point)]
    P.net(net,point,float(pa[3]));P.port(net,25.4,165.1+['73','74','75'].index(num)*5.08)
P.text('Phase 2: GPIO45/46 -> charger EN1/EN2; GPIO47 -> LCD rail ON.\nInternal C6 links, straps and 49-key matrix allocation unchanged.',190.5,165.1)
P.save()

# Parent-sheet pins: preserve existing positions/nets; append only the new controls.
top=load('popcalc.kicad_sch')
for target,newnets in [('Processor',['USB_EN1','USB_EN2','LCD_PWR_EN']),('Power',['USB_EN1','USB_EN2']),('Display and touch',['LCD_PWR_EN'])]:
    sh=next(z for z in top if tag(z)=='sheet' and any(tag(p)=='property' and p[1]=='Sheetname' and p[2]==target for p in z))
    at=one(sh,'at');size=one(sh,'size');existing=children(sh,'pin');ymax=max(float(one(p,'at')[2]) for p in existing);starty=ymax+3.81
    newheight=max(float(size[2]),starty+3.81*len(newnets)-float(at[2])+5.08);size[2]=round(newheight,4)
    for j,n in enumerate(newnets):
        x=float(at[1])+float(size[1]);y=round(starty+j*3.81,4)
        sh.append(parsed(f'(pin {q(n)} passive (at {x} {y} 0) (effects (font (size .85 .85)) (justify left)) (uuid "{uid("phase2/"+target+n)}"))'))
        top.append(parsed(f'(wire (pts (xy {x} {y}) (xy {x+5.08} {y})) (stroke (width 0) (type default)) (uuid "{uid("phase2/wire/"+target+n)}"))'))
        top.append(parsed(f'(label {q(n)} (at {x+5.08} {y} 0) (effects (font (size .95 .95)) (justify left bottom)) (uuid "{uid("phase2/label/"+target+n)}"))'))
    for pp in children(sh,'property'):
        if pp[1]=='Sheetfile':one(pp,'at')[2]=round(float(at[2])+newheight+2.54,4)
for z in top:
    if tag(z)=='text':
        z[1]=str(z[1]).replace('Power path: USB_VBUS -> BQ24074 -> SYS_RAW -> [buck-boost TBD] -> +3V3. Current draft +3V3 comes only from J3 regulated bench input.','Power: USB/BAT -> BQ24074 -> SYS_RAW -> TPS63070 -> JP3 -> +3V3. JP3 also selects isolated regulated bench input.').replace('Read docs/design-decisions.md and docs/validation.md before continuing.','Read docs/power-budget.md, docs/hardware-verification.md and docs/validation.md before continuing.')
write('popcalc.kicad_sch',top)

# Keep allocation machine-readable records synchronized with edited U1.
mapping={'73':('GPIO45','USB_EN1'),'74':('GPIO46','USB_EN2'),'75':('GPIO47','LCD_PWR_EN')}
with (ROOT/'docs/module-pin-map.csv').open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
for r in rows:
    if r['module_pad'] in mapping:r['net_or_external_NC']=mapping[r['module_pad']][1]
with (ROOT/'docs/module-pin-map.csv').open('w',encoding='utf8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
plan=json.loads((ROOT/'docs/gpio-plan.json').read_text());plan.update({v[0]:v[1] for v in mapping.values()});(ROOT/'docs/gpio-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
print('Phase 2 native changes applied; re-save changed sheets in KiCad 10, then export/audit.')

