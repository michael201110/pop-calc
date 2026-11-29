"""One-time refinements after Phase 2 ERC review; preserves all existing objects."""
from kicad_native import *
if (ROOT/'docs/phase2-summary.json').exists():
    raise SystemExit('Phase 2 refinements are already applied. Edit the native KiCad files instead.')
def t(x):return tag(x)
def read(n):return sx.loads((ROOT/n).read_text(encoding='utf8'))
def prep(n,title,page):
 d=read('schematics/'+n+'.kicad_sch');s=Sheet(n,title,page);s.count=4000
 s.objects=[sx.dumps(x) for x in d if isinstance(x,list) and t(x) not in ['version','generator','generator_version','uuid','paper','title_block','lib_symbols','embedded_fonts']]
 s.libs={x[1]:x for x in children(one(d,'lib_symbols'),'symbol')};return s,d
def props(x):return {p[1]:p for p in children(x,'property')}
W,d=prep('power','Battery power | charger, buck-boost and isolated bench input',3)
# Correct inherited alias mismatch without changing the gate/source/drain model.
generic=library('Transistor_FET:Q_NMOS_GSD');W.libs['Transistor_FET:Q_NMOS_GSD']=generic;W.libs.pop('Transistor_FET:2N7002',None)
out=[]
for raw in W.objects:
 x=sx.loads(raw)
 if t(x)=='symbol':
  ps=props(x);ref=ps['Reference'][2]
  if ref=='Q2':
   one(x,'lib_id')[1]='Transistor_FET:Q_NMOS_GSD';ps['Datasheet'][2]='https://assets.nexperia.com/documents/data-sheet/2N7002.pdf'
  if ref=='Q1':ps['Datasheet'][2]='https://www.diodes.com/datasheet/download/DMP2035U.pdf'
 if t(x)=='label' and x[1]=='PACK_P' and list(one(x,'at')[1:3])==[180.34,58.42]:x[1]='PACK_CONN_P'
 if t(x)=='text':x[1]=str(x[1]).replace('1.5A transient target','1.8A transient design target').replace('Pack must provide cell protection and fault-current/wire protection.','F1 is a 2.5A fuse; pack protection and wire/fuse coordination still required.')
 out.append(sx.dumps(x))
W.objects=out
W.component('Device:Fuse','F1','2.5A fast 045102.5MRL',203.2,182.88,{'1':'PACK_CONN_P','2':'PACK_P'},mpn='045102.5MRL',footprint='',refpos=(205.74,170.18))
W.save();p=ROOT/'schematics/power.kicad_sch';p.write_text(p.read_text(encoding='utf8').replace('(paper "A3")','(paper "A2")'))
for name,page,ref,rail,rref in [('camera',7,'U5','CAM_3V3','R43'),('display',5,'U6','LCD_3V3','R44')]:
 sh,d=prep(name,name.title()+' | provisional endpoint, default-off 3.3V domain',page)
 objects=[]
 for raw in sh.objects:
  x=sx.loads(raw)
  if t(x)=='label' and x[1]==rail and list(one(x,'at')[1:3])==[241.3,144.78]:x[1]=rail+'_QOD'
  if t(x)=='text':x[1]=str(x[1]).replace('QOD tied to output for discharge.','QOD via 100R to output for controlled discharge.')
  objects.append(sx.dumps(x))
 sh.objects=objects
 sh.component('Device:R',rref,'100R QOD',287.02,195.58,{'1':rail,'2':rail+'_QOD'},footprint='Resistor_SMD:R_0603_1608Metric')
 sh.save()
print('Added coordinated-pack fuse proposal, bounded QOD resistors, and corrected Q2 library alias.')
