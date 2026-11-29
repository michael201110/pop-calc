"""Build a standalone, REVIEW ONLY SD proposal schematic, never the live hierarchy.

Cached functional block symbols use manufacturer pin numbers. Interface blocks
are explicitly nonphysical, not extra connectors or PCB allocations. No new
part footprints are assigned. CSV supplies the proposed new-part pin/net map.
"""
from pathlib import Path
import csv,json,uuid

R=Path(__file__).resolve().parents[2];P=R/'hardware/rev1/proposals/phase19d'
q=lambda x:json.dumps(str(x),ensure_ascii=False)
uid=lambda x:str(uuid.uuid5(uuid.NAMESPACE_URL,'popcalc/19d/sd-review/'+str(x)))
root=uid('root');lib='Phase19D_Review';parts={}
with (P/'sd-proposed-pin-net.csv').open(newline='') as f:
    for row in csv.DictReader(f):
        part=parts.setdefault(row['reference'],dict(value=row['MPN'],pins={}))
        part['pins'][row['pin']]=row['proposed_net']
idx=json.loads((R/'hardware/rev1/connectivity.json').read_text())
refs={'P_SD':'U301','P_SW':'U302','P_USB':'U303','P_RREQ':'R301','P_RUSB1':'R302','P_RUSB2':'R303',
      'P_CA':'C301','P_CB':'C302','P_CIN':'C303','P_CUA':'C304','P_CUB':'C305',
      'IF_HOST':'X301','IF_PWR':'X302','IF_BQ':'X303'}
for ref in ['C22','C23','R36','R37','R51']:
    nets={'C22':{'1':'V_SD','2':'GND'},'C23':{'1':'V_SD','2':'GND'},
          'R36':{'1':'USB_EN1','2':'GND'},'R37':{'1':'USB_EN2','2':'GND'},
          'R51':{'1':'+3V3','2':'SD_CD'}}[ref]
    parts[ref]=dict(value=idx[ref]['value'],pins=nets)
for ref,nets in [('U7',('SDC_CMD','SDC_D0')),('U8',('SDC_CLK','SDC_D1')),('U9',('SDC_D2','SDC_D3'))]:
    parts[ref]=dict(value='Existing USBLC6-2SC6, card-side rails',pins={
        '1':nets[0],'6':nets[0],'3':nets[1],'4':nets[1],'5':'V_SD','2':'GND'})
parts['J5']=dict(value='Existing GCT MEM2085 socket',pins={
    'P1':'SDC_D2','P2':'SDC_D3','P3':'SDC_CMD','P4':'V_SD','P5':'SDC_CLK',
    'P6':'GND','P7':'SDC_D0','P8':'SDC_D1','CD':'SD_CD','GND':'GND'})
parts['IF_HOST']=dict(value='NONPHYSICAL: U1 selected endpoints',pins={
    '66':'VIO4_1V8','67':'SDH_D0','68':'SDH_D1','69':'SDH_D2','70':'SDH_D3',
    '71':'SDH_CLK','72':'SDH_CMD','73':'USB_EN1_HOST','74':'USB_EN2_HOST',
    '76':'SD_REQ','81':'SD_CD'})
parts['IF_PWR']=dict(value='NONPHYSICAL: existing system supplies',pins={'3V3':'+3V3','GND':'GND'})
parts['IF_BQ']=dict(value='NONPHYSICAL: BQ EN endpoints only',pins={'6':'USB_EN1','5':'USB_EN2'})

names={
 'P_SD':dict(zip(map(str,range(1,17)),['DAT2A','DAT3A','DAT0A','DAT1A','CLKA','CLK_FB','GND','CLKB',
     'DAT1B','DAT0B','DAT3B','DAT2B','CMDB','VCCB','VCCA','CMDA'])),
 'P_SW':{'A1':'VOUT','A2':'VIN','B1':'GND','B2':'ON'},
 'P_USB':{'1':'VCCA','2':'A1','3':'A2','4':'GND','5':'DIR','6':'B2','7':'B1','8':'VCCB'},
}
pos={'IF_PWR':(75,40),'IF_HOST':(75,105),'P_SD':(225,85),'P_SW':(375,40),
     'P_USB':(375,120),'IF_BQ':(520,120),'J5':(520,65),
     'U7':(225,165),'U8':(375,185),'U9':(520,185)}
