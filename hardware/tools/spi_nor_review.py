"""Build an isolated review sheet, never connect it to production hierarchy."""
from kicad_native import *
import hashlib

P=ROOT/'rev1/proposals/spi-nor';P.mkdir(parents=True,exist_ok=True)
board=ROOT/'popcalc.kicad_pcb';before=hashlib.sha256(board.read_bytes()).hexdigest()
F='Package_SON:WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm'
D='https://www.winbond.com/resource-files/W25Q512JV%20DTR%20RevD%2006292020%20133.pdf'
s=copy.deepcopy(library('Memory_Flash:W25Q128JVE'));old=s[1].split(':')[-1]
s[1]='spi_review:W25Q512JVEIM'
for sub in children(s,'symbol'):sub[1]=sub[1].replace(old,'W25Q512JVEIM')
for prop_ in children(s,'property'):
    if prop_[1]=='Value':prop_[2]='W25Q512JVEIM'
    if prop_[1]=='Datasheet':prop_[2]=D
cache[s[1]]=s
# Project-created review symbol derived from the installed KiCad symbol, with
# manufacturer pad mapping checked independently. Not claimed as vendor ECAD.
lib=copy.deepcopy(s);lib[1]='W25Q512JVEIM'
(P/'spi-review.kicad_sym').write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor") '+sx.dumps(lib)+')\n',encoding='utf8')
(P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "spi_review") (type "KiCad") (uri "${KIPRJMOD}/spi-review.kicad_sym") (options "") (descr "Review only; no production assignment")))\n')
W=Sheet('spi-nor-review','REVIEW ONLY - 64MiB data flash - not integrated',1);W.count=40100
pins=W.component(s[1],'U401','W25Q512JVEIM',182.88,86.36,
    {'1':'DATA_CS_N','2':'DATA_DO','3':'DATA_WP_N','4':'GND','5':'DATA_DI','6':'DATA_CLK',
     '7':'DATA_HOLD_N','8':'+3V3','9':None},footprint=F,mpn='W25Q512JVEIM',refpos=(170.18,63.5))
# Join adjacent ground/EP terminals visibly rather than overlapping two labels.
W.objects=[x for x in W.objects if not x.startswith('(no_connect')]
W.wire(pins['4'][:2],pins['9'][:2])
for ref,x,net in [('R401',91.44,'DATA_CS_N'),('R402',121.92,'DATA_WP_N'),('R403',152.4,'DATA_HOLD_N')]:
    W.component('Device:R',ref,'10k 1%',x,149.86,{'1':'+3V3','2':net},footprint='Resistor_SMD:R_0603_1608Metric')
for ref,x,a,b in [('R404',228.6,'HOST_CLK','DATA_CLK'),('R405',259.08,'HOST_MOSI','DATA_DI'),('R406',289.56,'DATA_DO','HOST_MISO')]:
    W.component('Device:R',ref,'33R 1% tuning',x,149.86,{'1':a,'2':b},footprint='Resistor_SMD:R_0603_1608Metric')
for ref,x,value in [('C401',335.28,'100nF 10V X7R'),('C402',365.76,'1uF 10V X7R')]:
    W.component('Device:C',ref,value,x,149.86,{'1':'+3V3','2':'GND'},footprint='Capacitor_SMD:C_0603_1608Metric')
W.component('Connector_Generic:Conn_01x04','X401','EXISTING U1 pads - NOT a physical connector',76.2,81.28,
    {'1':'HOST_CLK','2':'HOST_MOSI','3':'HOST_MISO','4':'DATA_CS_N'},footprint='',refpos=(30.48,53.34))
# This interface is a diagrammatic boundary, excluded from production BOM/PCB.
for x in range(len(W.objects)):
    if '(reference "X401")' in W.objects[x]:
        W.objects[x]=W.objects[x].replace('(in_bom yes)','(in_bom no)').replace('(on_board yes)','(on_board no)')
for ref,x,net in [('#FLG401',335.28,'+3V3'),('#FLG402',365.76,'GND')]:
    W.component('power:PWR_FLAG',ref,'PWR_FLAG',x,86.36,{'1':net},footprint='')
W.text('PROPOSAL ONLY. U401 is NOT in the production schematic, BOM or PCB.\nInitial standard SPI, mode0, 20MHz; DIO read is an optional measured firmware step.\nX401.1 = U1 pad27 / GPIO12 / HOST_CLK; X401.2 = pad28 / GPIO13 / HOST_MOSI.\nX401.3 = U1 pad81 / GPIO53 / HOST_MISO; X401.4 = pad61 / GPIO34 / DATA_CS_N.\nGPIO34 is a strap: 10k CS pull-up selects USB JTAG when strap-select is enabled; verify actual eFuses/module lot.\nVCC from regulated +3V3 (JP3 centre / module ESP_3V3), never VO4 pad66 or the boot-flash MSPI bus.\n3.3V bank pins only; no GPIO39-48 connection. No flash-independent power gate.\nPin7 held high, HOLD/RST default retained. No QPI or Quad GPIO connections in this proposal.',25.4,194.31,1.05)
W.text('33R parts are initial SI tuning candidates: CLK/DI at P4 source, DO at flash source; values require scope verification.\n100nF at pins8/4 plus 1uF local bulk. Keep EP9 at GND; EP9 is the library land identifier, not a ninth signal.\nPackage E 8x6mm / 0.8mm maximum body height; mounted solder/clearance and assembly stencil still need review.\nCS must follow supply during ramp; wait >=5ms after a valid rail before writes; no data-loss-free brownout claim.\nPrepare layout only after designer approves this exact device, GPIO34 strap use, connections and passive values.\nREMAINING: actual module ID/rail sequencing, two-layer return paths, power-loss tests, exact passive procurement.\nCharging remains disabled. Existing16MB boot flash/partitions unchanged. DESIGN IN PROGRESS.',25.4,248.92,1.05)
header=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{W.id}") (paper "A3") (title_block (title "SPI NOR storage - REVIEW ONLY") (date "2026-10-21") (rev "proposal1") (company "pop!calc")))'
# Remove the final close so cached libraries and objects belong to the sheet.
text=header[:-1]+' (lib_symbols '+''.join(sx.dumps(x) for x in W.libs.values())+')\n'+'\n'.join(W.objects)+' (embedded_fonts no))\n'
(P/'spi-nor-review.kicad_sch').write_text(text,encoding='utf8')
# Copy normal schematic rules only into the isolated review project.
pr=json.loads((ROOT/'popcalc.kicad_pro').read_text());pr['erc']['erc_exclusions']=[]
(P/'spi-nor-review.kicad_pro').write_text(json.dumps(pr,indent=2)+'\n')
assert hashlib.sha256(board.read_bytes()).hexdigest()==before
print('Created isolated review schematic and symbol; production untouched.')
