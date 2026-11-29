"""Read candidate lands without assigning, saving or moving any production object."""
from pathlib import Path
import json
import pcbnew as p
R=Path(__file__).resolve().parents[2];V=R/'hardware/validation/phase22'
base=Path(p.__file__).resolve().parent.parent/'share/kicad/footprints'
# Windows bundled Python lives in bin/Lib/site-packages; use known installation.
base=Path('C:/Users/michael/AppData/Local/Programs/KiCad/10.0/share/kicad/footprints')
items=[('USB-C','Connector_USB','USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal'),
       ('PH3','Connector_JST','JST_PH_S3B-PH-SM4-TB_1x03-1MP_P2.00mm_Horizontal'),
       ('PH2','Connector_JST','JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal'),
       ('OFF candidate','Button_Switch_SMD','SW_SPDT_CK_JS102011SAQN')]
rows=[]
for role,lib,name in items:
    fp=p.FootprintLoad(str(base/(lib+'.pretty')),name);assert fp,name
    rows.append(dict(role=role,footprint=lib+':'+name,
                     native_pad_numbers=sorted(set(x.GetNumber() for x in fp.Pads())),
                     status='CANDIDATE loaded only; manufacturer dimensions/mapping and designer approval still required'))
b=p.LoadBoard(str(R/'hardware/popcalc.kicad_pcb'))
assert b.GetCopperLayerCount()==2 and not list(b.GetTracks()) and not list(b.Zones())
result=dict(candidate_lands=rows,production_footprints=len(list(b.GetFootprints())),
            U4_present=any(f.GetReference()=='U4' for f in b.GetFootprints()),
            copper_layers=b.GetCopperLayerCount(),tracks_vias=0,zones=0)
(V/'native-candidates.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
