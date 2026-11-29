"""Build an isolated TPS61088 6 V motor boost study sheet."""
from __future__ import annotations
import copy, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'hardware/tools'))
from kicad_native import Sheet, cache, children, q, sx
DEST=ROOT/'hardware/rev1/proposals/phase27-drv8833-motor-review'

PINS=[('VCC',1,'power_out',-15.24,12.7,0),('EN',2,'input',-15.24,10.16,0),('FSW',3,'input',-15.24,7.62,0),
('SW',4,'passive',-15.24,5.08,0),('SW',5,'passive',-15.24,2.54,0),('SW',6,'passive',-15.24,0,0),('SW',7,'passive',-15.24,-2.54,0),
('BOOT',8,'input',-15.24,-5.08,0),('VIN',9,'power_in',-15.24,-7.62,0),('SS',10,'input',-15.24,-10.16,0),
('NC',11,'passive',15.24,12.7,180),('NC',12,'passive',15.24,10.16,180),('MODE',13,'input',15.24,7.62,180),
('VOUT',14,'passive',15.24,5.08,180),('VOUT',15,'passive',15.24,2.54,180),('VOUT',16,'passive',15.24,0,180),
('FB',17,'input',15.24,-2.54,180),('COMP',18,'output',15.24,-5.08,180),('ILIM',19,'output',15.24,-7.62,180),('AGND',20,'power_in',15.24,-10.16,180),('PGND',21,'power_in',0,-17.78,90)]

def make_symbol():
    sym=sx.loads('(symbol "Review:TPS61088" (pin_names (offset 0.762)) (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 15.24 0) (effects (font (size 1.27 1.27)))) (property "Value" "TPS61088RHLR" (at 0 -15.24 0) (effects (font (size 1.27 1.27)))) (property "Footprint" "Package_DFN_QFN:Texas_VQFN-RHL-20" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) (property "Datasheet" "https://www.ti.com/lit/ds/symlink/tps61088.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) (symbol "TPS61088_0_1" (rectangle (start -12.7 13.97) (end 12.7 -13.97) (stroke (width 0.254) (type default)) (fill (type background)))) (symbol "TPS61088_1_1"))')
    unit=children(sym,'symbol')[1]
    for n,num,t,x,y,a in PINS:
        unit.append(sx.loads(f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name {q(n)} (effects (font (size 1 1)))) (number "{num}" (effects (font (size 1 1)))))'))
    cache['Review:TPS61088']=sym

