"""Build the isolated Phase23B flash approval circuit, never production CAD."""
from kicad_native import *
import hashlib

P=ROOT/'rev1/proposals/phase23b';P.mkdir(parents=True,exist_ok=True)
V=ROOT/'validation/phase23b';board=ROOT/'popcalc.kicad_pcb'
before=hashlib.sha256(board.read_bytes()).hexdigest()
assert before=='e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3'
D='https://www.winbond.com.tw/resource-files/W25Q512JV%20DTR%20RevD%2006292020%20133.pdf'
land='W25Q512JV_E_8x6_P1.27_EP3.4x4.3_Review';F='Phase23B:'+land
source=Path.home()/'AppData/Local/Programs/KiCad/10.0/share/kicad/footprints/Package_SON.pretty/WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm.kicad_mod'
fp=sx.loads(source.read_text(encoding='utf8'));fp[1]=land
one(fp,'descr')[1]='REVIEW: Winbond E package dimensions/pin1 checked to W25Q512JV-DTR RevD p110; library-derived land, assembly approval pending; EP9 GND allowed by Winbond technical FAQ'
(P/'phase23b.pretty').mkdir(exist_ok=True)
(P/'phase23b.pretty'/(land+'.kicad_mod')).write_text(sx.dumps(fp)+'\n',encoding='utf8')
(P/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Phase23B") (type "KiCad") (uri "${KIPRJMOD}/phase23b.pretty") (options "") (descr "Review only - no production assignment")))\n')

s=copy.deepcopy(library('Memory_Flash:W25Q128JVE'));old=s[1].split(':')[-1]
s[1]='Phase23B:W25Q512JVEIM'
for sub in children(s,'symbol'):sub[1]=sub[1].replace(old,'W25Q512JVEIM')
for z in children(s,'property'):
    if z[1]=='Value':z[2]='W25Q512JVEIM'
    if z[1]=='Footprint':z[2]=F
    if z[1]=='Datasheet':z[2]=D
cache[s[1]]=s
# A nonphysical boundary numbered with the actual existing U1 module pads.
port=copy.deepcopy(library('Connector_Generic:Conn_01x04'));old=port[1].split(':')[-1]
port[1]='Phase23B:Existing_U1_SPI_Pads'
numbers={'1':('27','GPIO12_CLK'),'2':('28','GPIO13_MOSI'),'3':('61','GPIO34_MISO'),'4':('81','GPIO53_CS_N')}
for sub in children(port,'symbol'):
    sub[1]=sub[1].replace(old,'Existing_U1_SPI_Pads')
    for pin in children(sub,'pin'):
        num,name=numbers[one(pin,'number')[1]];one(pin,'number')[1]=num;one(pin,'name')[1]=name
cache[port[1]]=port
defs=[]
for obj in [s,port]:
    obj=copy.deepcopy(obj);obj[1]=obj[1].split(':')[-1];defs.append(sx.dumps(obj))
(P/'phase23b.kicad_sym').write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor") '+''.join(defs)+')\n',encoding='utf8')
(P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Phase23B") (type "KiCad") (uri "${KIPRJMOD}/phase23b.kicad_sym") (options "") (descr "Pin-checked project review symbols; not vendor ECAD")))\n')
W=Sheet('phase23b-photo-flash','Phase23B - APPROVAL ONLY - 64MiB photo flash',1);W.count=23400
pins=W.component(s[1],'U401','W25Q512JVEIM',182.88,86.36,
    {'1':'DATA_CS_N','2':'DATA_DO','3':'DATA_WP_N','4':'GND','5':'DATA_DI','6':'DATA_CLK',
     '7':'DATA_HOLD_N','8':'+3V3','9':None},footprint=F,mpn='W25Q512JVEIM',refpos=(170.18,63.5))
W.objects=[x for x in W.objects if not x.startswith('(no_connect')];W.wire(pins['4'][:2],pins['9'][:2])
for ref,x,net in [('R401',91.44,'DATA_CS_N'),('R402',121.92,'DATA_WP_N'),('R403',152.4,'DATA_HOLD_N')]:
    W.component('Device:R',ref,'10k 1%',x,149.86,{'1':'+3V3','2':net},footprint='Resistor_SMD:R_0603_1608Metric',mpn='RC0603FR-0710KL')
W.component('Device:R','R407','47k 1% strap HIGH',182.88,149.86,{'1':'+3V3','2':'HOST_MISO'},
    footprint='Resistor_SMD:R_0603_1608Metric',mpn='RC0603FR-0747KL')
for ref,x,a,b in [('R404',228.6,'HOST_CLK','DATA_CLK'),('R405',259.08,'HOST_MOSI','DATA_DI'),('R406',289.56,'DATA_DO','HOST_MISO')]:
    W.component('Device:R',ref,'33R 1% SI candidate',x,149.86,{'1':a,'2':b},
        footprint='Resistor_SMD:R_0603_1608Metric',mpn='RC0603FR-0733RL')
for ref,x,value,mpn in [('C401',335.28,'100nF 16V X7R','GRM188R71C104KA01D'),('C402',365.76,'1uF 16V X7R','GRM188R71C105KA12D')]:
    W.component('Device:C',ref,value,x,149.86,{'1':'+3V3','2':'GND'},footprint='Capacitor_SMD:C_0603_1608Metric',mpn=mpn)
W.component(port[1],'X401','Existing U1 pads - boundary only',76.2,81.28,
    {'27':'HOST_CLK','28':'HOST_MOSI','61':'HOST_MISO','81':'DATA_CS_N'},footprint='',refpos=(30.48,53.34))
for i,obj in enumerate(W.objects):
    if '(reference "X401")' in obj:W.objects[i]=obj.replace('(in_bom yes)','(in_bom no)').replace('(on_board yes)','(on_board no)')
for ref,x,net in [('#FLG401',335.28,'+3V3'),('#FLG402',365.76,'GND')]:W.component('power:PWR_FLAG',ref,'PWR_FLAG',x,86.36,{'1':net},footprint='')
W.text('APPROVAL PROPOSAL B. U401 and all shown passives are NOT integrated in production.\nSPI2, mode0, standard SPI/FASTRD at20MHz initially; no QPI/DTR/Quad wiring.\nCLK U1.27/GPIO12; MOSI U1.28/GPIO13; MISO U1.61/GPIO34; CS U1.81/GPIO53.\nCompared with proposal A, ONLY CS53/MISO34 are swapped; production assignments remain NC.\nCS53 is non-strapping. MISO34 IS still a strap: R407 defines HIGH while CS is high and flash DO is Hi-Z.\nHIGH selects USB JTAG only when strap-select eFuse policy enables it; does not change boot-flash voltage.\nAll chosen GPIO rails and flash VCC use system regulated3.3V; no VO4 or internal boot-bus connections.\nR407 is on HOST side of R406. Do not add a3.3V pull into any VO4 GPIO.',25.4,194.31,1.05)
W.text('100nF close to flash pins8/4;1uF local bulk. CS/WP/HOLD10k pulls to SAME VCC rail.\n33R CLK/DI at P4 source; DO33R at flash source. Values are initial SI candidates for manual layout/tests.\nEP9 is a library land ID, not a ninth signal; GND permitted by Winbond technical FAQ.\nHold CS high through ramp; wait >=20us before read and >=5ms before write after valid VCC.\nKeep QE=0, ADP=0; pin7 default HOLD_N high. No unreviewed OTP/status programming or charge enabling.\nFour-layer PCB, production schematic, BOM, GPIO map and all placements/routing remain unchanged.\nActual module revision/eFuse and reset/brownout behaviour require identification and physical qualification.\nDesigner approval required for this exact mapping,flash,land and passive BOM. DESIGN IN PROGRESS.',25.4,248.92,1.05)
header=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{W.id}") (paper "A3") (title_block (title "Phase23B - photo flash approval circuit") (date "2026-10-21") (rev "proposal-B") (company "pop!calc"))'
text=header+' (lib_symbols '+''.join(sx.dumps(x) for x in W.libs.values())+')\n'+'\n'.join(W.objects)+' (embedded_fonts no))\n'
(P/'photo-flash-review.kicad_sch').write_text(text,encoding='utf8')
pr=json.loads((ROOT/'popcalc.kicad_pro').read_text());pr['erc']['erc_exclusions']=[]
(P/'photo-flash-review.kicad_pro').write_text(json.dumps(pr,indent=2)+'\n')
assert hashlib.sha256(board.read_bytes()).hexdigest()==before
print('Proposal B built separately: CS53/MISO34,47k strap pull,10 physical candidate parts. Production untouched.')
