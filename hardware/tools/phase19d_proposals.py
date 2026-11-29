"""Generate and independently check REVIEW-ONLY storage/circuit calculations.

No firmware configuration, KiCad project or hardware selection is changed.
"""
from pathlib import Path
import csv, hashlib, json, math, struct, subprocess, sys

R = Path(__file__).resolve().parents[2]
V = R / 'hardware/validation/phase19d'
P = R / 'hardware/rev1/proposals/phase19d'
P.mkdir(parents=True, exist_ok=True)
rows = [
    ('nvs', 'data', 'nvs', 0x9000, 0x10000, ''),
    ('nvs_keys', 'data', 'nvs_keys', 0x19000, 0x1000, 'encrypted'),
    ('secure_nvs', 'data', 'nvs', 0x1a000, 0x6000, ''),
    ('otadata', 'data', 'ota', 0x20000, 0x2000, ''),
    ('phy_init', 'data', 'phy', 0x22000, 0x1000, ''),
    ('ota_0', 'app', 'ota_0', 0x30000, 0x400000, ''),
    ('ota_1', 'app', 'ota_1', 0x430000, 0x400000, ''),
    ('assets', 'data', '0x40', 0x830000, 0x600000, 'encrypted'),
    ('session_data', 'data', '0x41', 0xe30000, 0x80000, 'encrypted'),
    ('userfiles', 'data', 'fat', 0xeb0000, 0x150000, 'encrypted'),
]
path = P / '16mb-session-journal.csv'
with path.open('w', newline='') as f:
    f.write('# REVIEW ONLY; custom asset/journal adapters and migration NOT implemented.\n')
    f.write('# Secure init, flash encryption, keys and secure boot require a separate provision/recovery plan.\n')
    f.write('# Name,Type,SubType,Offset,Size,Flags\n')
    csv.writer(f).writerows((n,t,st,hex(o),hex(sz),fl) for n,t,st,o,sz,fl in rows)
gen = R / '.tools/idf/components/partition_table/gen_esp32part.py'
subprocess.run([sys.executable, str(gen), '--flash-size', '16MB', str(path), str(path.with_suffix('.bin'))], check=True)
subprocess.run([sys.executable, str(gen), str(path.with_suffix('.bin')), str(P/'partition-roundtrip.csv')], check=True)
raw = path.with_suffix('.bin').read_bytes()
decoded = []
for i in range(0, len(raw), 32):
    block = raw[i:i+32]
    if block[:2] != b'\xaa\x50':
        break
    magic, typ, st, off, size, name, flags = struct.unpack('<HBBII16sI', block)
    decoded.append((name.split(b'\0')[0].decode(), typ, st, off, size, flags))
assert len(decoded) == len(rows)
for a, b in zip(rows, decoded):
    assert (a[0], a[3], a[4], bool(a[5])) == (b[0], b[3], b[4], bool(b[5]))
    assert b[3] % 4096 == 0 and b[4] % 4096 == 0
    if b[1] == 0:
        assert b[3] % 65536 == 0
for a,b in zip(decoded, decoded[1:]):
    assert a[3]+a[4] <= b[3]
assert decoded[-1][3]+decoded[-1][4] == 16*1024**2
# IDF binary MD5 checksum, not just successful CSV parsing.
pos = 32*len(decoded)
assert raw[pos:pos+2] == b'\xeb\xeb'
assert raw[pos+16:pos+32] == hashlib.md5(raw[:pos]).digest()

def ntc_temp(resistance, r25=10000, beta=3435):
    return 1/(1/298.15+math.log(resistance/r25)/beta)-273.15

# BQ24074 72..78uA TS bias, VHOT .270..330V, VCOLD 2.0..2.2V.
# These are direct-NTC trip estimates, not a pack qualification.
trip = {}
for name, volts in [('hot',(.270,.330)), ('cold',(2.0,2.2))]:
    temps = [ntc_temp(v/i, r, b) for v in volts for i in (72e-6,78e-6)
             for r in (9900,10100) for b in (3435*.99,3435*1.01)]
    trip[name] = {'minimum_C':min(temps),'maximum_C':max(temps)}
calculations = {
    'classification':'REVIEW ONLY; calculations and logic checks, no analog/physical qualification',
    'partition_bytes':{r[0]:r[4] for r in rows},
    'app_slot_headroom_vs_historical_551360B':0x400000-551360,
    'journal_slot_size':65536,'journal_slots':8,
    'maximum_session_payload_bytes':32768,
    'proposed_record_overhead_budget_bytes':256,
    'journal_records_fit':32768+256<=65536,
    'charge_A_min':797/(1780*1.01), 'charge_A_max':975/(1780*.99),
    'RILIM_ohms_min_nominal_for_guaranteed_500mA_at_1pct':1720/(.5*.99),
    'RISET_min_nominal_ohms_for_pack_limit_A': {str(i):975/(i*.99) for i in (.5,.8,1.4)},
    'NTC_B3435_1pct_R25_1pct_direct_TS_trip_C':trip,
    'card_capacitance_inrush_example_A':47e-6*3.3/.001,
}
assert calculations['journal_records_fit']
# SD-specific proposal: NVT4858 shutdown is supply-driven, NOT a fictitious OE pin.
# Its documented shutdown condition retains 70k pulls to each side's own supply.
states = []
for host_v in (0,1.8):
    for card_v in (0,3.3):
        for request in (False,True):
            for card_present in (False,True):
                active = host_v > 1 and card_v >= 1.62
                states.append(dict(host_V=host_v,card_V=card_v,request=request,
                                   card_present=card_present,translator_active=active,
                                   clocks_allowed=active and request and card_present,
                                   note='REQ low does not instantly discharge a charged card rail'))
