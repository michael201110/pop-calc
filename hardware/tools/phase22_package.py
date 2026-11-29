"""Publish review-only candidate data and update the existing decision register."""
from pathlib import Path
import csv,json
R=Path(__file__).resolve().parents[2];P=R/'hardware/rev1/proposals/phase22';V=R/'hardware/validation/phase22'
def write(name,rows):
    with (P/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

batteries=[
 dict(MPN='Liter Energy SD605090',capacity_mAh=3800,nominal_Wh=14.06,charge_V='UNKNOWN manufacturer limit',
      charge_A='UNKNOWN',discharge_A='UNKNOWN',protection='Seller claims protected; thresholds not documented',
      NTC='Not documented',connector='Not documented',dimensions_mm='Seller approx87x49.2x6; no toleranced finished drawing',
      price='EUR19.80 reseller category listing; no delivered UK quote',UK_availability='Not confirmed',
      compatibility='Exact-format lead only; NOT charge-ready',source='https://akkuplus.de/Liter-Energy-Battery?qf=2'),
 dict(MPN='Akyga AKY0899 / LP606090 4000mAh',capacity_mAh=4000,nominal_Wh=14.8,charge_V='4.2',
      charge_A='0.8 standard;4 max per approval sheet',discharge_A='4 max; temperature and PCM coordination required',
      protection='PCM+NTC documented; exact protection thresholds/harness curve still required',
      NTC='Third lead claimed; R25/B/tolerance not specified in approval sheet',
      connector='Approval sheet says Molex2053410203; do not assume JST compatibility',
      dimensions_mm='Finished max61x92.5x6.5 excluding leads; drawing measurement300gf, not swelling qualification',
      price='RFQ; no public unit price',UK_availability='Ropla shows0 stock; UK supply unconfirmed',
      compatibility='Current setting compatible in principle;0..45C permission and fit unresolved; NOT605090',
      source='https://www.elektronik.ropla.eu/en/magazyn/magazyn/?ic=AKY0899'),
 dict(MPN='Honcell HCP606090NW',capacity_mAh=4000,nominal_Wh=14.8,charge_V='4.2',
      charge_A='0.8 standard;4 max subject to conditions',discharge_A='4 continuous subject to temperature;6 burst only3..4ms',
      protection='S8261DAI +2MOSFETs in archived pack document; fault trip7..20A is NOT permissible continuous current',
      NTC='PCM reference10k1% B3435; accessible sensor lead and tolerance need ordering drawing',
      connector='Wired pack, no qualified connector',dimensions_mm='Pack drawing60x92.5x6 max at delivery; bare cell after-cycle max6.48; harness/swelling confirmation needed',
      price='Manufacturer RFQ',UK_availability='UK stock/import terms not confirmed',
      compatibility='Current plausible; direct B3435 TS does not guarantee0..45C; NOT605090',
      source='https://www.honcell.com/ ; archived manufacturer pack PDF: hardware/validation/phase19d/honcell606090.pdf'),
 dict(MPN='THOR-606090, PCM plus requested NTC configuration',capacity_mAh=4000,nominal_Wh=14.8,
      charge_V='4.20+/-0.03',charge_A='0.8 standard;4 max advertised as model-specific',
      discharge_A='4 max advertised as model-specific; signed specification required',
      protection='PCM included per manufacturer; exact thresholds RFQ',NTC='Optional factory configuration; curve/3wire order code unresolved',
      connector='PH2.0 or Molex1.25 configurable; exact manufacturer series/polarity RFQ',
      dimensions_mm='6x60x92 with PCM; +/-0.2T and +/-0.5W/L stated; finished max and aging envelope RFQ',
      price='RFQ; samples MOQ10 per page',UK_availability='No confirmed UK stock or delivered quote',
      compatibility='Candidate for specified custom harness; NOT605090 and not qualified',source='https://thorbattery.com/product/thor-606090/'),
 dict(MPN='YDL606090, NTC option',capacity_mAh=4000,nominal_Wh=14.8,charge_V='4.2 chemistry claimed; signed tolerance not supplied',
      charge_A='0.8 standard;2 max per0.5C listing',discharge_A='2 max PCM limit',protection='PCM2A limit advertised',
      NTC='Order option; no verified curve',connector='PH2.0 default2pin; NTC requires agreed3wire configuration',
      dimensions_mm='60x92x6 listing vs60x90x6 description; finished tolerances unresolved',
      price='USD5.99 displayed; MOQ10 banner conflicts with4..9 price tier; NTC price not established',UK_availability='Shipping/stock not confirmed',
      compatibility='REJECT as current high-load candidate:2A below existing2.32..2.61A planning input; no motor margin',
      source='https://ydlbattery.com/products/3-7v-4000mah-606090-lithium-polymer-ion-battery-1')]
write('battery-candidates.csv',batteries)

footprints=[]
def fp(ref,mpn,geometry,land,gate,source):
    footprints.append(dict(reference=ref,classification='COMPONENT SELECTION REQUIRED; mechanical confirmation also required',
        candidate_only=mpn,dimensions_or_height_mm=geometry,candidate_land=land,
        unresolved_mapping_or_selection=gate,source=source,production_assignment='UNCHANGED; unassigned'))
usb='Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal'
ph3='Connector_JST:JST_PH_S3B-PH-SM4-TB_1x03-1MP_P2.00mm_Horizontal'
ph2='Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal'
fp('J1','GCT USB4105-GF-A','Top SMT; exact envelope/stake suffix from drawing required',usb,
   'Native named contacts inclSH match existing symbol; choose plating/stake/access; no5A source permission inferred',
   'https://gct.co/files/drawings/usb4105.pdf ; https://gct.co/files/specs/usb4105-spec.pdf')
fp('J2','JST S3B-PH-SM4-TB(LF)(SN), ONLY if chosen pack harness mates','9.9 body width;2mm pitch; full height/mating depth per drawing',ph3,
   'Pack1+/2GND/3NTC must match harness; MP pad needs explicit treatment; Akyga Molex is NOT this connector',
   'https://www.jst-mfg.com/product/pdf/eng/ePH.pdf')
fp('J3','JST S2B-PH-SM4-TB(LF)(SN)','7.9 body width;2mm pitch',ph2,
   'Pin1 regulated3.3V;2GND; MP treatment and mating access; peak current qualification',
   'https://www.jst-mfg.com/product/pdf/eng/ePH.pdf')
fp('J4','JST S3B-PH-SM4-TB(LF)(SN)','9.9 body width;2mm pitch',ph3,
   'Pin1 targetRX;2targetTX;3GND; adapter-off behavior/MP/mating access',
   'https://www.jst-mfg.com/product/pdf/eng/ePH.pdf')
fp('JP1','Harwin M20-9990246 plus separately chosen removable shunt','5.08x2.54;8.64 above board,3.0 tails',
   'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical; verify drill/drawing',
   'Tall service-only candidate; fit not approved; normally OPEN/no shunt; lower-height alternative requires separate MPN',
   'https://www.harwin.com/products/M20-9990246')
for ref in ['SW50','SW51','SW52']:
    fp(ref,'Panasonic EVP0AFB65 (reuse geometry candidate, not service approval)',
       '3.0x2.6x0.65 nominal;0.15 travel;1.6N', 'popcalc:SW_Panasonic_EVP0AFB65_3x2.6mm',
       'NO2terminal switch;10uA2V minimum rating; validate access, reset/strap timing and existing pin grouping',
       'https://industry.panasonic.com/global/en/products/control/switch/light-touch/number/evp0afb65')
fp('SW53','C&K JS102011SAQN','9mm case/2mm travel drawing; actuator/tails expand envelope',
   'Button_Switch_SMD:SW_SPDT_CK_JS102011SAQN',
   'Existing symbol2pins vs candidateSPDT3; approve pole mapping/unused throw;4.4uA REG_EN below typical dry-contact evidence',
   'https://www.ckswitches.com/media/1422/js.pdf')
fp('D50','LiteOn LTST-C190KGKT yellow-green, colour approval needed','1.6x0.8 footprint; verify exact0.8T drawing',
   'LED_SMD:LED_0603_1608Metric; polarity verification required',
   'Symbol1cathode/2anode; optics at actual~1mA not20mA catalogue; front access and exam requirements',
   'https://optoelectronics.liteon.com/upload/media/service/Publications/2017ProductCatalog/2017LiteOnCatalog.pdf')
write('footprint-candidates.csv',footprints)

old=V/'before-trackers/component-decisions.csv'
rows=list(csv.DictReader(old.open(newline='',encoding='utf8')))
updates={
 'SD power / signals':('Five-IC supervised review: NVT4858HKZ,TPS22916CYFPR,SN74AXC2T45DCTR,TPS3808G15DBVR,SN74AUP1G08DBVR;1k bleed',
   'Supplier-supported fixed3.3V bank or approved reassignment; switch-only rejected',
   'Approve1.8V bank/GPIO48 and supervised prototype BOM; partial-rail supplier proof still mandatory',
   'NXP requires4layers; estimated90..150mm2 parts/fanout, not placement',
   'Intermediate-rail isolation not proven; do not integrate as a closed design',
   'https://www.nxp.com/docs/en/data-sheet/NVT4858.pdf ; https://www.nxp.com/docs/en/application-note/AN13158.pdf',
   'GBP4..7 planning budget, NOT verified quote; earlier3IC GBP2.11 is historical'),
 'Battery':('Request exact605090 factory3wire PCM+NTC pack specification; compare Akyga AKY0899,Honcell HCP606090NW,THOR-606090 without substituting',
   'Approve a documented606090 alternative only after Fusion fit; YDL2A candidate rejected for high-load plan',
   'Keep605090 requirement/custom pack route or approve which larger pack to evaluate',
   '6mm nominal cell is not finished maximum;61x92.5x6.5 Akyga example exceeds old cavity',
   'No manufacturer-qualified exact605090/NTC/connector combination found',
   'https://www.elektronik.ropla.eu/en/magazyn/magazyn/?ic=AKY0899 ; https://thorbattery.com/product/thor-606090/',
   'Exact-format seller EUR19.80; THOR/Akyga/Honcell RFQ; UK delivery unverified'),
 'Camera carrier':('A: stationary support on unified PCB is preferred packaging direction, conditional on selected-head pinout; C: official PiV2 best-documented R&D comparison',
   'B: dedicated custom carrier requires explicit exception to single-board policy; C substitution requires approval',
   'Retain selected114992267 and obtain supplier pinout, or approve complete documented module comparison',
   'Selected-head complete dimensions/mass unknown; PiV2 documented board envelope is not transferable',
   'Raw-head endpoint and ESP-IDF IMX219 driver remain unverified',
   'https://datasheets.raspberrypi.com/camera/camera-v2-schematics.pdf ; https://components.espressif.com/components/espressif/esp_cam_sensor/versions/2.6.0/readme',
   'Head USD9.90; PiHutSC0023 GBP14.40 incVAT soldout; support/flex extra'),
 'Moving camera cable':('Molex15166 ultra-flex or15366 shielded are documentary candidates; request SAME cable cycle/radius and CSI impedance guarantee',
   'Custom controlled-impedance dynamic FPC sized after Fusion travel',
   'Approve flex/connector architecture after head endpoint and travel are known',
   '15166 .5mm family vs selected raw-head unknown pitch/contact face; bend envelope unqualified',
   '5M/1M family-cycle statements do not supply a radius/SI guarantee',
   'https://www.molex.com/content/dam/molex/molex-dot-com/en_us/pdf/solution-guides/987652-1121.pdf',
   'Exact SKU/length RFQ; no delivered quote'),
 'Motor mechanism':('Shortlist Pololu1097 LP6V150.58:1 and1596 LP6V986.41:1; actual torque/travel selected only from Fusion load',
   'ActuonixPQ12-100-6-S reference exceeds14mm outer depth; not a current fit candidate',
   'Choose mechanism, required speed/force, rail and feedback before motor selection',
   '10x12mm motor cross-section; shaft/terminals and tolerances additional; no fit claimed',
   '6V data not valid at raw1S voltage; stall is theoretical and can destroy gearbox',
   'https://www.pololu.com/product/1097/specs ; https://www.pololu.com/product/1596/specs',
   'USD23.95 / USD35.95 manufacturer unit listings; no UK delivered quote'),
 'Motor driver / feedback':('DRV8837DSGR for small bridge or DRV8833PWP when hardware current regulation/fault is desired; require two limits and bounded moves',
   'DRV8210DSGR lower-voltage/autosleep candidate but higherR; no current-sense/fault substitute',
   'Choose driver/limits after motor; approve GPIO/ADC budget; no motor GPIO assigned',
   '2x2mm WSON bridge vs larger HTSSOP footprint plus shunt/decoupling; motor/flex keepout',
   'IC OCP not pinch-force protection; regeneration and startup/stall rail budget missing',
   'https://www.ti.com/lit/ds/symlink/drv8837.pdf ; https://www.ti.com/lit/ds/symlink/drv8833.pdf',
   'GBP1..4 IC planning allowance; not verified unit quote'),
 'Display / backlight':('Keep TFT-H035B22WVIST8N20; documented contact diagram. FH12-20S-0.5SH(55) candidate only; TPS61165DBVR LED candidate with2.61ohm derated setting',
   'Manufacturer matching driver for R&D; TPS7A2030PDBVR rail candidate ONLY after minimum-voltage/current contradiction resolved',
   'Confirm exact8N20 revision/contact1..5/mate and rail limits; approve supply/boost components after confirmation',
   '86.61x51.32x3.60+/-0.2 panel; Hirose14.1x6.4x2,0.3FPC vs panel0.30+/-0.10 needs thickness acceptance',
   'No LCD current limit; drawing3.0V minimum vs familytable2.7V; backlight current maximum not established',
   'https://www.hothmi.com/wp-content/uploads/2026/06/hothmi-3.5-inch-sunlight-readable-tft-mipi-st7701s.pdf ; https://www.hirose.com/en/product/p/CL0586-0524-9-55',
   'Prior panelUSD18 not reverified; connector/rails RFQ'),
 'Regulator manufacturing':('Retain TPS63070RNMR lands; approve local U4 pad9-10/10-11 .15mm rule ONLY after fab/assembler acceptance',
   'Different supplier/process; no package substitution recommended',
   'Approve exact1oz fabrication, mixed mask/stencil and scoped rule; U4 remains absent on PCB',
   'RNM0015A2.5x3mm15terminal; exact TI geometry; no EP16',
   'Global.20mm rules conflict; clean live DRC misses unplaced U4; no thick-copper shortcut',
   'https://www.ti.com/lit/ds/symlink/tps63070.pdf ; https://jlcpcb.com/capabilities/pcb-capabilities',
   'Supplier DFM/assembly quote required'),
 'Charging permission / TS':('JP1 OPEN; approve pack-specific fail-closed temperature permission before charging; direct nominal10kNTC insufficient',
   'Independent temperature-window/CE circuit after actual pack curve known',
   'Approve actual pack, current and thermal window before CE path can be enabled',
   'Sensor bonded/located per pack and isolated from regulator heat; harness and protection routing',
   'BQ0.443..0.553A plus TS tolerance and thermal gradients; no0..45C guarantee',
   'https://www.ti.com/lit/ds/symlink/bq24074.pdf',
   'Pack-specific permission circuit RFQ'),
 'USB-C connector J1':('GCT USB4105-GF-A exact candidate with native named pad coverage; retainFS sink topology',
   'Different retention/stake suffix after access/board thickness review',
   'Approve connector suffix/mating geometry and whole-port protection/source policy',
   'Manufacturer dimension drawing/stake suffix required; no relocation',
   'Connector5A capability does not grant advertised or authorised USB input current',
   'https://gct.co/files/specs/usb4105-spec.pdf ; https://gct.co/files/drawings/usb4105.pdf',
   'No verified unit quote'),
 'Other unselected physical parts':('Exact candidates for all10 in footprint-candidates.csv; PanasonicEVP0AFB65 service switches,PH headers,Harwin lab jumper,CK slide,LiteOn LED',
   'Lower-height service headers/slide only after access and dry-contact specification',
   'Approve each MPN and mating/pole/MP/polarity mapping; no existing service MPN approved',
   'Harwin8.64mm height unacceptable in many zones; PH mating envelope and SPDT3pins need review',
   'Microamp OFF contact reliability, pack polarity and adapter backpower remain',
   'https://industry.panasonic.com/global/en/products/control/switch/light-touch/number/evp0afb65 ; https://www.harwin.com/products/M20-9990246',
   'MPN-dependent RFQ; no invented BOM total'),
 'Internal flash / partitions':('Retain module16MiB; review CSV revalidated,2x4MiBOTA+6MiBassets+512KiBjournal; essential UI stays bundled in apps',
   'Split assets into2x3MiB if independent atomic asset OTA becomes mandatory; no new flash',
   'Approve partition/migration and core-asset fallback policy; backend implementation separate',
   'No carrier footprint or PCB area added',
   'Single assets bank is not atomic OTA; session adapter and encrypted writes not implemented',
   'https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-guides/partition-tables.html',
   'No additional hardware cost; SD optional and currently electrically blocked'),
 'Module/RF / two-layer feasibility':('Four layers recommended; NXP AN13158 explicitly minimum4 for recommendedSDtranslator. Candidate JLC04161H-3313 stack, not adopted',
   'Two-layer carrier remains separate investigation needing approved different interface evidence/waiver',
   'Approve4layers or require a manufacturer-supported2layer path; identify module/antenna revision',
   'Same1.6mm finished thickness possible; reference dielectric and antenna window matter',
   'MIPI return breaks, RF sleeve and shared bank; noSI/EMI measurement',
   'https://www.nxp.com/docs/en/application-note/AN13158.pdf ; https://jlcpcb.com/impedance',
   'OSH3board area formula USD107.71 two /215.41 four before delivery/tax; two-layer RNM DFM fails minimum as published'),
 'Exam and mechanical release':('Keep user design180x95x14,49keys,oneboard,charge disabled; noCAD changes',
   'Resolve conflicts inside Fusion; no external enclosure modelling',
   'Approve product/exam requirements and physical qualification programme',
   'Pack/motor/sharedZ and insertion still unqualified',
   'Successful ERC/host tests are not mechanical/safety/exam qualification',
   'docs/phase21-handover.md',
   'Prototype total cannot be quoted before choices')}
for row in rows:
    key=row['area'];u=updates[key]
    for k,value in zip(['recommended_solution','alternative_solution','exact_decision','mechanical_requirements','main_engineering_risk','source_urls','verified_price_or_budget'],u):row[k]=value
    row['recommendation']=u[0];row['alternatives']=u[1];row['approximate_cost']=u[6]
    row['designer_approval_required']='YES; recommendations are NOT approved selections'
    row['electrical_compatibility']=row['verified']+' '+u[4]
    row['evidence_status']='REVIEW CANDIDATE / documented boundaries; no physical qualification'
    row['schematic_unlock']='See exact decision; supplier evidence must precede integration where specified'
    if key=='SD power / signals':row['verified']='Phase22 fiveIC reviewed connectivity;29 physical +3 nonphysical blocks; intermediate supply bands explicitly uncertified, not electrical closure'
    if key=='Module/RF / two-layer feasibility':row['verified']='New NXP four-layer minimum changes prior two-layer optimism for NVT option; production remains two layers'
rank=['SD power / signals','Module/RF / two-layer feasibility','Display / backlight','Camera carrier','Battery',
      'Charging permission / TS','Motor mechanism','Motor driver / feedback','Moving camera cable',
      'USB-C connector J1','Other unselected physical parts','Regulator manufacturing','Internal flash / partitions','Exam and mechanical release']
for row in rows:row['priority']=str(rank.index(row['area'])+1)
rows.sort(key=lambda r:int(r['priority']))
dest=R/'hardware/rev1/component-decisions.csv'
with dest.open('w',newline='',encoding='utf8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
table='| Area / status | Current component | Recommended solution | Alternative | Price / scope | Electrical compatibility | Mechanical requirement | Main risk | Source | Exact decision |\n'
table+='|'+'---|'*10+'\n'
for row in rows:
    links='; '.join('[source]('+u.strip()+')' if u.strip().startswith('https://') else u.strip() for u in row['source_urls'].split(' ; '))
    cols=[row['priority']+' '+row['area']+' — RECOMMENDATION ONLY',row['current_part'],row['recommended_solution'],row['alternative_solution'],row['verified_price_or_budget'],
          row['verified'],row['mechanical_requirements'],row['main_engineering_risk'],links,row['exact_decision']]
    table+='| '+' | '.join(x.replace('|','/').replace('\n',' ') for x in cols)+' |\n'
md='# Hardware completion tracker — Phase 22\n\nUpdated21 October2026. **DESIGN IN PROGRESS.** All proposed parts/architectures require the lead designer’s approval. No production CAD, GPIO, rules or layer change. Charging remains disabled.\n\n'
md+='This is the existing register, with the [same machine-readable CSV](../rev1/component-decisions.csv). The [consolidated handover](../../docs/phase22-handover.md) supplies calculations, diagrams and validation. Phase22 restores no implied approvals from older phases.\n\n'+table
(R/'hardware/docs/component-selection.md').write_text(md,encoding='utf8')
(P/'decision-table.md').write_text(table,encoding='utf8')
print('Updated existing14-row register; candidate CSVs only; no selections adopted.')
