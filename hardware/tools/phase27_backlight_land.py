"""Load/export the isolated Bourns land in native KiCad; never create a PCB."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'hardware/rev1/proposals/phase27-backlight-land'
OUT=Path('D:/popcalc-offload/phase27-backlight-land')
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin'
NAME='L_Bourns_SRN5040TA_Review'
PDF_SHA='cac61fedd09c62c749f69df447921e9419e26cb3daf446d559d570604f54b3e3'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def native():
    import pcbnew as pcb
    fp=pcb.FootprintLoad(str(P/'Phase27BacklightReview.pretty'),NAME)
    assert fp
    pads={p.GetNumber():p for p in fp.Pads()}
    assert len(list(fp.Pads()))==2 and set(pads)=={'1','2'}
    rows={}
    for n,pad in pads.items():
        assert pad.GetAttribute()==pcb.PAD_ATTRIB_SMD and pad.GetShape()==pcb.PAD_SHAPE_RECT
        xy=[pcb.ToMM(pad.GetPosition().x),pcb.ToMM(pad.GetPosition().y)]
        size=[pcb.ToMM(pad.GetSize().x),pcb.ToMM(pad.GetSize().y)]
        assert size==[1.5,4.2] and xy==[-1.8 if n=='1' else 1.8,0]
        assert pad.GetOrientationDegrees()==0
        assert all(pad.IsOnLayer(l) for l in [pcb.F_Cu,pcb.F_Paste,pcb.F_Mask])
        assert not pad.IsOnLayer(pcb.B_Cu)
        box=pad.GetBoundingBox()
        rows[n]={'centre_mm':xy,'size_mm':size,'copper_bbox_mm':[
            pcb.ToMM(box.GetX()),pcb.ToMM(box.GetY()),pcb.ToMM(box.GetRight()),pcb.ToMM(box.GetBottom())]}
    left,right=rows['1']['copper_bbox_mm'],rows['2']['copper_bbox_mm']
    assert abs(right[0]-left[2]-2.1)<1e-9
    assert abs(right[2]-left[0]-5.1)<1e-9
    result={'status':'NATIVE LAND DIMENSIONS PASS; NOT DFM OR COMPONENT APPROVAL',
            'KiCad':pcb.GetBuildVersion(),'pads':rows,'gap_mm':2.1,'centre_pitch_mm':3.6,'outer_span_mm':5.1,
            'body_nominal_envelope_mm':[4.95,4.95,3.8], 'body_max_envelope_mm':[5.15,5.15,4.0],
            'height_scope':'SRN5040TA-150M through101K; includes220M',
            'courtyard_body_margin_mm':.25,'courtyard_margin_is_provisional':True,
            'pad_numbering':'KiCad1left/2right convention for two-terminal coil; manufacturer drawing does not number terminals',
            'PDF_sha256':PDF_SHA,'footprint_sha256':sha(P/'Phase27BacklightReview.pretty'/(NAME+'.kicad_mod')),
            'production_assigned':False,'PCB_created_or_saved':False,'physical_tested':False}
    (OUT/'native-land.json').write_text(json.dumps(result,indent=2),encoding='utf8')


def main():
    protected=json.loads(Path('D:/popcalc-offload/phase27-flash-pullups/electrical-audit/source-after.json').read_text())
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    assert sha(OUT/'SRN5040TA.pdf')==PDF_SHA
    previous=OUT/'commands.json'
    if previous.exists():
        old=json.loads(previous.read_text())
        if any(r['returncode'] or 'Failed to create' in r['output'] for r in old):
            recovery=OUT/'failed-export-commands.json'
            if not recovery.exists():recovery.write_bytes(previous.read_bytes())
    (OUT/'svg').mkdir(parents=True,exist_ok=True)
    commands=[]
    for command in [[K/'python.exe',Path(__file__),'--native'],
                    [K/'kicad-cli.exe','fp','export','svg','--layers','F.Cu,F.Fab,F.SilkS,F.CrtYd','--sketch-pads-on-fab-layers',
                     '--output',OUT/'svg','--footprint',NAME,P/'Phase27BacklightReview.pretty']]:
        r=subprocess.run([str(x) for x in command],capture_output=True,text=True,encoding='utf8')
        commands.append({'command':[str(x) for x in command],'returncode':r.returncode,'output':r.stdout+r.stderr})
        (OUT/'commands.json').write_text(json.dumps(commands,indent=2),encoding='utf8')
        assert r.returncode==0,commands[-1]
        assert 'Failed to create' not in r.stdout+r.stderr,commands[-1]
    svg=OUT/'svg'/(NAME+'.svg')
    assert svg.is_file() and '<svg' in svg.read_text(encoding='utf8')
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    print((OUT/'native-land.json').read_text())


if __name__=='__main__':
    native() if '--native' in sys.argv else main()
