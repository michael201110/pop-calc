"""Build an isolated TPS61085 6 V motor boost study sheet."""
from __future__ import annotations
import copy, json, sys
from pathlib import Path
import sexpdata as sx

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'hardware/tools'))
from kicad_native import Sheet, cache, children, q
DEST=ROOT/'hardware/rev1/proposals/phase27-drv8833-motor-review'
TPS_FP='ReviewFootprints:TPS61085_DGK_TI_Land'

PINS=[('EN',3,'input',-12.7,7.62,0),('FB',2,'input',-12.7,5.08,0),
      ('COMP',1,'input',-12.7,2.54,0),('GND',4,'power_in',-12.7,0,0),
      ('SW',5,'passive',12.7,7.62,180),('VIN',6,'power_in',12.7,5.08,180),
      ('FREQ',7,'input',12.7,2.54,180),('SS',8,'input',12.7,0,180)]

def make_symbol():
    sym=sx.loads('(symbol "Review:TPS61085" (pin_names (offset 0.762)) (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 10.16 0) (effects (font (size 1.27 1.27)))) (property "Value" "TPS61085DGK" (at 0 -10.16 0) (effects (font (size 1.27 1.27)))) (property "Footprint" "Package_SO:VSSOP-8_3x3mm_P0.65mm" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) (property "Datasheet" "https://www.ti.com/lit/ds/symlink/tps61085.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) (symbol "TPS61085_0_1" (rectangle (start -10.16 8.89) (end 10.16 -8.89) (stroke (width 0.254) (type default)) (fill (type background)))) (symbol "TPS61085_1_1"))')
    next(x for x in children(sym,'property') if x[1]=='Footprint')[2]=TPS_FP
    unit=children(sym,'symbol')[1]
    for n,num,t,x,y,a in PINS:
        unit.append(sx.loads(f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name {q(n)} (effects (font (size 1 1)))) (number "{num}" (effects (font (size 1 1)))))'))
    cache['Review:TPS61085']=sym

