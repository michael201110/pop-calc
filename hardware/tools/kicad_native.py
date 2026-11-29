"""Native schematic construction helpers; no design files are written on import."""
from pathlib import Path
import copy,csv,json,math,os,uuid
import sexpdata as sx
ROOT=Path(__file__).resolve().parents[1]
KICAD=Path(os.environ.get('KICAD10_SYMBOL_DIR',Path.home()/'AppData/Local/Programs/KiCad/10.0/share/kicad/symbols'))
cache={}
library_files={}
def uid(key): return str(uuid.uuid5(uuid.NAMESPACE_URL, 'popcalc-hardware-foundation/'+key))

def q(s): return json.dumps(str(s), ensure_ascii=False)

def tag(x): return str(x[0]) if isinstance(x,list) and x else ''

def children(x,k): return [v for v in x if tag(v)==k]

def one(x,k): return next(v for v in x if tag(v)==k)

def eff(size=1.0): return f'(effects (font (size {size} {size})))'

def prop(n,v,x,y,hide=False):
    return f'(property {q(n)} {q(v)} (at {x} {y} 0) {eff()}'+(' (hide yes)' if hide else '')+')'

def library(libid):
    if libid in cache:return cache[libid]
    lib,name=libid.split(':')
    if lib not in library_files:library_files[lib]=sx.loads((KICAD/(lib+'.kicad_sym')).read_text(encoding='utf8'))
    data=library_files[lib]
    d=copy.deepcopy(next(x for x in data if tag(x)=='symbol' and x[1]==name))
    ext=children(d,'extends')
    if ext:
        parent=copy.deepcopy(library(lib+':'+ext[0][1])); pn=str(parent[1]).split(':')[-1]
        for z in children(parent,'symbol'):
            z[1]=str(z[1]).replace(pn+'_',name+'_',1);d.append(z)
        d.remove(ext[0])
    d[1]=libid;cache[libid]=d;return d

class Sheet:
    def __init__(self,name,title,number):
        self.name,self.title,self.number=name,title,number;self.id=uid(name);self.objects=[];self.libs={};self.ports={};self.count=0
    def add(self,s): self.objects.append(s)
    def oid(self):self.count+=1;return uid(self.name+'/'+str(self.count))
    def text(self,s,x,y,size=1.27):self.add(f'(text {q(s)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left top)) (uuid "{self.oid()}"))')
    def wire(self,a,b):
        if a!=b:self.add(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid "{self.oid()}"))')
    def label(self,n,p,a=0,right=False):self.add(f'(label {q(n)} (at {p[0]} {p[1]} {a}) (effects (font (size .95 .95)) (justify {"right" if right else "left"} bottom)) (uuid "{self.oid()}"))')
    def net(self,n,p,a=0,length=5.08):
        # a points from connection into symbol; extend in opposite direction.
        ang=math.radians(a);e=(round(p[0]-length*math.cos(ang),4),round(p[1]+length*math.sin(ang),4))
        self.wire(p,e);self.label(n,e,right=(a==0))
    def nc(self,p):self.add(f'(no_connect (at {p[0]} {p[1]}) (uuid "{self.oid()}"))')
    def port(self,n,x,y):
        self.ports[n]=(x,y)
        anchor=(round(x+30.48,4),y)
        self.add(f'(hierarchical_label {q(n)} (shape passive) (at {anchor[0]} {y} 0) (effects (font (size 1.0 1.0)) (justify left)) (uuid "{self.oid()}"))')
        self.wire(anchor,(x,y));self.label(n,(x,y),right=True)
    def symbol(self,libid,ref,value,x,y,unit=1,footprint=None,mpn=None,refpos=None):
        d=library(libid);self.libs[libid]=d;ids=self.oid();ps={}
        if refpos is None:refpos=(x+8,y-7)
        props=prop('Reference',ref,*refpos)+prop('Value',value,refpos[0],refpos[1]+1.7)
        if footprint is None:
            fp=next((p[2] for p in children(d,'property') if p[1]=='Footprint'),'')
        else:fp=footprint
        props+=prop('Footprint',fp,x,y,True)
        ds=next((p[2] for p in children(d,'property') if p[1]=='Datasheet'),'')
        props+=prop('Datasheet',ds,x,y,True)
        if mpn:props+=prop('MPN',mpn,x,y,True)
        pins=''
        for sub in children(d,'symbol'):
            suffix=str(sub[1]).rsplit('_',2);u=int(suffix[-2])
            if u not in (0,unit):continue
            for p in children(sub,'pin'):
                at=one(p,'at');num=one(p,'number')[1];ps[str(num)]=(round(x+float(at[1]),4),round(y-float(at[2]),4),float(at[3]))
                pins+=f'(pin {q(num)} (uuid "{uid(ids+str(num))}"))'
        path=f'/{uid("popcalc")}/{self.id}' if self.name!='popcalc' else f'/{self.id}'
        self.add(f'(symbol (lib_id {q(libid)}) (at {x} {y} 0) (unit {unit}) (in_bom yes) (on_board yes) (dnp no) (uuid "{ids}") {props} {pins} (instances (project "popcalc" (path "{path}" (reference {q(ref)}) (unit {unit})))))')
        return ps
    def connect(self,pins,mapping):
        occupied=set()
        for pin,net in mapping.items():
            v=pins[str(pin)];p=v[:2]
            if p in occupied:continue
            occupied.add(p)
            if net is None:self.nc(p)
            else:self.net(net,p,v[2])
    def component(self,lib,ref,val,x,y,nets,**kwargs):
        p=self.symbol(lib,ref,val,x,y,**kwargs);self.connect(p,nets);return p
    def save(self):
        header=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{self.id}") (paper "A3") (title_block (title {q(self.title)}) (date "2026-10-19") (rev "0.1 - engineering draft") (company "pop!calc") (comment 1 "NOT FOR FABRICATION - unresolved interfaces documented in docs/"))'
        libs='(lib_symbols '+''.join(sx.dumps(x) for x in self.libs.values())+')'
        inst=f'(sheet_instances (path "/" (page "{self.number}")))' if self.name=='popcalc' else ''
        p=ROOT/(self.name+'.kicad_sch' if self.name=='popcalc' else 'schematics/'+self.name+'.kicad_sch')
        p.write_text(header+libs+'\n'+'\n'.join(self.objects)+inst+' (embedded_fonts no))\n',encoding='utf8')

