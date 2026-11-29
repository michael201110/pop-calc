"""Isolated MIC5504 logic-only review; never modify production or a PCB.

The proposal fixes enable/capacitor omissions but does not qualify voltage,
dropout, panel sequencing, current, exact capacitor MPNs or the new regulator.
"""
from pathlib import Path
import csv
from decimal import Decimal as D
import hashlib
import json
import subprocess
import sys
import copy

ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'hardware/rev1/proposals/phase27-display-logic'
V=P/'evidence'
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin'
LAND='UDFN-4-1EP_1x1mm_P0.65mm_EP0.48x0.48mm'
LIB='Phase27Review:MIC5504_3V1_YMT'
NETS={'1':'LOGIC_3V1_CANDIDATE','2':'GND','3':'SWITCHED_INPUT_REVIEW',
      '4':'SWITCHED_INPUT_REVIEW','5':'GND'}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def native():
    import pcbnew as pcb
    path=K.parent/'share/kicad/footprints/Package_DFN_QFN.pretty'
    fp=pcb.FootprintLoad(str(path),LAND);assert fp
    pads={p.GetNumber():p for p in fp.Pads()};assert set(pads)==set(NETS)
    rows={}
    for number,pad in pads.items():
        b=pad.GetBoundingBox()
        rows[number]={'position_mm':[pcb.ToMM(pad.GetPosition().x),pcb.ToMM(pad.GetPosition().y)],
                      'size_mm':[pcb.ToMM(pad.GetSize().x),pcb.ToMM(pad.GetSize().y)],
                      'rotation_deg':pad.GetOrientationDegrees(),
                      'copper_bbox_mm':[pcb.ToMM(b.GetX()),pcb.ToMM(b.GetY()),pcb.ToMM(b.GetRight()),pcb.ToMM(b.GetBottom())]}
    assert rows['5']['size_mm']==[.48,.48] and rows['5']['rotation_deg']==45
    # C04-3149 RevA, rotated90 degrees: lead1 is0.47 long; other three0.40;
    # all0.25 wide. Positions are full copper bounds, not anchor-rectangle size.
    for n,length in [('1',.47),('2',.4),('3',.4),('4',.4)]:
        x0,y0,x1,y1=rows[n]['copper_bbox_mm']
        assert abs((x1-x0)-length)<.00001 and abs((y1-y0)-.25)<.00001,(n,rows[n])
    assert abs(rows['2']['position_mm'][1]-rows['1']['position_mm'][1]-.65)<.00001
    expected={'1':[-.65,-.45,-.18,-.2],'2':[-.65,.2,-.25,.45],
              '3':[.25,.2,.65,.45],'4':[.25,-.45,.65,-.2]}
    for n,bounds in expected.items():assert all(abs(a-b)<.00001 for a,b in zip(rows[n]['copper_bbox_mm'],bounds)),n
    assert rows['5']['position_mm']==[0,0]
    (V/'native-land.json').write_text(json.dumps({'status':'PIN/NUMBERED COPPER GEOMETRY PASS; NOT DFM RELEASE',
        'manufacturer_drawing':'Microchip DS20006006C p17 C04-3149 RevA; rotated90deg relative to figure',
        'pads':rows,'source_sha256':sha(path/(LAND+'.kicad_mod')),'PCB_created_or_saved':False},indent=2)+'\n')


