"""Source-derived electrical/selection contracts, not hardware approval.

Generate before/after implementing notes only. Never creates live circuitry,
selects parts, changes GPIOs or imports schematic changes into a PCB.
"""
from pathlib import Path
import csv,itertools,json,math
H=Path(__file__).resolve().parents[1];V=H/'validation/phase20';P=H/'rev1/proposals/phase20'
P.mkdir(parents=True,exist_ok=True)
x=json.loads((H/'rev1/connectivity.json').read_text())
def value(ref):
    text=x[ref]['value'].split()[0]
    for suffix,scale in [('k',1000),('M',1000000)]:
        if text.endswith(suffix):return float(text[:-1])*scale
    return float(text)
rt,rb=value('R30'),value('R31');et,eb=value('R33'),value('R34');at,ab=value('R4'),value('R5')
corners=lambda t,b:itertools.product((t*.99,t*1.01),(b*.99,b*1.01))
vout=[vf*(1+t/b)+i*t for t,b in corners(rt,rb) for vf in (.8*.99,.8*1.03) for i in (-100e-9,100e-9)]
en={}
for name,threshold in [('falling',(.67,.73)),('rising',(.77,.83))]:
    vals=[v*(1+t/b)+i*t for t,b in corners(et,eb) for v in threshold for i in (-.2e-6,.2e-6)]
    en[name]=dict(min_V=min(vals),max_V=max(vals))
adc={str(v):max(v*b/(t+b) for t,b in corners(at,ab)) for v in (4.2,4.24)}
result=dict(scope='Datasheet DC corner calculation; no measured performance or transient/stability claim',
    regulator_nominal_V=.8*(1+rt/rb),regulator_pfm_divider_bias_corner_V=[min(vout),max(vout)],
    assumptions='1% dividers, PFM -1/+3% at VIN>=3V, independent +/-100nA FB leakage budget; excludes transients',
    enable_threshold_static_corners=en,enable_assumptions='1% divider, EN threshold bounds and +/-0.2uA input current; switch/PCB leakage excluded',
    ADC_resistor_only_max_V=adc,ADC_scope='At specified pack voltage; excludes transistor, ADC and capacitor leakage/charge injection',
    PG='R35 pulls PG to REG_3V3; test-point only; no MCU reset or firmware telemetry connection',
    charger_disabled=True,RISET_ohms=value('R2'),charge_setting_A=[797/(value('R2')*1.01),975/(value('R2')*.99)],
    hardware_substitutions=False)
(V/'electrical-calculations.json').write_text(json.dumps(result,indent=2)+'\n')

req={
 'J1':('USB2 device/sink; separate5.1k Rd; no PD/host claim','Exact USB2 Type-C contacts/mate/retention; paired DP/DM and all VBUS/GND; physical SH required','Sink voltage/current policy incl CC/VBUS surge, ESD and suspend; do not infer current from connector rating'),
 'J2':('Protected1S pack, NTC separate from power return','Cavity1 pack+,2 GND,3 pack-coupled NTC; reconcile with actual harness drawing, never assume JST polarity','Worst case load + motor and protection/fuse/harness; voltage up to approved pack max; no charge enable'),
 'J3':('Isolated regulated3.3V bench input; no5V path','Pin1 regulated bench3.3V,2GND; no simultaneous regulator/bench shunts','Supply current for actual system; JP3 changed only unpowered, one shunt; bench backfeed tests'),
 'J4':('3.3V logic C6 service UART, no power pin','Pin1 target RX from adapter TX;2 target TX to adapter RX;3GND','Adapter/output-off behavior and back-power isolation; not an RS232 voltage interface'),
 'JP1':('Lab charge permission; OPEN required','Pins1 CE disable net,2GND; removable normally-open/unpopulated implementation','R3 path about0.44mA at4.4V SYS_RAW; dry-circuit contacts; must not enable without pack/temperature qualification'),
 'SW50':('P4 reset, active LOW','Normally-open contact toGND; CHIP_PU reset with existing10k and1uF','About0.33mA pull current at3.3V, low-level signal contact; compatible access/height; no mains switch assumption'),
 'SW51':('P4 boot strap, active LOW','Normally-open contact toGND on GPIO35 reservation','About0.33mA pull current; actual silicon boot mode/release timing and access'),
 'SW52':('C6 boot strap','Normally-open contact toGND on documented C6 boot net; separate GPIO8 enable pull remains','Module internal pull interaction/boot timing and low-current contact compatibility'),
 'SW53':('OFF while closed, not battery disconnect','Maintained contact if persistent OFF wanted; shorts REG_EN toGND','R33 path about4.4uA at4.4V; dry-circuit/leakage specifications and exact mechanics; no cell isolation claim'),
 'D50':('Exam-request indication only, not trusted isolation','Symbol1 cathode toGND,2anode via R11; chosen package must map this polarity','Colour/Vf/luminous intensity at aboutmA; R11 draft1k; max GPIO current and eye/readability; no compliance indication'),
}
with (P/'unassigned-part-requirements.csv').open('w',newline='',encoding='utf8') as f:
    w=csv.writer(f);w.writerow(['reference','present_value','exact_live_pin_nets','electrical_role','required_selection_evidence','rating_and_validation','status'])
    for r,(role,evidence,rating) in req.items():
        assert not x[r]['footprint'],r
        w.writerow([r,x[r]['value'],json.dumps(x[r]['pins'],sort_keys=True),role,evidence,rating,'DESIGNER PART SELECTION REQUIRED; no footprint assigned'])