small=[ref for ref in parts if ref not in pos]
for i,ref in enumerate(small):pos[ref]=(75+(i%4)*145,250+(i//4)*40)

def effect(size=1):return f'(effects (font (size {size} {size})))'
symbols=[];items=[]
for ref,part in parts.items():
    actual=refs.get(ref,ref)
    onboard='no' if ref.startswith('IF_') else 'yes'
    n=len(part['pins']);h=max(5.08,(n+1)*1.27);name=ref+'_block'
    props=f'(property "Reference" "{ref}" (at 0 {h+2.54} 0) {effect(1.27)})'
    props+=f'(property "Value" {q(part["value"])} (at 0 {h+5.08} 0) {effect(1.1)})'
    for field,value in [('Footprint',''),('Datasheet',''),('Description','REVIEW ONLY; functional pin-numbered block; not a footprint qualification')]:
        props+=f'(property {q(field)} {q(value)} (at 0 0 0) {effect()} (hide yes))'
    drawing=f'(symbol "{name}_0_1" (rectangle (start -12.7 {h}) (end 12.7 {-h}) (stroke (width .254) (type default)) (fill (type background))))'
    pins=[];coords=[]
    for i,(number,net) in enumerate(part['pins'].items()):
        y=(n-1)*1.27-i*2.54
        typ='passive'
        if ref=='IF_PWR' or (ref=='IF_HOST' and number=='66'):typ='power_out'
        elif ref=='IF_HOST':typ='input' if number=='81' else 'output' if number in ('71','73','74','76') else 'bidirectional'
        elif ref=='IF_BQ':typ='input'
        elif ref=='P_SW':typ={'A1':'power_out','A2':'power_in','B1':'power_in','B2':'input'}[number]
        elif ref=='P_SD':typ='power_in' if number in ('7','14','15') else 'input' if number=='5' else 'output' if number in ('6','8') else 'bidirectional'
        elif ref=='P_USB':typ='power_in' if number in ('1','4','8') else 'input' if number in ('2','3','5') else 'output'
        pinname=names.get(ref,{}).get(number,number)
        pins.append(f'(pin {typ} line (at -17.78 {y} 0) (length 5.08) (name {q(pinname)} {effect(1.0)}) (number {q(number)} {effect(1.0)}))')
        coords.append((number,net,y))
    symbols.append(f'(symbol {q(name)} (pin_names (offset 1.016)) (in_bom no) (on_board {onboard}) {props}{drawing}(symbol "{name}_1_1" {"".join(pins)}))')
    x,y=pos[ref]
    x=round(round(x/2.54)*2.54,5);y=round(round(y/2.54)*2.54,5)
    instance=f'(symbol (lib_id "{lib}:{name}") (at {x} {y} 0) (unit 1) (in_bom no) (on_board {onboard}) (dnp no) (uuid "{uid(ref)}")'
    instance+=f'(property "Reference" {q(actual)} (at {x} {y-h-2.54} 0) {effect(1.27)})'
    instance+=f'(property "Value" {q(part["value"])} (at {x} {y-h-5.08} 0) {effect(1.1)})'
    instance+=f'(property "Footprint" "" (at {x} {y} 0) {effect()} (hide yes))'
    instance+=''.join(f'(pin {q(number)} (uuid "{uid(ref+"/"+number)}"))' for number in part['pins'])
    instance+=f'(instances (project "sd-power-review" (path "/{root}" (reference {q(actual)}) (unit 1)))))'
    items.append(instance)
    for number,net,py in coords:
        px=round(x-17.78,5);gy=round(y-py,5);end=round(px-5.08,5)
        if net=='NC_CLK_FB':
            items.append(f'(no_connect (at {px} {gy}) (uuid "{uid(ref+"nc"+number)}"))')
            continue
        items.append(f'(wire (pts (xy {px} {gy}) (xy {end} {gy})) (stroke (width 0) (type default)) (uuid "{uid(ref+"w"+number)}"))')
        items.append(f'(label {q(net)} (at {end} {gy} 0) (effects (font (size 1.0 1.0)) (justify right bottom)) (uuid "{uid(ref+"l"+number)}"))')

library='(kicad_symbol_lib (version 20241209) (generator "popcalc_review") '+''.join(symbols)+')\n'
(P/'sd-review.kicad_sym').write_text(library,encoding='utf8')
# Cache exactly the same library definitions with namespaced IDs.
cached=''.join(sym.replace('(symbol '+q(ref+'_block'),'(symbol '+q(lib+':'+ref+'_block'),1) for ref,sym in zip(parts,symbols))
notes=[(25,17,'REVIEW ONLY — NOT CONNECTED TO THE LIVE SCHEMATIC OR PCB. Designer approval and target qualification required.'),
 (25,207,'Host VO4: fixed1.8V policy, verify purchased module reset/sleep states. Never feed card from this50mA LDO output.'),
 (25,214,'All six SD signals isolated. CLK_FB intentionally unused at conservative speed; no invented OE pin. Start400kHz/1-bit.'),
 (25,221,'R46-R50 proposed DNP: integrated domain-referenced pulls. Existing U7-U9 retained card-side pending ESD/capacitance review.'),
 (25,228,'J5 CD is mechanical-to-ground on insertion, separate from DAT3. R36/R37 remain on the3.3V BQ side. Charge CE/JP1 unchanged.'),
 (25,235,'IF_* blocks show existing external endpoints, not selected connectors. No candidate footprint, PCB placement or motor GPIO allocation.')]
for i,(x,y,text) in enumerate(notes):items.append(f'(text {q(text)} (at {x} {y} 0) (effects (font (size 1 1)) (justify left top)) (uuid "{uid("note"+str(i))}"))')
doc=f'(kicad_sch (version 20250114) (generator "popcalc_review") (uuid "{root}") (paper "A2") (title_block (title "Phase19D SD power and isolation — PROPOSAL ONLY") (date "2026-10-21") (rev "review1")) (lib_symbols {cached}) '+''.join(items)+')\n'
(P/'sd-power-review.kicad_sch').write_text(doc,encoding='utf8')
(P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Phase19D_Review") (type "KiCad") (uri "${KIPRJMOD}/sd-review.kicad_sym") (options "") (descr "Review-only manufacturer-pin-numbered functional blocks")))\n')
(P/'sd-power-review.kicad_pro').write_bytes((R/'hardware/popcalc.kicad_pro').read_bytes())
(P/'sd-review-reference-map.json').write_text(json.dumps(refs,indent=2)+'\n')
print(f'Created standalone review schematic: {len(parts)} blocks, no live project edits.')
