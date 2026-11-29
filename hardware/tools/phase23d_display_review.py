"""Create an isolated HOTHMI connector/boost topology study; no production writes."""
from kicad_native import *
P=ROOT/'rev1/proposals/phase23d';P.mkdir(parents=True,exist_ok=True)
W=Sheet('phase23d-display-review','HOTHMI8N20 V3-0 - CONDITIONAL REVIEW ONLY',1);W.count=23500
F='Connector_FFC-FPC:Hirose_FH12-20S-0.5SH_1x20-1MP_P0.50mm_Horizontal'
m={str(i):None for i in range(1,6)}
m.update({'6':'VCI_QUALIFIED_PENDING','7':'IOVCC_QUALIFIED_PENDING','8':'GND','9':'DSI_DATAP1','10':'DSI_DATAN1','11':'GND','12':'DSI_CLKP','13':'DSI_CLKN','14':'GND','15':'DSI_DATAP0','16':'DSI_DATAN0','17':'GND','18':'RESET_IOVCC_PENDING','19':'BL_FB_LED_K','20':'BL_LED_A','MP':'GND'})
W.component('Connector_Generic_MountingPin:Conn_01x20_MountingPin','J501','FH12-20S-0.5SH(55) CANDIDATE',76.2,91.44,m,footprint=F,mpn='FH12-20S-0.5SH(55)',refpos=(30.48,53.34))
# Boundary is not new hardware and does not imply rails/reset translation are implemented.
ports=['DSI_DATAP1','DSI_DATAN1','DSI_CLKP','DSI_CLKN','DSI_DATAP0','DSI_DATAN0','VCI_QUALIFIED_PENDING','IOVCC_QUALIFIED_PENDING','RESET_IOVCC_PENDING','BL_3V3_REVIEW','LCD_BL_PWM_REVIEW','GND']
W.component('Connector_Generic:Conn_01x12','X501','HOST / QUALIFIED SUPPLY BOUNDARY',157.48,86.36,{str(i+1):n for i,n in enumerate(ports)},footprint='',refpos=(116.84,53.34))
for i,x in enumerate(W.objects):
 if '(reference "X501")' in x:W.objects[i]=x.replace('(in_bom yes)','(in_bom no)').replace('(on_board yes)','(on_board no)')
W.component('Driver_LED:TPS61165DBV','U501','TPS61165DBVR CANDIDATE',264.16,81.28,{'1':'BL_3V3_REVIEW','2':'LCD_BL_PWM_REVIEW','3':'BL_SW','4':'GND','5':'BL_COMP','6':'BL_FB_LED_K'},mpn='TPS61165DBVR',refpos=(243.84,60.96))
parts=[('Device:L','L501','22uH STUDY; Isat/RMS/MPN TBD',223.52,129.54,{'1':'BL_3V3_REVIEW','2':'BL_SW'},''),('Device:D_Schottky','D501','40V CLASS; I/MPN TBD',264.16,129.54,{'1':'BL_LED_A','2':'BL_SW'},''),('Device:R','R501','2.61R 1% >=0.1W CANDIDATE',304.8,129.54,{'1':'BL_FB_LED_K','2':'GND'},'Resistor_SMD:R_0603_1608Metric'),('Device:R','R502','47k CTRL OFF CANDIDATE',345.44,129.54,{'1':'LCD_BL_PWM_REVIEW','2':'GND'},'Resistor_SMD:R_0603_1608Metric'),('Device:C','C501','4.7uF >=10V STUDY',223.52,165.1,{'1':'BL_3V3_REVIEW','2':'GND'},''),('Device:C','C502','1uF >=50V STUDY',264.16,165.1,{'1':'BL_LED_A','2':'GND'},''),('Device:C','C503','220nF STUDY',304.8,165.1,{'1':'BL_COMP','2':'GND'},''),('Device:C','C504','100nF LOCAL CANDIDATE',116.84,165.1,{'1':'VCI_QUALIFIED_PENDING','2':'GND'},'Capacitor_SMD:C_0603_1608Metric'),('Device:C','C505','100nF LOCAL CANDIDATE',157.48,165.1,{'1':'IOVCC_QUALIFIED_PENDING','2':'GND'},'Capacitor_SMD:C_0603_1608Metric')]
for lib,ref,value,x,y,n,fp in parts:W.component(lib,ref,value,x,y,n,footprint=fp,refpos=(x-16,y-16))
for i,n in enumerate(['GND','BL_3V3_REVIEW','VCI_QUALIFIED_PENDING','IOVCC_QUALIFIED_PENDING']):W.component('power:PWR_FLAG',f'#FLG50{i}', 'PWR_FLAG',30.48+40.64*i,185.42,{'1':n},footprint='')
W.text('REVIEW ONLY: no production connector or new power component is approved/integrated.\nHOTHMI drawing8N20 V3-0: two-lane DSI,20 contacts0.5mm;1-5 NC SYMBOLS ARE UNRESOLVED, NOT FINAL NC APPROVAL.\nFH12 bottom-contact0.3mm mate: tail face and0.30+/-0.10mm thickness acceptance remain OPEN. MP are mounting lands, not contact21.\nVCI3.0-3.3V; IOVCC1.7-3.3V intersection; currents/sequence unknown. NO TIE to existing3.3067V rail.\nX501 supply/reset boundary is UNIMPLEMENTED: no LDO chosen; GPIO32 reset must not overdrive a lower IOVCC rail.',25.4,208.28,1.05)
W.text('TI DBV pinout:1VIN 2CTRL 3SW 4GND 5COMP 6FB. Schottky anodeSW/cathodeLEDA; LEDK returns through R501.\nSense2.61R:76.63mA nominal;74.35..78.95mA with196..204mV and1%R, excluding transient/thermal errors.80mA panel figure is TYPICAL.\n22uH/4.7uF/1uF/220nF are topology-study values, not selected passives or a verified loop. MPN/rating/DC-bias/DFM qualification pending.\nTPS61165 requires VIN>=3V; do not feed unqualified2.85V SYS_RAW.38V open-LED behaviour requires output/diode rating review.\nCTRL LOW stops switching but does NOT isolate VIN from output through L/diode. No assertion of complete LED OFF/isolation.\nNo PCB placement/routing/copper/stackup change. Battery charging stays hardware-disabled. DESIGN IN PROGRESS.',25.4,251.46,1.0)
header=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{W.id}") (paper "A3") (title_block (title "Phase23D HOTHMI candidate - not production") (date "2026-10-22") (rev "review-only")))'
# Remove header closing root so sheet objects remain inside native document.
header=header[:-1]
(P/'display-review.kicad_sch').write_text(header+' (lib_symbols '+''.join(sx.dumps(z) for z in W.libs.values())+')\n'+'\n'.join(W.objects)+' (embedded_fonts no))\n',encoding='utf8')
pr=json.loads((ROOT/'popcalc.kicad_pro').read_text());pr['erc']['erc_exclusions']=[]
(P/'display-review.kicad_pro').write_text(json.dumps(pr,indent=2)+'\n')
print('Separate display review written; production unchanged')