def main():
    make_symbol()
    s=Sheet('tps61085-6v-review','TPS61085 6 V motor boost review',1)
    s.id='2c034604-991a-58e2-9b64-a926e841a1a5'
    orig_symbol=s.symbol
    s.symbol=lambda lib,ref,val,x,y,*a,**kw: orig_symbol(lib,ref,val,round(x/2.54)*2.54,round(y/2.54)*2.54,*a,**kw)
    s.title='Isolated TPS61085 6 V motor boost study — Pololu #2357 / DRV8833'
    p=s.symbol('Review:TPS61085','U1','TPS61085DGK',108,110,footprint=TPS_FP,mpn='TPS61085DGK')
    s.connect(p,{'1':'COMP','2':'FB','3':'BST_EN','4':'GND','5':'SW','6':'VIN','7':'GND','8':'SS'})

    def c(ref,val,x,y,nets,fp='Capacitor_SMD:C_0603_1608Metric',mpn=None):
        s.component('Device:C',ref,val,x,y,nets,footprint=fp,mpn=mpn)
    def r(ref,val,x,y,nets,mpn=None):
        s.component('Device:R',ref,val,x,y,nets,footprint='Resistor_SMD:R_0603_1608Metric',mpn=mpn)

    s.component('Connector_Generic:Conn_01x02','J1','EXTERNAL_SYSTEM_2.85_TO_4.4V',28,62,{'1':'VIN','2':'GND'},footprint='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical')
    s.component('Connector_Generic:Conn_01x02','J2','6V_TO_DRV8833_VM_STAGE',181,63,{'1':'VOUT_6V','2':'GND'},footprint='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical')
    s.component('Connector_Generic:Conn_01x02','J3','EXTERNAL_ENABLE',28,112,{'1':'BST_EN','2':'GND'},footprint='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical')

    c('C1','10uF X7R 16V input bulk',48,31,{'1':'VIN','2':'GND'},'Capacitor_SMD:C_0805_2012Metric','GRM21BR71C106KE15L')
    c('C2','1uF X7R 16V input bypass',66,31,{'1':'VIN','2':'GND'},'Capacitor_SMD:C_0603_1608Metric','GRM188R71C105KA12D')
    c('C3','100nF X7R input bypass',83,31,{'1':'VIN','2':'GND'},'Capacitor_SMD:C_0603_1608Metric','GRM188R71C104KA01D')
    c('C4','100nF soft-start; TI typical',100,31,{'1':'SS','2':'GND'},'Capacitor_SMD:C_0603_1608Metric','GRM188R71C104KA01D')
    for ref,x in [('C5',133),('C6',150),('C7',167),('C8',184)]:
        c(ref,'22uF 10V X7R candidate; Co=44uF assumed',x,31,{'1':'VOUT_6V','2':'GND'},'Capacitor_SMD:C_1210_3225Metric','GRM32ER71A226KE20L')

    r('R1','69.1k 1% FB upper',66,177,{'1':'VOUT_6V','2':'FB'},'RC0603FR-0769K1L')
    r('R2','18.0k 1% FB lower',66,194,{'1':'FB','2':'GND'},'RC0603FR-0718KL')
    r('R3','30.1k 1% COMP resistor; first-pass TI Eq. 9',142,211,{'1':'COMP','2':'COMP_Z'},'RC0603FR-0730K1L')
    c('C9','2.7nF 10% COMP capacitor; first-pass TI Eq. 9',168,228,{'1':'COMP_Z','2':'GND'},'Capacitor_SMD:C_0603_1608Metric','GRM188R71H272KA01D')
    r('R4','100k EN pulldown; default off',28,150,{'1':'BST_EN','2':'GND'},'RC0603FR-07100KL')

    s.component('Device:L','L1','6.8uH Coilcraft XAL6060-682MEC; Isat 9.2A typ (30% drop), Irms 7A (40C rise)',91,76,{'1':'VIN','2':'SW'},footprint='Inductor_SMD:L_Coilcraft_XAL6060-XXX',mpn='XAL6060-682MEC')
    # KiCad Device:D_Schottky and PMEG2020EJ both use 1=K, 2=A.
    s.component('Device:D_Schottky','D1','PMEG2020EJ; 20V, IF 2A, IFRM 7A',126,76,{'1':'VOUT_6V','2':'SW'},footprint='Diode_SMD:D_SOD-323F',mpn='PMEG2020EJ')
    for i,net in enumerate(('VIN','VOUT_6V','GND')):
        s.component('power:PWR_FLAG',f'FL{i+1}','review ERC marker',206,240+i*10,{'1':net})

    s.text('ISOLATED STUDY ONLY — no production, battery, charger, PCB, motor GPIO or safety-stop connection.',18,12,1.2)
    s.text('2.85..4.4V input; 6V target; motor stall endpoint 0.4A => 2.4W output (catalog motor data).',18,17,1.0)
    s.text('At 2.85V, assumed eta=80%: Pin=3.0W; Iin(avg)=1.053A; duty=62% per TI Eq. 1.',18,22,1.0)
    s.text('At f=480kHz min and L=5.44uH min: ripple=0.677App; peak=1.392A. Eq. 2 Iout limit screen=0.631A using 2.0A min limit.',18,27,1.0)
    s.text('TPS61085 data sheet current-limit row is 2.0A min / 2.6A typ / 3.2A max; table default VIN=3.3V, VS=12V, not target corner.',18,32,1.0)
    s.text('Use 3.2A max only as datasheet ceiling screen; datasheet does not spell out a dynamic peak bound at VIN=2.85V, VS=6V.',18,37,1.0)
    s.text('R1/R2=69.1k/18k gives 5.991V nominal, 68.8uA divider current; TI recommends typically >=50uA.',18,42,1.0)
    s.text('EN LOW STOPS SWITCHING; VIN STILL FEEDS VOUT THROUGH L1 AND D1. EN IS NOT LOAD ISOLATION.',18,48,1.0)
    s.text('FREQ=GND selects 650kHz; datasheet frequency range 480..820kHz. SS=100nF follows TI typical recommendation.',18,53,1.0)
    s.text('L1: 6.8uH +/-20%; Coilcraft Isat=9.2A typical at 30% drop, Irms=7A at 40C rise; body 6x6x6mm. Enclosure fit unresolved.',18,291,1.0)
    s.text('D1: Nexperia PMEG2020EJ 2A forward, 7A repetitive peak (tp<=1ms, duty<=0.5); projected steady peak ~1.4A. Verify thermal/pulse fit.',18,296,1.0)
    s.text('C5-C8: Murata GRM32ER71A226KE20L, 4x22uF/10V; assume 44uF effective at 6V. DC bias, ESR, temperature and part availability open.',18,301,1.0)
    s.text('TI Eq. 9 gives RCOMP=30.44k, CCOMP=2.89nF for Co=44uF assumption; selected 30.1k/2.7nF first pass, not loop-qualified.',18,306,1.0)
    s.text('Unresolved: compensation stability/load step, device current-limit exactness at target corner, thermal/layout, diode heating, startup, faults, input sag, enclosure fit.',18,311,1.0)

    project=json.loads((ROOT/'hardware/popcalc.kicad_pro').read_text(encoding='utf8')); project['erc']['erc_exclusions']=[]
    header=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{s.id}") (paper "A3") (title_block (title {q(s.title)}) (date "2026-10-27") (rev "isolated study; not for fabrication"))'
    embedded='(lib_symbols '+''.join(sx.dumps(x) for x in s.libs.values())+')'
    (DEST/'tps61085-6v-review.kicad_sch').write_text(header+embedded+'\n'+'\n'.join(s.objects)+f' (sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n',encoding='utf8')

    # Preserve the existing sibling review symbols and add this one.
    libpath=DEST/'drv8833-review.kicad_sym'
    driverlib=sx.loads(libpath.read_text(encoding='utf8'))
    boostsym=copy.deepcopy(cache['Review:TPS61085']); boostsym[1]='TPS61085'
    existing=next((z for z in children(driverlib,'symbol') if str(z[1])=='TPS61085'),None)
    if existing is None:
        driverlib.append(boostsym)
    else:
        driverlib.remove(existing)
        driverlib.append(boostsym)
    libpath.write_text(sx.dumps(driverlib)+'\n',encoding='utf8')
    (DEST/'tps61085-review.kicad_sym').write_text('(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor") '+sx.dumps(boostsym)+')\n',encoding='utf8')
    (DEST/'sym-lib-table').write_text('(sym_lib_table (lib (name "Review") (type "KiCad") (uri "${KIPRJMOD}/drv8833-review.kicad_sym") (options "") (descr "Isolated DRV8833, TPS61088, and TPS61085 review symbols")))\n',encoding='utf8')
    # TI's DGK0008A pattern is 8 x 1.4 x 0.45 mm, 0.65 mm pitch, and
    # 4.4 mm row-center spacing. Keep this device-specific land local.
    fpdir=DEST/'ReviewFootprints.pretty'; fpdir.mkdir(exist_ok=True)
    pads=[]
    ys=(-0.975,-0.325,0.325,0.975)
    for x,nums in ((-2.2,('1','2','3','4')),(2.2,('8','7','6','5'))):
        for y,num in zip(ys,nums):
            pads.append(f'(pad "{num}" smd roundrect (at {x} {y}) (size 1.4 0.45) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.05))')
    footprint='(footprint "TPS61085_DGK_TI_Land" (version 20260206) (generator "pcbnew") (layer "F.Cu") (descr "TI TPS61085 DGK0008A recommended land pattern; datasheet SLVS859B") (attr smd) (fp_rect (start -1.5 -1.5) (end 1.5 1.5) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab")) (fp_rect (start -1.65 -1.65) (end 1.65 1.65) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd")) (fp_text reference "REF**" (at 0 -2.3) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15)))) (fp_text value "TPS61085_DGK_TI_Land" (at 0 2.3) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15)))) '+' '.join(pads)+')\n'
    (fpdir/'TPS61085_DGK_TI_Land.kicad_mod').write_text(footprint,encoding='utf8')
    (DEST/'fp-lib-table').write_text('(fp_lib_table (lib (name "ReviewFootprints") (type "KiCad") (uri "${KIPRJMOD}/ReviewFootprints.pretty") (options "") (descr "Isolated manufacturer-derived review footprints")))\n',encoding='utf8')
    (DEST/'tps61085-6v-review.kicad_pro').write_text(json.dumps(project,indent=2)+'\n',encoding='utf8')

if __name__=='__main__': main()
