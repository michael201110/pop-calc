"""Bind selected local packages to local symbols, retaining stock library symbols.

Corrects local package filters without masking library-symbol drift in ERC.
"""
from pathlib import Path
import copy
import json
import shutil
import sexpdata as sx

ROOT=Path(__file__).resolve().parents[2]
OUT=Path('D:/popcalc-offload/schematic-footprint-closure-20261026/local-symbols')
PRIOR=Path('D:/popcalc-offload/schematic-footprint-closure-20261026/parity/before')
LIB=ROOT/'hardware/libraries/symbols/popcalc.kicad_sym'
tag=lambda n:str(n[0]) if isinstance(n,list) and n else ''
one=lambda n,k:next(v for v in n if tag(v)==k)
PARTS={
 'J2':('power','Connector_Generic:Conn_01x03','JST_ADH_3P','popcalc:JST_ADH_BM03B_ADHSS_GAN_ETB'),
 'J3':('power','Connector_Generic:Conn_01x02','JST_ACH_2P','popcalc:JST_ACH_BM02B_2P_MechanicalPads'),
 'J4':('debug','Connector_Generic:Conn_01x03','JST_ACH_3P','popcalc:JST_ACH_BM03B_3P_MechanicalPads'),
 'JP1':('power','Jumper:Jumper_2_Open','Charge_Enable_Open','Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm'),
}


def main():
    assert not OUT.exists(),'One-shot already attempted; preserve recovery'
    OUT.mkdir(parents=True)
    library=sx.loads(LIB.read_text(encoding='utf8'));old_lib=copy.deepcopy(library)
    files={sheet:ROOT/'hardware/schematics'/(sheet+'.kicad_sch') for sheet in ['power','debug']}
    for p in [LIB,*files.values()]:
        dest=OUT/'before'/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
    trees={s:sx.loads(p.read_text(encoding='utf8')) for s,p in files.items()}
    originals={s:sx.loads((PRIOR/p.relative_to(ROOT)).read_text(encoding='utf8')) for s,p in files.items()}
    for ref,(sheet,ident,name,land) in PARTS.items():
        tree=trees[sheet];cache=one(tree,'lib_symbols')
        original=next(n for n in one(originals[sheet],'lib_symbols') if tag(n)=='symbol' and n[1]==ident)
        item=copy.deepcopy(original);old_name=ident.split(':',1)[1]
        item[1]=name
        for n in item:
            if tag(n)=='symbol':
                assert n[1].startswith(old_name+'_');n[1]=name+n[1][len(old_name):]
            if tag(n)=='property':
                if n[1]=='Value':n[2]=name
                if n[1] in ['Footprint','ki_fp_filters']:n[2]=land
            if tag(n)=='in_bom' and ref=='JP1':n[1]=sx.Symbol('no')
        assert not any(tag(n)=='symbol' and n[1]==name for n in library)
        library.append(item)
        embedded=copy.deepcopy(item);embedded[1]='popcalc:'+name;cache.append(embedded)
        target=next(n for n in tree if tag(n)=='symbol' and any(tag(p)=='property' and p[1:3]==['Reference',ref] for p in n))
        assert one(target,'lib_id')[1]==ident
        one(target,'lib_id')[1]='popcalc:'+name
    # Restore stock cached definitions exactly. JP3 still uses Conn_01x03.
    for sheet,tree in trees.items():
        cache=one(tree,'lib_symbols')
        prior={n[1]:n for n in one(originals[sheet],'lib_symbols') if tag(n)=='symbol'}
        for i,n in enumerate(cache):
            if tag(n)=='symbol' and n[1] in {v[1] for v in PARTS.values()}:
                cache[i]=copy.deepcopy(prior[n[1]])
        files[sheet].write_text(sx.dumps(tree)+'\n',encoding='utf8')
    assert library[:-4]==old_lib
    LIB.write_text(sx.dumps(library)+'\n',encoding='utf8')
    (OUT/'result.json').write_text(json.dumps({'new_symbols':{r:'popcalc:'+v[2] for r,v in PARTS.items()},
        'original_library_definitions_preserved':True,'stock_caches_restored':True,
        'global_erc_rules_changed':False,'pin_numbers_and_nets_changed':False},indent=2)+'\n')
    print('Created four exact-package local symbols; restored stock cached definitions.')


if __name__=='__main__':main()
