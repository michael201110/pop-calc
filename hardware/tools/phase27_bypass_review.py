"""Source-bound exact bypass candidate review; does not assign production parts."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=Path('D:/popcalc-offload/phase27-bypass-parts')
BASE=Path('D:/popcalc-offload/phase27-flash-pullups/electrical-audit')
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin'
MPN='CC0603KRX7R7BB104'
URL='https://www.yageogroup.com/download/specsheet/'+MPN
TARGETS={'C2':('100nF 10V X7R','+3V3'),
         'C7':('100nF 10V','/USB_VBUS'),
         'C401':('100nF 16V X7R','+3V3')}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def native():
    import pcbnew as pcb
    library=K.parent/'share/kicad/footprints/Capacitor_SMD.pretty'
    name='C_0603_1608Metric'
    f=pcb.FootprintLoad(str(library),name)
    pads=[dict(number=p.GetNumber(),size_mm=[pcb.ToMM(p.GetSize().x),pcb.ToMM(p.GetSize().y)],
               centre_mm=[pcb.ToMM(p.GetPosition().x),pcb.ToMM(p.GetPosition().y)]) for p in f.Pads()]
    assert len(pads)==2 and {p['number'] for p in pads}=={'1','2'}
    assert all(p['size_mm']==[.9,.95] for p in pads)
    assert sorted(p['centre_mm'] for p in pads)==[[-.775,0],[.775,0]]
    result=dict(KiCad=pcb.GetBuildVersion(),FPID='Capacitor_SMD:'+name,
        footprint_sha256=sha(library/(name+'.kicad_mod')),pads=pads,
        inner_gap_mm=.65,outer_span_mm=2.45,
        manufacturer_exact_land_verified=False,
        note='Existing stock IPC nominal land measured only; not a manufacturer-specific assembly approval.')
    (OUT/'native-land.json').write_text(json.dumps(result,indent=2),encoding='utf8')


def main():
    from pypdf import PdfReader
    import sexpdata as sx
    protected=json.loads((BASE/'source-after.json').read_text())
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    conn=json.loads((BASE/'connectivity.json').read_text())
    pdf=OUT/(MPN+'.pdf')
    text=PdfReader(pdf).pages[0].extract_text().replace('\u200b','').replace('\u00ad','')
    for literal in [MPN,'0.1 uF','16 VDC','10%','1.6mm +/-0.1mm','0.8mm +/-0.1mm','0.4mm +/-0.200mm']:
        assert literal in text,literal
    # Check live schematic metadata independently of the cached netlist.
    tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
    symbols={}
    for path in (ROOT/'hardware/schematics').glob('*.kicad_sch'):
        for n in sx.loads(path.read_text()):
            if tag(n)=='symbol':
                p={x[1]:x[2] for x in n if tag(x)=='property'}
                if p.get('Reference') in TARGETS:symbols[p['Reference']]=(str(path.relative_to(ROOT)),p)
    rows=[]
    for ref,(value,net) in TARGETS.items():
        assert conn[ref]==dict(value=value,footprint='Capacitor_SMD:C_0603_1608Metric',pins={'1':net,'2':'GND'})
        sheet,props=symbols[ref]
        assert props['Value']==value and props['Footprint']==conn[ref]['footprint']
        assert not props.get('MPN') and not props.get('Datasheet')
        rows.append(dict(reference=ref,source_sheet=sheet,existing_value=value,
            existing_footprint=conn[ref]['footprint'],pins=conn[ref]['pins'],candidate_MPN=MPN,
            manufacturer='Yageo',datasheet=URL,production_assigned=False,
            application='USB ESD-array VBUS bypass' if ref=='C7' else '3.3V local bypass',
            remaining_gate='Existing IPC land vs manufacturer mounting guidance; actual supply transient/biased-C/layout verification.'))
    assert conn['C6']['pins']=={'1':'/BAT_SENSE','2':'GND'}
    command=[str(K/'python.exe'),str(Path(__file__)),'--native']
    r=subprocess.run(command,capture_output=True,text=True)
    (OUT/'native-command.json').write_text(json.dumps(dict(command=command,returncode=r.returncode,output=r.stdout+r.stderr),indent=2),encoding='utf8')
    assert r.returncode==0,r.stderr
    # No nominal rating is converted into a guaranteed biased capacitance.
    report=dict(status='EXACT PART REVIEW PREPARED; PRODUCTION UNCHANGED',MPN=MPN,
        capacitance_F=1e-7,tolerance_fraction=.10,rated_voltage_V=16,dielectric='X7R',
        dimensions_max_mm=[1.7,.9,.9],termination_length_range_mm=[.2,.6],
        manufacturer_pdf_sha256=sha(pdf),manufacturer_url=URL,
        family_pdf_sha256=sha(OUT/'X7R-family.pdf'),family_revision='V27,6March2026',
        targets=rows,excluded_refs={'C6':'Battery-sense ADC filter; verify settling/acquisition/impedance and effective capacitance separately.'},
        native_land=json.loads((OUT/'native-land.json').read_text()),
        protected_sources=protected,production_BOM_changed=False,
        supply_voltage_in_all_states_verified=False,effective_capacitance_guaranteed=False,
        manufacturer_lifecycle_verified=False,sourcing_not_quoted=True,physical_tested=False,
        limits=['16V nameplate rating does not qualify USB transients or power sequencing.',
                'X7R temperature tolerance does not bound DC-bias or aging loss.',
                'Part simulations explicitly are not specifications; no simulated minimum capacitance credited.',
                'The current family sheet contains no recommended-footprint table; do not substitute automotive-series mounting recommendations.',
                'Existing labels containing10V are retained source requirements, not the proposed16V part identity.'])
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    (OUT/'part-review.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    destination=ROOT/'hardware/rev1/proposals/phase27-bypass-parts'
    destination.mkdir(parents=True,exist_ok=True)
    with (destination/'part-candidates.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=[k for k in rows[0] if k!='pins']);writer.writeheader()
        writer.writerows({k:v for k,v in row.items() if k!='pins'} for row in rows)
    print(json.dumps({k:v for k,v in report.items() if k not in ['protected_sources','native_land']},indent=2))


if __name__=='__main__':
    if '--native' in sys.argv:native()
    else:main()
