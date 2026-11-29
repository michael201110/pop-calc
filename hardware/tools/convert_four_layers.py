"""One-time approved Rev1 layer conversion; edit only two native PCB blocks.

No pcbnew SaveBoard: all bytes outside layers/stackup remain untouched.
The 1.6 mm physical budget is explicitly provisional, not a factory stackup.
"""
from pathlib import Path
import hashlib,json

H=Path(__file__).resolve().parents[1];V=H/'validation/four-layer-conversion'
P=H/'popcalc.kicad_pcb'

def block(data,token):
    start=data.index(token);depth=0;quoted=False;escape=False
    for i in range(start,len(data)):
        c=data[i]
        if quoted:
            if escape:escape=False
            elif c==92:escape=True
            elif c==34:quoted=False
        elif c==34:quoted=True
        elif c==40:depth+=1
        elif c==41:
            depth-=1
            if depth==0:return start,i+1
    raise ValueError('Unbalanced PCB block')

def main():
    baseline=json.loads((V/'baseline-hashes.json').read_text())
    old=P.read_bytes()
    assert hashlib.sha256(old).hexdigest()==baseline['hardware/popcalc.kicad_pcb'], 'Do not replay conversion'
    assert b'(4 "In1.Cu"' not in old
    eol=b'\r\n' if b'\r\n' in old else b'\n'
    a,b=block(old,b'(layers');layers=old[a:b]
    layers=layers.replace(b'(0 "F.Cu" signal)',b'(0 "F.Cu" signal)'+eol+b'\t\t(4 "In1.Cu" power)'+eol+b'\t\t(6 "In2.Cu" mixed)',1)
    new=old[:a]+layers+old[b:]
    # Same 1.600 mm nominal envelope, including inherited mask budget. These
    # dimensions/material constants are placeholders until a factory approves
    # finished copper, pressed dielectrics, mask and total-thickness tolerance.
    rows=[('F.Mask','Top Solder Mask',.01),('F.Cu','copper',.035),
          ('dielectric 1','prepreg',.18),('In1.Cu','copper',.035),
          ('dielectric 2','core',1.08),('In2.Cu','copper',.035),
          ('dielectric 3','prepreg',.18),('B.Cu','copper',.035),
          ('B.Mask','Bottom Solder Mask',.01)]
    assert abs(sum(x[2] for x in rows)-1.6)<1e-9
    lines=['(stackup']
    for name,kind,thickness in rows:
        lines += [f'\t\t\t(layer "{name}"',f'\t\t\t\t(type "{kind}")',f'\t\t\t\t(thickness {thickness})']
        if name.startswith('dielectric'):
            lines += ['\t\t\t\t(material "FR4 - PROVISIONAL")','\t\t\t\t(epsilon_r 4.5)','\t\t\t\t(loss_tangent 0.02)']
        lines += ['\t\t\t)']
    lines += ['\t\t\t(copper_finish "None")','\t\t\t(dielectric_constraints no)','\t\t)']
    a,b=block(new,b'(stackup');new=new[:a]+eol.join(x.encode() for x in lines)+new[b:]
    def outside(d):
        for token in [b'(stackup',b'(layers']:
            a,b=block(d,token);d=d[:a]+b'<APPROVED_LAYER_CONFIGURATION>'+d[b:]
        return d
    assert outside(old)==outside(new)
    P.write_bytes(new)
    sha=hashlib.sha256(new).hexdigest()
    architecture=H/'rev1/architecture.json';d=json.loads(architecture.read_text())
    d.update(version=3,copper_layers=4,maximum_layers=4,
             layer_decision='FINAL FOR REV1: explicit designer approval2026-10-21; revisit only on explicit user instruction',
             thickness_target_mm=1.6,stackup_status='PROVISIONAL: fabricator/material/impedance approval pending',
             layer_roles={'F.Cu':'components / high-speed signals','In1.Cu':'continuous GND reference INTENT; no zone created',
                          'In2.Cu':'power / appropriate low-speed routing INTENT; no copper created','B.Cu':'keypad / signals / supplementary routing'})
    architecture.write_text(json.dumps(d,indent=2)+'\n')
    p=H/'rev1/board-contract.json';d=json.loads(p.read_text());d['version']=3
    d['boards']['main'].update(sha256=sha,copper_layers=4)
    p.write_text(json.dumps(d,indent=2)+'\n')
    p=H/'rev1/stackup.json'
    d={'main':dict(file='popcalc.kicad_pcb',sha256=sha,layers=rows,copper_layer_count=4,total_mm=1.6,
                  status='Four copper layers APPROVED; native1.6mm allocation PROVISIONAL, not manufacturer/impedance-qualified',
                  material_constants_status='Dk4.5/Df0.02 inherited placeholder values, NOT measured or fabrication-approved',
                  fabrication_candidate='JLC04161H-3313 documented option; not selected/adopted',
                  copper_geometry='No tracks/vias/filled zones added; existing rule areas preserved')}
    p.write_text(json.dumps(d,indent=2)+'\n')
    (V/'configuration-change.json').write_text(json.dumps(dict(before_sha256=hashlib.sha256(old).hexdigest(),after_sha256=sha,
        modified_native_blocks=['layers','setup/stackup'],all_other_board_bytes_identical=True,
        copper_layer_ids={'F.Cu':0,'In1.Cu':4,'In2.Cu':6,'B.Cu':2},copper_layer_types={'F.Cu':'signal','In1.Cu':'power','In2.Cu':'mixed','B.Cu':'signal'},
        layer_count_before=2,layer_count_after=4,thickness_before_mm=1.6,thickness_after_mm=1.6),indent=2)+'\n')
    print('Converted layer configuration only; PCB SHA256',sha)

if __name__=='__main__':main()