def main():
    from kicad_native import Sheet,cache,sx,tag,one,children
    V.mkdir(parents=True,exist_ok=True)
    protected=json.loads((ROOT/'hardware/validation/phase27-current/source-after.json').read_text())
    assert all(sha(ROOT/p)==digest for p,digest in protected.items())
    w=Sheet('phase27-display-logic-review','UNAPPROVED DISPLAY LOGIC RAIL - NOT BACKLIGHT',1)
    pins=''
    for number,name,kind,x,y,angle in [('1','VOUT','power_out',10.16,2.54,180),
          ('2','GND','power_in',0,-10.16,90),('3','EN','input',-10.16,-2.54,0),
          ('4','VIN','power_in',-10.16,2.54,0),('5','EP','passive',5.08,-10.16,90)]:
        pins+=f'(pin {kind} line (at {x} {y} {angle}) (length 5.08) (name "{name}" (effects (font (size 1.27 1.27)))) (number "{number}" (effects (font (size 1.27 1.27)))))'
    cache[LIB]=sx.loads(f'''(symbol "{LIB}" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)
      (property "Reference" "U" (at 0 11.43 0) (effects (font (size 1.27 1.27))))
      (property "Value" "MIC5504-3.1YMT" (at 0 8.89 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "Package_DFN_QFN:{LAND}" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))
      (property "Datasheet" "https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MIC5501-02-03-04-300mA-Single-Output-LDO-in-Small-Packages-DS20006006.pdf" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))
      (symbol "MIC5504_3V1_YMT_0_1" (rectangle (start -5.08 5.08) (end 5.08 -5.08) (stroke (width 0) (type default)) (fill (type background))))
      (symbol "MIC5504_3V1_YMT_1_1" {pins}))''')
    # Resolve ERC's cache/library comparison against a real project-local
    # library, not an unknown nickname or a production/global table change.
    local=copy.deepcopy(cache[LIB]);local[1]=LIB.split(':')[1]
    (P/'display-logic-review.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "popcalc-review") '+sx.dumps(local)+')\n')
    (P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Phase27Review") (type "KiCad") (uri "${KIPRJMOD}/display-logic-review.kicad_sym") (options "") (descr "Isolated unapproved logic-rail review")))\n')
    w.component(LIB,'U801','MIC5504-3.1YMT CANDIDATE',139.7,78.74,NETS,
                footprint='Package_DFN_QFN:'+LAND,mpn='MIC5504-3.1YMT (ordering suffix pending)',refpos=(111.76,53.34))
    for ref,x,net in [('C801',63.5,'SWITCHED_INPUT_REVIEW'),('C802',238.76,'LOGIC_3V1_CANDIDATE')]:
        w.component('Device:C',ref,'1uF MIN EFFECTIVE / MPN PENDING',x,114.3,{'1':net,'2':'GND'},footprint='',refpos=(x-30.48,96.52))
    w.component('Connector_Generic:Conn_01x03','X801','NONPHYSICAL SUPPLY / LOGIC LOAD BOUNDARY',322.58,78.74,
                {'1':'SWITCHED_INPUT_REVIEW','2':'LOGIC_3V1_CANDIDATE','3':'GND'},footprint='',refpos=(258.06,53.34))
    for i,obj in enumerate(w.objects):
        if '(reference "X801"' in obj:w.objects[i]=obj.replace('(in_bom yes)','(in_bom no)').replace('(on_board yes)','(on_board no)')
    for i,net in enumerate(['GND','SWITCHED_INPUT_REVIEW']):
        w.component('power:PWR_FLAG',f'#FLG80{i}','PWR_FLAG',63.5+i*76.2,154.94,{'1':net},footprint='')
    w.text('ISOLATED REVIEW ONLY. No production library, schematic or PCB change. New regulator not approved.\nEN tracks its own switched VIN; upstream switch controls this study. No independent GPIO drives EN.\nFloating EN means OFF. EN must not exceed VIN during startup, shutdown or partial power.\nC801/C802 each require >=1uF EFFECTIVE at voltage/temperature/tolerance; no exact capacitor land/MPN chosen.',25.4,185.42,1.15)
    w.text('LOGIC LOAD ONLY: NEVER feed the TPS61165 backlight boost from this 300mA LDO.\nPanel current is missing; dropout, line/load/temperature budget and power/reset sequence remain UNQUALIFIED.\nA 3.3V fixed LDO is not an automatic substitute for a panel with a3.3V rail ceiling.\nPin numbers follow Microchip UDFN4 table; EP is represented as land5. Not SOT23-5 numbering.',25.4,223.52,1.15)
    schematic=P/'display-logic-review.kicad_sch'
    head=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{w.id}") (paper "A3") (title_block (title "Display logic power candidate - isolated review") (date "2026-10-24") (rev "UNAPPROVED"))'
    schematic.write_text(head+' (lib_symbols '+''.join(sx.dumps(x) for x in w.libs.values())+')\n'+'\n'.join(w.objects)+' (embedded_fonts no))\n')
    project=json.loads((ROOT/'hardware/popcalc.kicad_pro').read_text());project['erc']['erc_exclusions']=[]
    (P/'display-logic-review.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
    previous=V/'commands.json'
    if previous.exists() and any(x['returncode'] for x in json.loads(previous.read_text())):
        preserved=V/'failed-first-commands.json'
        if not preserved.exists():preserved.write_bytes(previous.read_bytes())
        for item in json.loads(previous.read_text()):
            log=V/(item['name']+'.log')
            if item['returncode'] and log.exists():
                saved=V/'failed-runs'/(item['name']+'-'+sha(log)[:10]);saved.mkdir(parents=True,exist_ok=True)
                if not (saved/'commands.json').exists():
                    (saved/'commands.json').write_bytes(previous.read_bytes());(saved/log.name).write_bytes(log.read_bytes())
    commands=[]
    def run(name,args):
        proc=subprocess.run([str(a) for a in args],cwd=ROOT,capture_output=True,text=True,encoding='utf8',errors='replace')
        (V/(name+'.log')).write_text(proc.stdout+proc.stderr)
        commands.append({'name':name,'command':list(map(str,args)),'returncode':proc.returncode})
        (V/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert proc.returncode==0,name
    cli=K/'kicad-cli.exe'
    run('netlist',[cli,'sch','export','netlist','-o',V/'review.net',schematic])
    run('ERC',[cli,'sch','erc','--format','json','-o',V/'erc.json',schematic])
    run('SVG',[cli,'sch','export','svg','-o',V/'svg',schematic])
    run('native-land',[K/'python.exe',Path(__file__),'--native'])
    tree=sx.loads((V/'review.net').read_text());nodes={(one(n,'ref')[1],str(one(n,'pin')[1])):one(net,'name')[1]
            for net in one(tree,'nets')[1:] for n in children(net,'node')}
    assert all(nodes['U801',n]=='/'+net for n,net in NETS.items())
    assert nodes['C801','1']==nodes['U801','4']==nodes['U801','3']
    assert nodes['C802','1']==nodes['U801','1'] and nodes['C802','2']==nodes['U801','2']==nodes['U801','5']
    violations=[v for sheet in json.loads((V/'erc.json').read_text())['sheets'] for v in sheet['violations']]
    assert not violations,violations
    current=D('.2')/D('2.61');output=(D('12')+D('.2'))*current
    assert output/D('3.1')>D('.300')
    with (P/'pin-net-review.csv').open('w',newline='',encoding='utf8') as out:
        writer=csv.writer(out);writer.writerow(['review_reference','pin','exported_net'])
        writer.writerows((ref,pin,net) for (ref,pin),net in sorted(nodes.items()) if ref in ('U801','C801','C802'))
    with (P/'bom-review.csv').open('w',newline='',encoding='utf8') as out:
        writer=csv.writer(out);writer.writerow(['reference','candidate','footprint','status'])
        writer.writerow(['U801','MIC5504-3.1YMT; exact ordering suffix pending','Package_DFN_QFN:'+LAND,'UNAPPROVED; LOGIC LOAD ONLY'])
        for ref in ('C801','C802'):writer.writerow([ref,'>=1uF effective X5R/X7R; MPN pending','','UNASSIGNED LAND; DERATING/SELECTION REQUIRED'])
    result={'status':'ISOLATED LOGIC-ONLY REVIEW PASS; ELECTRICAL RELEASE BLOCKED',
       'ERC_errors':0,'ERC_warnings':0,'IC_pin_net_assertions':5,'capacitor_and_enable_contract_checked':True,
       'unassigned_passive_footprints':['C801','C802'],
       'proposed_LED_current_A':str(current),'boost_output_including_sense_W':str(output),
       'minimum_ideal_3V1_input_A':str(output/D('3.1')),'logic_LDO_rated_A':'.300',
       'required_conversion_efficiency_to_stay_at_300mA':str(output/(D('3.1')*D('.300'))),
       'candidate_no_load_full_temperature_output_V':[str(D('3.1')*D('.97')),str(D('3.1')*D('1.03'))],
       'conservative_low_budget_after_40mV_load_change_V':str(D('3.1')*D('.97')-D('.040')),
       'budget_interpretation':'Datasheet-bound screening calculation, not a measured or predicted panel voltage. Actual panel current and dropout remain unknown.',
       'backlight_from_logic_LDO':'REJECTED even at nominal study point and ideal efficiency; losses/logic loads worsen it',
       'remaining_gates':['exact regulator and capacitor approval','panel maximum logic current and rail sequence',
           'dropout/line/load/temperature budget','GPIO/reset isolation','native land DFM and actual physical validation'],
       'protected_production_files':len(protected),'production_unchanged':all(sha(ROOT/p)==d for p,d in protected.items()),
       'PCB_sha256':sha(ROOT/'hardware/popcalc.kicad_pcb'),'charging_enabled':False,'physical_tested':False}
    assert result['production_unchanged']
    result['review_source_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in
        [Path(__file__).resolve(),schematic,P/'display-logic-review.kicad_sym',P/'sym-lib-table',
         P/'pin-net-review.csv',P/'bom-review.csv',V/'sources.json']}
    (V/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    import pymupdf
    doc=pymupdf.open(next((V/'svg').glob('*.svg')));doc[0].get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(str(V/'review-render.png'));doc.close()
    print(json.dumps(result,indent=2))


if __name__=='__main__':native() if '--native' in sys.argv else main()