assert sum(z['translator_active'] for z in states)==4
# Standard CMOS input margins for the SD-specific part (unlike a pass-FET translator).
assert .8*1.8 > .65*1.8 and .1*1.8 < .35*1.8
assert .8*1.8 > .75*1.8 and .15*1.8 < .25*1.8
calculations['SD_logic_margin_V'] = {'P4_to_NVT_high':(.8-.65)*1.8,
    'P4_to_NVT_low':(.35-.1)*1.8, 'NVT_to_P4_high':(.8-.75)*1.8,
    'NVT_to_P4_low':(.25-.15)*1.8}
calculations['SD_logic_margin_limit']='DC CMOS fractions at specified load only; not a timing/SI result'
(P/'sd-power-state-table.json').write_text(json.dumps(states,indent=2)+'\n')
old=P/'sd-enable-state-table.json'
if old.exists(): old.unlink() # This phase's superseded logic-only exploration, not a project source.
pins=[]
def part(ref,mpn,pinmap):
    for pin,net in pinmap.items():pins.append(dict(reference=ref,MPN=mpn,pin=pin,proposed_net=net))
part('P_SD','NVT4858HKZ',{
 '1':'SDH_D2','2':'SDH_D3','3':'SDH_D0','4':'SDH_D1','5':'SDH_CLK',
 '6':'NC_CLK_FB','7':'GND','8':'SDC_CLK','9':'SDC_D1','10':'SDC_D0',
 '11':'SDC_D3','12':'SDC_D2','13':'SDC_CMD','14':'V_SD','15':'VIO4_1V8','16':'SDH_CMD'})
part('P_SW','TPS22916CYFPR',{'A1':'V_SD','A2':'+3V3','B1':'GND','B2':'SD_REQ'})
part('P_USB','SN74AXC2T45DCTR',{'1':'VIO4_1V8','2':'USB_EN1_HOST','3':'USB_EN2_HOST',
 '4':'GND','5':'VIO4_1V8','6':'USB_EN2','7':'USB_EN1','8':'+3V3'})
for ref,net,value in [('P_RREQ','SD_REQ','100k'),('P_RUSB1','USB_EN1_HOST','100k'),
                       ('P_RUSB2','USB_EN2_HOST','100k')]:
    part(ref,value,{'1':net,'2':'GND'})
for ref,net,value in [('P_CA','VIO4_1V8','1uF X7R'),('P_CB','V_SD','100nF X7R'),
                     ('P_CIN','+3V3','1uF X7R'),('P_CUA','VIO4_1V8','100nF X7R'),
                     ('P_CUB','+3V3','100nF X7R')]:
    part(ref,value,{'1':net,'2':'GND'})
assert len({(z['reference'],z['pin']) for z in pins})==len(pins)==44
with (P/'sd-proposed-pin-net.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=pins[0].keys());w.writeheader();w.writerows(pins)
endpoints=[('U1','66','VIO4_1V8'),('U1','67','SDH_D0'),('U1','68','SDH_D1'),
 ('U1','69','SDH_D2'),('U1','70','SDH_D3'),('U1','71','SDH_CLK'),('U1','72','SDH_CMD'),
 ('U1','73','USB_EN1_HOST'),('U1','74','USB_EN2_HOST'),('U1','76','SD_REQ'),
 ('J5','P1','SDC_D2'),('J5','P2','SDC_D3'),('J5','P3','SDC_CMD'),('J5','P4','V_SD'),
 ('J5','P5','SDC_CLK'),('J5','P6','GND'),('J5','P7','SDC_D0'),('J5','P8','SDC_D1')]
for ref,first,second in [('U7','SDC_CMD','SDC_D0'),('U8','SDC_CLK','SDC_D1'),('U9','SDC_D2','SDC_D3')]:
    endpoints += [(ref,'5','V_SD'),(ref,'1',first),(ref,'6',first),(ref,'3',second),(ref,'4',second)]
endpoints += [('C22','1','V_SD'),('C23','1','V_SD')]
for ref,net in [('R46','SDC_CMD'),('R47','SDC_D0'),('R48','SDC_D1'),('R49','SDC_D2'),('R50','SDC_D3')]:
    endpoints += [(ref,'1','V_SD'),(ref,'2',net)] # Proposed DNP; topology if later populated.
with (P/'sd-existing-endpoint-changes.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['reference','pin','proposed_net']);w.writerows(endpoints)
calculations['preferred_SD']='NVT4858HKZ + TPS22916CYFPR + USB-bank SN74AXC2T45DCTR; review only'
calculations['new_proposal_pin_assignments']=len(pins)
(V/'proposal-calculations.json').write_text(json.dumps(calculations,indent=2)+'\n')
print(json.dumps(calculations,indent=2))