def main():
    make_symbol(); s=Sheet('tps61088-6v-review','TPS61088 6 V motor boost review',1); s.id='fc59ae6d-7772-5c85-81a2-00c3c75bc5f8'
    orig_symbol=s.symbol
    s.symbol=lambda lib,ref,val,x,y,*a,**kw: orig_symbol(lib,ref,val,round(x/2.54)*2.54,round(y/2.54)*2.54,*a,**kw)
    s.title='Isolated TPS61088 6 V motor boost review — Pololu #2357 / DRV8833'
    p=s.symbol('Review:TPS61088','U1','TPS61088RHLR',105,110,footprint='Package_DFN_QFN:Texas_VQFN-RHL-20',mpn='TPS61088RHLR')
    # TI calls pins 11/12 NC but explicitly recommends tying them to the
    # ground plane for thermal dissipation. MODE left floating selects PFM;
    # tying it low instead selects forced PWM and changes the ILIM equation.
    s.connect(p,{'1':'VCC','2':'BST_EN','3':'FSW','4':'SW','5':'SW','6':'SW','7':'SW','8':'BOOT','9':'VIN','10':'SS','11':'GND','12':'GND','13':None,'14':'VOUT_6V','15':'VOUT_6V','16':'VOUT_6V','17':'FB','18':'COMP','19':'ILIM','20':'GND','21':'GND'})
    def c(ref,val,x,y,nets,fp='Capacitor_SMD:C_0603_1608Metric'):
        s.component('Device:C',ref,val,x,y,nets,footprint=fp)
    def r(ref,val,x,y,nets):
        s.component('Device:R',ref,val,x,y,nets,footprint='Resistor_SMD:R_0603_1608Metric')
    s.component('Connector_Generic:Conn_01x02','J1','EXTERNAL_SYSTEM_2.85_TO_4.4V',28,62,{'1':'VIN','2':'GND'},footprint='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical')
    s.component('Connector_Generic:Conn_01x02','J2','6V_TO_DRV8833_VM_STAGE',181,63,{'1':'VOUT_6V','2':'GND'},footprint='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical')
    s.component('Connector_Generic:Conn_01x02','J3','EXTERNAL_ENABLE',28,112,{'1':'BST_EN','2':'GND'},footprint='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical')
    c('C1','10uF X7R input bulk >=10V',48,31,{'1':'VIN','2':'GND'},'Capacitor_SMD:C_0805_2012Metric')
    c('C2','100nF input bypass >=10V',66,31,{'1':'VIN','2':'GND'})
    c('C3','2.2uF VCC bypass >=6.3V',83,31,{'1':'VCC','2':'GND'},'Capacitor_SMD:C_0805_2012Metric')
    c('C4','100nF BOOT-SW bootstrap',100,31,{'1':'BOOT','2':'SW'})
    c('C5','47nF soft start; approx 11.3ms typ',117,31,{'1':'SS','2':'GND'})
    for ref,x in [('C6',133),('C7',150),('C8',167),('C9',184)]:
        c(ref,'22uF 10V X7R candidate GRM32ER71A226KE20L',x,31,{'1':'VOUT_6V','2':'GND'},'Capacitor_SMD:C_1210_3225Metric')
    r('R1','198k 1% feedback upper',67,177,{'1':'VOUT_6V','2':'FB'})
    r('R2','49.9k 1% feedback lower',67,194,{'1':'FB','2':'GND'})
    r('R3','255k FSW-SW approx 605..630kHz',142,211,{'1':'FSW','2':'SW'})
    r('R4','390k ILIM; 3.05A typ / >=1.72A screen in PFM',142,243,{'1':'ILIM','2':'GND'})
    r('R5','6.2k COMP series; first pass',142,277,{'1':'COMP','2':'COMP_Z'})
    c('C10','56nF COMP integrating cap; first pass',168,294,{'1':'COMP_Z','2':'GND'})
    c('C11','15pF COMP high-frequency cap; ESR assumption',193,277,{'1':'COMP','2':'COMP_Z'})
    r('R6','100k EN pulldown; default off',28,150,{'1':'BST_EN','2':'GND'})
    s.component('Device:L','L1','10uH Coilcraft XAL7030-103MEC; Isat 2.6A typ at 30% drop',91,76,{'1':'VIN','2':'SW'},footprint='Inductor_SMD:L_Coilcraft_XAL7030-103')
    for i,net in enumerate(('VIN','VOUT_6V','GND')):
        s.component('power:PWR_FLAG',f'FL{i+1}','review ERC marker',206,240+i*10,{'1':net})
    s.text('ISOLATED STUDY ONLY — no production, battery, charger, PCB, motor GPIO or safety-stop connection.',18,12,1.2)
    s.text('2.85..4.4V input; 6V target; Pololu #2357 catalog stall current 0.4A => 2.4W output.',18,17,1.0)
    s.text('At 2.85V, assumed eta=80%: Pin=3.0W, Iin(avg)=1.053A. Assumption only.',18,22,1.0)
    s.text('R1/R2 nominal sets 5.981V with 24.1uA divider current (TI recommends typically >=20uA). R3 is FSW-SW per TI Eq. 5; MODE floats for PFM.',18,27,1.0)
    s.text('L1: 10uH +/-20%, Isat 2.6A typ at 30% inductance drop; Irms 5.3A at 40C rise. Layout/thermal validation open.',18,291,1.0)
    s.text('C6-C9 are candidate MPN/footprint only; effective capacitance at 6V unconfirmed. Calculations assume Co=44uF.',18,296,1.0)
    s.text('COMP: R5=6.2k, C10=56nF first pass; C11=15pF C8-equivalent assumes 2mohm output ESR. Validate actual ESR/loop.',18,301,1.0)
    s.text('Not qualified: bode/load-step, ripple/overshoot under start/braking, thermal/layout, EMI, startup, faults, input rail and shutoff isolation.',18,306,1.0)
    s.text('Output is a separate DRV8833 VM input. Existing 0.82ohm sense screen is 193..296mA, not 0.4A continuous motor current.',18,311,1.0)
    project=json.loads((ROOT/'hardware/popcalc.kicad_pro').read_text(encoding='utf8')); project['erc']['erc_exclusions']=[]
    header=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{s.id}") (paper "A3") (title_block (title {q(s.title)}) (date "2026-10-27") (rev "isolated study; not for fabrication"))'
    embedded='(lib_symbols '+''.join(sx.dumps(x) for x in s.libs.values())+')'
    out=DEST/'tps61088-6v-review.kicad_sch'
    out.write_text(header+embedded+'\n'+'\n'.join(s.objects)+f' (sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n',encoding='utf8')
    # Keep the existing Review:DRV8833PWP library identity intact, and add the
    # TPS symbol to that same KiCad library so both standalone sheets resolve.
    libpath=DEST/'drv8833-review.kicad_sym'
    driverlib=sx.loads(libpath.read_text(encoding='utf8'))
    boostsym=copy.deepcopy(cache['Review:TPS61088']); boostsym[1]='TPS61088'
    if not any(str(z[1])=='TPS61088' for z in children(driverlib,'symbol')):
        driverlib.append(boostsym)
    libpath.write_text(sx.dumps(driverlib)+'\n',encoding='utf8')
    # Keep a convenient TPS-only export too; sym-lib-table deliberately points
    # at the combined Review library above.
    (DEST/'tps61088-review.kicad_sym').write_text('(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor") '+sx.dumps(boostsym)+')\n',encoding='utf8')
    (DEST/'sym-lib-table').write_text('(sym_lib_table (lib (name "Review") (type "KiCad") (uri "${KIPRJMOD}/drv8833-review.kicad_sym") (options "") (descr "Isolated DRV8833 and TPS61088 review symbols")))\n',encoding='utf8')
    (DEST/'tps61088-6v-review.kicad_pro').write_text(json.dumps(project,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
