"""Read-only Phase23C evidence/production audit. Calculations are not hardware tests."""
from pathlib import Path
import csv,json,hashlib,sexpdata as sx
H=Path(__file__).resolve().parents[1];R=H.parent;V=H/'validation/phase23c';B=H/'validation/phase23b';P=H/'rev1/proposals/phase23b'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
allowed={'hardware/rev1/component-decisions.csv','hardware/docs/component-selection.md'}
preserved=[]
for source in (V/'baseline-hashes.json',B/'baseline-hashes.json'):
 for name,digest in json.loads(source.read_text()).items():
  if name not in allowed:assert sha(R/name)==digest,name;preserved.append(name)
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(z for z in x if tag(z)==k)
def net(path):
 d=sx.loads(path.read_text(encoding='utf8'))
 c={one(x,'ref')[1]:(one(x,'value')[1],one(x,'footprint')[1] if any(tag(z)=='footprint' for z in x) else '') for x in one(d,'components')[1:]}
 p={(one(z,'ref')[1],str(one(z,'pin')[1])):one(n,'name')[1] for n in one(d,'nets')[1:] for z in n if tag(z)=='node'}
 return c,p
c,p=net(V/'production.net');assert (c,p)==net(B/'final.net')
rc,rp=net(V/'review.net');assert (rc,rp)==net(B/'review.net')
for pad in ['27','28','61','81']:assert ('U1',pad) not in p or 'unconnected' in p['U1',pad].lower()
plan=json.loads((H/'docs/gpio-plan.json').read_text());assert all('GPIO'+str(g) not in plan for g in (12,13,34,53))
rows=list(csv.DictReader((H/'docs/module-pin-map.csv').open(encoding='utf8')))
bygpio={x['manufacturer_name']:x for x in rows}
for gpio,pad in [(12,27),(13,28),(34,61),(53,81)]:
 x=bygpio['GPIO'+str(gpio)];assert int(x['module_pad'])==pad and x['net_or_external_NC'].startswith('NC')
internal={0,1,6,14,15,16,17,18,19,54};straps=set(range(34,39))
domain=lambda g:'VDD_LP' if g<=15 else 'VDD_IO_0' if g<=23 else 'VDD_IO_4' if g<=38 else 'VDD_IO_5' if g<=48 else 'VDD_IO_6'
free={d:[] for d in ['VDD_LP','VDD_IO_0','VDD_IO_4','VDD_IO_5','VDD_IO_6']}
for x in rows:
 name=x['manufacturer_name']
 if name.startswith('GPIO') and name[4:].isdigit():
  g=int(name[4:])
  if x['net_or_external_NC'].startswith('NC') and g not in internal|straps:free[domain(g)].append(g)
assert free['VDD_LP']==[12,13] and free['VDD_IO_6']==[53] and not free['VDD_IO_4']
wb=(R/'.tools/idf/components/spi_flash/spi_flash_chip_winbond.c').read_text();gen=(R/'.tools/idf/components/spi_flash/spi_flash_chip_generic.c').read_text();gpio=(R/'.tools/idf/components/esp_driver_gpio/include/driver/gpio.h').read_text()
for token in ['flash_id >> 16 != MFG_ID','REGION_32BIT(address, length)','CMD_PROGRAM_PAGE_4B','CMD_SECTOR_ERASE_4B','CMD_LARGE_BLOCK_ERASE_4B','SPI_FLASH_CHIP_CAP_32MB_SUPPORT']:assert token in wb,token
assert 'mem_density -= SPI_FLASH_HEX_A_F_RANGE' in gen and '*size = 1 << mem_density' in gen
assert 'For ESP32-P4 rev < 3.0' in gpio
assert (1<<(0x20-6))==0x4000000
# Illustrative clamp calculations demonstrate a nonzero path, NOT an allowed injection limit.
clamp_03_A=(3.3-0.3)/(47000*.99);clamp_0_A=3.3/(47000*.99)
assert clamp_03_A>0 and clamp_0_A>clamp_03_A
states=[('active_common_rail','DOCUMENTARY_COMPATIBLE','loaded LP limits/timing and unit identity remain'),('POR_EN_reset','CONDITIONAL','CS must release before strap; pull cannot defeat held LOW'),('CPU_watchdog_reset','NOT_PROVEN','reset-specific pad/hold/peripheral state'),('deep_sleep_wake','CONDITIONAL','common rail remains; safe CS policy, revision-specific hold'),('all_rails_zero','NO_SUSTAINED_SOURCE','ramp/discharge and external inputs not qualified'),('flash_on_IO_bank_off','NOT_APPROVED','pull-up/DO injection path; no Ioff rating established'),('MCU_on_flash_off','NOT_APPROVED','output into unpowered flash;33R is not isolation')]
with (V/'power-states.csv').open('w',newline='',encoding='utf8') as f:
 w=csv.writer(f);w.writerow(['state','assessment','limit']);w.writerows(states)
def erc(path):
 d=json.loads(path.read_text());x=[v for s in d['sheets'] for v in s['violations']];return {k:sum(v['severity']==k for v in x) for k in ['error','warning']}
e=erc(V/'production-erc.json');re=erc(V/'review-erc.json');assert e=={'error':0,'warning':150} and re=={'error':0,'warning':0}
sources=['hardware/validation/phase6/module-schematic-current.pdf','hardware/datasheets/module-schematic-v1.1.pdf','hardware/datasheets/esp32-p4-datasheet.pdf','hardware/datasheets/esp32-p4-rev1.3-datasheet.pdf','hardware/validation/phase23b/w25q512jv-m-revd.pdf','.tools/idf/components/spi_flash/spi_flash_chip_winbond.c','.tools/idf/components/spi_flash/spi_flash_chip_generic.c','.tools/idf/components/esp_driver_gpio/include/driver/gpio.h']
out=dict(audit='PASS',integration_readiness='HOLD: power/reset contract and physical identity unresolved',production_and_previous_review_preserved=True,immutable_unique_files=len(set(preserved)),PCB_sha256=sha(H/'popcalc.kicad_pcb'),production_components=len(c),production_pin_memberships=len(p),GPIOs_remain_NC=True,free_nonstrap_noninternal_P4_pins_by_domain=free,IO5_is_not_direct3V3=True,driver_source_eligibility_checked=True,expected_ID='EF7020',expected_size_bytes=0x4000000,illustrative_not_rated_clamp_current_uA={'Vclamp_0.3V':clamp_03_A*1e6,'Vclamp_0V':clamp_0_A*1e6},production_ERC=e,review_ERC=re,hardware_tests_run=False,actual_eFuses_read=False,power_states_verified_on_unit=False,sources_sha256={s:sha(R/s) for s in sources})
assert out['PCB_sha256']=='e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3'
(V/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
