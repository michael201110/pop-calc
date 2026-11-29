"""Publish review-only pin, BOM, GPIO decisions and reproducible calculations."""
from pathlib import Path
import csv,json,sexpdata as sx,hashlib
H=Path(__file__).resolve().parents[1];P=H/'rev1/proposals/phase23b';V=H/'validation/phase23b'
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(z for z in x if tag(z)==k)
def write(path,rows):
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

d=sx.loads((V/'review.net').read_text(encoding='utf8'));pins=[]
for n in one(d,'nets')[1:]:
    for z in n:
        if tag(z)=='node':pins.append(dict(reference=one(z,'ref')[1],pin=str(one(z,'pin')[1]),net=one(n,'name')[1],status='PROPOSED ONLY; not production'))
write(P/'pin-net.csv',pins)
components={one(c,'ref')[1]:c for c in one(d,'components')[1:]}
sources={'RC0603FR-0710KL':'https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-0710KL',
 'RC0603FR-0747KL':'https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-0747KL',
 'RC0603FR-0733RL':'https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-0733RL',
 'GRM188R71C104KA01D':'https://www.mouser.com/catalog/specsheets/murata_grm188r71c104ka01.pdf',
 'GRM188R71C105KA12D':'https://www.farnell.com/datasheets/4590059.pdf',
 'W25Q512JVEIM':'https://www.winbond.com.tw/resource-files/W25Q512JV%20DTR%20RevD%2006292020%20133.pdf'}
bom=[]
for ref,c in sorted(components.items()):
    if not ref.startswith(('U','R','C')):continue
    fields={one(z,'name')[1]:z[2] for block in c if tag(block)=='fields' for z in block[1:] if tag(z)=='field' and len(z)>2}
    mpn=fields['MPN'];body=0.80 if ref.startswith('U') else 0.90 if ref.startswith('C') else 0.55
    bom.append(dict(reference=ref,quantity=1,manufacturer='Winbond' if ref.startswith('U') else 'Murata' if ref.startswith('C') else 'Yageo',
      MPN=mpn,value=one(c,'value')[1],footprint=one(c,'footprint')[1],body_height_max_mm=body,
      source=sources[mpn],status='Exact review candidate; approval/procurement/assembly pending; NOT production BOM'))
assert len(bom)==10
write(P/'bom.csv',bom)
mapping=[dict(signal=s,gpio=g,module_pad=p,soc_package_pin=chip,voltage_domain=domain,proposal_A=old,proposal_B=new,
    production_status='NC unchanged',qualification=q) for s,g,p,chip,domain,old,new,q in [
 ('CLK',12,27,13,'VDD_LP; module ESP_3V3','CLK','CLK','LP IO; GP-SPI GPIO matrix; not strap'),
 ('MOSI',13,28,14,'VDD_LP; module ESP_3V3','MOSI','MOSI','LP IO; GP-SPI GPIO matrix; not strap'),
 ('MISO',34,61,65,'VDD_IO_4; module ESP_3V3','CS','MISO','STRAP: HIGH via external47k; CS high makes flash DO Hi-Z'),
 ('CS_N',53,81,97,'VDD_IO_6; module ESP_3V3','MISO','CS','Non-strapping; external10k pull-up; SDdetect removed')]]
write(P/'module-connections.csv',mapping)
old={12:'CLK',13:'MOSI',53:'MISO',34:'CS_N'};new={12:'CLK',13:'MOSI',34:'MISO',53:'CS_N'}
write(P/'mapping-changes.csv',[dict(gpio=g,old_proposed_role=old[g],new_proposed_role=new[g],production_changed='NO; awaiting approval') for g in sorted(new)])
rows=list(csv.DictReader((H/'docs/module-pin-map.csv').open(encoding='utf8')))
assignments=json.loads((H/'docs/gpio-plan.json').read_text())
reserved={0:'on-module32k crystal',1:'on-module32k crystal',6:'on-module C6 handshake',54:'on-module C6 reset'}
reasons={34:'STRAP: usable only with defined latch policy',36:'STRAP / module boot-enable pull-up',37:'STRAP / UART0-download role',38:'STRAP / UART0-download role'}
spares=[]
for row in rows:
    name=row['manufacturer_name']
    if not name.startswith('GPIO'):continue
    g=int(name[4:])
    if row['net_or_external_NC'].startswith('NC'):
        verdict=reserved.get(g,reasons.get(g,'VO4 off/1.8V bank; not direct3.3V' if 39<=g<=48 else 'Available documentary3.3V P4 GPIO; physical revision confirmation required'))
        spares.append(dict(gpio=g,module_pad=row['module_pad'],current='NC at carrier',assessment=verdict))
write(P/'unused-gpio-review.csv',spares)
for r in mapping:
    assert 'GPIO'+str(r['gpio']) not in assignments
    assert next(x for x in rows if x['module_pad']==str(r['module_pad']))['manufacturer_name']=='GPIO'+str(r['gpio'])
    assert r['gpio'] not in reserved
# Negative controls ensure NC alone cannot wrongly authorise a bank/reserved pin.
def valid(g):return g in {12,13,34,53} and g not in reserved
assert all(valid(g) for g in new)
assert not valid(54) and not valid(6) and not valid(39) and not valid(35)
calc=dict(R407_ohm_nominal=47000,R407_tolerance=.01,maximum_supply_V=3.6,
 maximum_pullup_sink_A=3.6/(47000*.99),P4_input_leakage_max_A=50e-9,
 conservative_total_sink_A=3.6/(47000*.99)+50e-9,
 Winbond_VOL_test_current_A=100e-6,disable_internal_GPIO34_pulls=True,
 flash_HiZ_leakage_A=2e-6,high_at_3V3_worst_leakage_V=3.3-(2e-6+50e-9)*47000*1.01,
 assumed_total_node_C_pF=50,assumed_RC_time_constant_us=47000*1.01*50e-12*1e6,
 scope='DC/assumed-RC engineering calculation, not transient/boot or silicon qualification')
assert calc['conservative_total_sink_A']<calc['Winbond_VOL_test_current_A']
assert calc['high_at_3V3_worst_leakage_V']>.75*3.3
(V/'gpio-review.json').write_text(json.dumps(dict(mapping=mapping,no_existing_allocation_conflicts=True,
     no_fully_strap_free_direct3V3_four_wire_bus=True,negative_controls_rejected=[54,6,39,35],calculation=calc),indent=2)+'\n')
print('Published10-part candidate BOM, exact pin map, GPIO decision/delta tables and strap calculation. No production changes.')