host={net.lstrip('/'):(ref,pin) for ref,c in x.items() if ref=='U1' for pin,net in c['pins'].items() if not net.startswith('unconnected-')}
panel={1:('UNCONFIRMED non-touch',''),2:('UNCONFIRMED non-touch',''),3:('UNCONFIRMED non-touch',''),4:('UNCONFIRMED non-touch',''),5:('UNCONFIRMED non-touch',''),
 6:('VCI','qualified panel rail required'),7:('IOVCC','qualified IO rail required'),8:('GND','GND'),9:('D1+','DSI_DATAP1'),10:('D1-','DSI_DATAN1'),
 11:('GND','GND'),12:('CLK+','DSI_CLKP'),13:('CLK-','DSI_CLKN'),14:('GND','GND'),15:('D0+','DSI_DATAP0'),16:('D0-','DSI_DATAN0'),
 17:('GND','GND'),18:('RESET','LCD_RESET_N'),19:('LEDK','constant-current boost sink/output requirement'),20:('LEDA','LED string supply requirement')}
with (P/'display-integration-plan.csv').open('w',newline='',encoding='utf8') as f:
    w=csv.writer(f);w.writerow(['manufacturer_reference_contact','reference_function','existing_module_reservation','module_pad','live_connection_added','closure_gate'])
    for pin,(signal,net) in panel.items():
        pad='Ground plane; all module GND pads' if net=='GND' else host.get(net,('',''))[1]
        w.writerow([pin,signal,net,pad,'NO','Exact delivered TFT-H035B22WVIST8N20 non-touch V3-0 revision, FPC face/mate and rails/sequence approval'])
cam=[]
for net in ['CSI_DATAP0','CSI_DATAN0','CSI_DATAP1','CSI_DATAN1','CSI_CLKP','CSI_CLKN','CTRL_SDA','CTRL_SCL','CAM_RESET_N','CAM_PWDN','CAM_PWR_EN','CAM_POSITION_N']:
    assert net in host,net
    cam.append(dict(existing_net=net,module_pad=host[net][1],selected_sensor_contact='UNKNOWN; not inferred from Pi reference',
                    boundary='Host reservation verified; selected Seeed114992267 head/carrier endpoint not verified'))
crosswalk={'CSI_DATAN1':20,'CSI_DATAP1':21,'CSI_DATAN0':23,'CSI_DATAP0':24,'CSI_CLKN':26,'CSI_CLKP':27}
(P/'camera-host-contract.json').write_text(json.dumps(dict(selected='Seeed114992267 IMX219-77',
    reservations=cam,support_reference='Pi V2.1 has1.2/1.8/2.8V,24MHz and30-contact raw connector; not selected-head pinout',
    unallocated=['XCLK source/GPIO','motor/driver outputs','second independent limit input'],
    reference_crosswalk_not_selected_head=[dict(host_net=n,module_pad=host[n][1],Pi_reference_J2_contact=pin,selected_Seeed_contact_verified=False) for n,pin in crosswalk.items()],
    clock_distinction='Pi reference J2 contact7 MCLK is24MHz input, NOT the differential MIPI clock on contacts26/27. No XCLK GPIO/oscillator selected.',
    routing='Two CSI data pairs plus clock; preserve polarity and continuous return. Reference routing targets are not verified end-to-end module/flex timing; widths require an actual fabrication stack-up.',
    reference_MIPI_targets=dict(differential_ohms=100,tolerance_percent=10,intra_pair_skew_mm=.254,inter_pair_skew_mm=.762,
       source='https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html#mipi',
       PCB_rules_applied=False,two_layer_feasibility_verified=False),
    cable='Dynamic bend radius/stroke/cycles AND CSI impedance must be supported by the same selected assembly; connector mismatch unresolved',
    live_wiring_changes=False),indent=2)+'\n')

# Source-based SD hazard matrix. Expected failures are recorded, not hidden by a PASS label.
states=[]
for name,system,vio,present in [('off',0,0,True),('startup-bank-off',3.3,0,True),('reset-1v8',3.3,1.8,True),
 ('normal-if-configured3v3',3.3,3.3,True),('deep-sleep-bank-off',3.3,0,True),
 ('card-removed',3.3,1.8,False),('card-inserted-host1v8',3.3,1.8,True),
 ('powerdown-bank-first',3.3,0,True),('partial-VO4-loss',3.3,0,True)]:
    # Current R46-R50 are physically tied to system3.3; inserted card can have its own pull.
    pull_unsafe=system>vio+.3
    card_backfeed=present and system>vio+.3
    states.append(dict(state=name,system_V=system,host_V=vio,socket_supply_V=system,card_present=present,
        current_external_pull_exceeds_host_rail=pull_unsafe,possible_card_internal_pull_path=card_backfeed,
        release_status='BLOCKED' if pull_unsafe or card_backfeed else 'No static overvoltage in this idealized state; not a full qualification'))
assert sum(z['current_external_pull_exceeds_host_rail'] for z in states)==7
(V/'sd-live-state-gates.json').write_text(json.dumps(dict(scope='Worst-case voltage-domain check only; no diode-current/transient simulation',
    live_pull_refs=['R46','R47','R48','R49','R50'],states=states,overall='BLOCKED pending approved complete19D proposal'),indent=2)+'\n')
print(json.dumps(result,indent=2));print('Generated10 part requirements,20 display contacts,12 camera host reservations and9 SD state checks.')
