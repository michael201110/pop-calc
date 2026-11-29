"""Assign the existing XFL4020 family's documented lands; no new part selection."""
from pathlib import Path
import hashlib,json
import sexpdata as sx
H=Path(__file__).resolve().parents[1];V=H/'validation/phase19b'
source=V/'xfl4020.pdf';assert source.exists()
name='L_Coilcraft_XFL4020_4x4mm'
path=H/f'libraries/footprints/popcalc.pretty/{name}.kicad_mod';assert not path.exists()
text=[f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu")',
    '(descr "Coilcraft745-3 revised03/10/26, XFL4020 existing1.5uH family. Lands0.98x3.40mm, centres2.37mm. Exact packing suffix/start-lead orientation and thermal qualification separate.") (attr smd)',
    '(fp_text reference "REF**" (at 0 -3) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))',
    '(fp_text value "XFL4020" (at 0 3) (layer "F.Fab") (effects (font (size 1 1) (thickness .15))))']
for number,x in [('1',-1.185),('2',1.185)]:text.append(f'(pad "{number}" smd rect (at {x} 0) (size .98 3.4) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .05))')
for layer,extent,width in [('F.Fab',2,.1),('F.CrtYd',2.4,.05),('F.SilkS',2.2,.12)]:
    text.append(f'(fp_rect (start {-extent} {-extent}) (end {extent} {extent}) (stroke (width {width}) (type default)) (fill none) (layer "{layer}"))')
text.append(')');path.write_text('\n'.join(text)+'\n',encoding='utf8')
p=H/'schematics/power.kicad_sch';data=sx.loads(p.read_text(encoding='utf8'));tag=lambda x:str(x[0]) if isinstance(x,list) and x else '';found=0
for x in data:
    if tag(x)=='symbol':
        props={v[1]:v for v in x if tag(v)=='property'}
        if props.get('Reference',[None,None,None])[2]=='L1':
            assert props['Footprint'][2]=='';props['Footprint'][2]='popcalc:'+name;found+=1
    if tag(x)=='text':x[1]=x[1].replace('RNM15 and Coilcraft footprints deliberately unassigned pending pad review.',
        'RNM15 footprint pending; Coilcraft XFL4020 lands reviewed. Exact inductor packing code, EMI orientation and thermal tests remain open.')
assert found==1;p.write_text(sx.dumps(data)+'\n',encoding='utf8')
(V/'inductor-land-review.json').write_text(json.dumps({'part_family':'Existing XFL4020-152ME; packaging suffix not finalised',
    'source':'https://www.coilcraft.com/getmedia/50632d43-da1b-4cdb-8ab4-3029cab51df3/xfl4020.pdf',
    'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'drawing':'745-3 revised03/10/26',
    'land_size_mm':[.98,3.4],'centre_spacing_mm':2.37,'body_nominal_mm':[4,4],
    'body_tolerance_mm':.3,'height_max_mm':2.1,'polarity':'Nonpolar; project pad1=left,2=right, not a vendor numbering claim',
    'remaining':'Confirm exact ordering/packing suffix, printed start-lead/dvdt orientation, DC bias/temp derating and assembly process',
    'new_part_selected':False,'PCB_modified':False},indent=2)+'\n')
print('Assigned L1 existing-family manufacturer lands; no electrical values, nets or PCB changed')
