"""One-time Phase 2 monitor refinement after leakage/rail-collapse review."""
from kicad_native import *
p=ROOT/'schematics/power.kicad_sch';d=sx.loads(p.read_text(encoding='utf8'))
assert not any(tag(x)=='symbol' and any(tag(z)=='property' and z[1]=='Reference' and z[2]=='Q3' for z in x) for x in d),'Monitor refinement already applied'
W=Sheet('power','Battery power | charger, buck-boost and isolated bench input',3);W.count=5000
W.libs={x[1]:x for x in children(one(d,'lib_symbols'),'symbol')}
for x in d:
 if not isinstance(x,list) or tag(x) in ['version','generator','generator_version','uuid','paper','title_block','lib_symbols','embedded_fonts']:continue
 if tag(x)=='symbol':
  props={z[1]:z for z in children(x,'property')}
  if props['Reference'][2] in ['R4','R5']:props['Value'][2]='10k 1%'
 if tag(x)=='text':
  x[1]=str(x[1]).replace('ADC <=2.1V at 4.2V cell; ~50ms RC, allow >=250ms after power-up.\nOff leakage and ADC calibration require measurement; open Q1 is not galvanic isolation.\nDivider draws ~2.1uA only when ON; Q1 gate pullup draws <=42uA when ON.','ADC <=2.1V at 4.2V cell; 10k/10k +100nF, ~0.5ms RC; wait >=5ms.\nQ3 +100R R45 discharge/clamp ADC when MON_GATE rises (main rail OFF).\nDivider ~210uA while ON; characterize rail-collapse/leakage and calibrate ADC.')
 W.objects.append(sx.dumps(x))
W.component('Transistor_FET:Q_NMOS_GSD','Q3','2N7002 (Nexperia)',205.74,312.42,{'1':'MON_GATE','2':'GND','3':'MON_CLAMP'},mpn='2N7002',footprint='Package_TO_SOT_SMD:SOT-23',refpos=(213.36,302.26))
W.component('Device:R','R45','100R ADC discharge',205.74,353.06,{'1':'BAT_SENSE','2':'MON_CLAMP'},footprint='Resistor_SMD:R_0603_1608Metric',refpos=(213.36,342.9))
W.save();d=sx.loads(p.read_text());one(one(d,'title_block'),'rev')[1]='0.2 - engineering draft';one(d,'paper')[1]='A2'
for x in d:
 if tag(x)=='symbol' and any(tag(z)=='property' and z[1]=='Reference' and z[2]=='Q3' for z in x):
  next(z for z in x if tag(z)=='property' and z[1]=='Datasheet')[2]='https://assets.nexperia.com/documents/data-sheet/2N7002.pdf'
p.write_text(sx.dumps(d)+'\n',encoding='utf8')
print('Monitor: 10k/10k divider and off-state NMOS discharge clamp added; no GPIO changes.')
