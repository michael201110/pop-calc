"""Correct demonstrably incomplete bounds; change no electrical objects/values."""
from pathlib import Path
import sexpdata as s
H=Path(__file__).resolve().parents[1]
p=H/'schematics/power.kicad_sch';d=s.loads(p.read_text(encoding='utf8'));changed=[]
for z in d:
    if not isinstance(z,list) or str(z[0])!='text':continue
    old=z[1];text=old
    if old.startswith('ADC <=2.1V'):
        text=old.replace('ADC <=2.1V at 4.2V cell; 10k/10k +100nF, ~0.5ms RC; wait >=5ms.',
          'ADC nominal2.1V; resistor-only max2.121V at4.2V pack (1% R4/R5). ~0.5ms RC; wait >=5ms.')
        text=text.replace('Divider ~210uA while ON; characterize rail-collapse/leakage and calibrate ADC.',
          'At4.24V pack, resistor-only max2.1412V. Check ADC attenuation/leakage; divider ~210uA nominal.')
    if old.startswith('TPS63070RNMR |'):
        lines=old.splitlines()
        lines[1]='Nominal3.3067V; conservative PFM+1% divider+100nA FB-bias corner3.5055V at VIN>=3V.'
        lines[2]='1.0A continuous /1.8A transient are planning targets, NOT qualified. Startup/load/thermal tests required.'
        text='\n'.join(lines)
    if old.startswith('PS/SYNC high via'):
        text=old.replace('EN divider: ~3.03V falling / 3.47V rising at SYS_RAW, BEFORE tolerance.',
          'EN DC sensitivity: falling2.66..3.42V / rising3.08..3.86V (1% R, thresholds and +/-0.2uA bias).')
        line='PG via R35 is TP6-only, NOT a reset supervisor; L1 current/temperature/packing-code qualification pending.'
        if line not in text:text+='\n'+line
    if old.startswith('PHASE 2 - INITIAL BATTERY POWER CIRCUIT'):
        text=old.replace('Protected 1S 4.2V Li-ion pack + qualified 10k NTC REQUIRED. Pack/connector not released.',
          'Protected1S pack + pack-specific NTC/charge-permission window REQUIRED; nominal10k alone is insufficient.')
    if text!=old:z[1]=text;changed.append(old.splitlines()[0])
p.write_text(s.dumps(d)+'\n',encoding='utf8')
print('Changed annotation blocks:',len(changed));print('\n'.join(changed))
p=H/'schematics/storage.kicad_sch';d=s.loads(p.read_text(encoding='utf8'));count=0
for z in d:
    if isinstance(z,list) and str(z[0])=='text' and z[1].startswith('MICROSD ELECTRICAL ENDPOINT'):
        warning='CARRIER RESET-SAFETY BLOCKER even WITHOUT a card: R46-R50 still pull3.3V into an off/1.8V IO bank.'
        if warning not in z[1]:z[1]+='\n'+warning;count+=1
p.write_text(s.dumps(d)+'\n',encoding='utf8');print('Storage power-up warning added:',count)
p=H/'schematics/debug.kicad_sch';d=s.loads(p.read_text(encoding='utf8'));count=0
for z in d:
    if isinstance(z,list) and str(z[0])=='text' and z[1].startswith('P4 download:'):
        warning='Adapter TX must be high-impedance/disconnected while module power is OFF; removing VCC alone does not isolate data pins.'
        if warning not in z[1]:z[1]+='\n'+warning;count+=1
p.write_text(s.dumps(d)+'\n',encoding='utf8');print('Service off-state warning added:',count)
