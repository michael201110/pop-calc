"""Build and validate isolated TPS63802 panel-logic rail proposal."""
from pathlib import Path
import copy, csv, hashlib, json, shutil, subprocess, sys

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'hardware/rev1/proposals/panel-supply-closure'
OUT = Path('D:/popcalc-offload/panel-supply-closure-20261026')
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin'
FP_NAME = 'TPS63802_DLA0010A_REVIEW'
L_FP_NAME = 'L_Coilcraft_XFL4015_REVIEW'


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def write_footprint():
    fpdir=P/'TPS63802_Review.pretty'; fpdir.mkdir(exist_ok=True)
    lines=[f'(footprint "{FP_NAME}" (version 20241229) (generator "popcalc_review")',
      '(layer "F.Cu") (descr "Review-only DLA0010A land pattern derived from TI TPS63802 Rev D pp35-37; exposed ground pad is duplicate pad 8")',
      '(attr smd)',
      '(property "Reference" "REF**" (at 0 -2.0 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
      f'(property "Value" "{FP_NAME}" (at 0 2.0 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
      '(fp_rect (start -1.0 -1.5) (end 1.0 1.5) (stroke (width 0.05) (type default)) (fill none) (layer "F.Fab"))']
    # Datasheet example board layout (top view): pin 1 starts upper left,
    # pin 5 lower left; pin 10 starts upper right, pin 6 lower right.
    for number in range(1,6):
        y=-1.0+(number-1)*0.5
        lines.append(f'(pad "{number}" smd roundrect (at -0.9 {y:g}) (size 0.9 0.25) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.2))')
    for number in range(6,11):
        y=1.0-(number-6)*0.5
        lines.append(f'(pad "{number}" smd roundrect (at 0.75 {y:g}) (size 0.6 0.25) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.2))')
    # TI's land-pattern example has a 1.3 x 0.25 mm central exposed ground
    # land offset 0.55 mm from package center; datasheet stencil splits it
    # into two 0.55 x 0.25 mm apertures with 0.2 mm separation (83% stated).
    lines.append('(pad "8" smd rect (at 0.55 0) (size 1.3 0.25) (layers "F.Cu" "F.Mask"))')
    for x1,x2 in [(-0.1,0.45),(0.65,1.2)]:
        lines.append(f'(fp_rect (start {x1:g} -0.125) (end {x2:g} 0.125) (stroke (width 0) (type solid)) (fill solid) (layer "F.Paste"))')
    lines.append('(embedded_fonts no))')
    (fpdir/f'{FP_NAME}.kicad_mod').write_text('\n'.join(lines)+'\n',encoding='utf8')
    (P/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "TPS63802_Review") (type "KiCad") (uri "${KIPRJMOD}/TPS63802_Review.pretty") (options "") (descr "Isolated DLA0010A review footprint derived from TI TPS63802 Rev D")))\n',encoding='utf8')
    # Coilcraft XFL4015 recommended land pattern from Doc 769-1, p.2.
    # Datasheet body is 4.0 x 4.0 mm; footprint pad geometry follows the
    # published 3.4 mm terminal-center spacing and 2.37 x 0.98 mm lands.
    ind=[f'(footprint "{L_FP_NAME}" (version 20241229) (generator "popcalc_review")',
      '(layer "F.Cu") (descr "Coilcraft XFL4015 recommended land pattern from Doc 769-1 p2; verify layout against supplier drawing")',
      '(attr smd)',
      '(property "Reference" "REF**" (at 0 -3.2 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
      f'(property "Value" "{L_FP_NAME}" (at 0 3.2 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
      '(fp_rect (start -2 -2) (end 2 2) (stroke (width 0.05) (type default)) (fill none) (layer "F.Fab"))',
      '(pad "1" smd rect (at -1.7 0) (size 2.37 0.98) (layers "F.Cu" "F.Paste" "F.Mask"))',
      '(pad "2" smd rect (at 1.7 0) (size 2.37 0.98) (layers "F.Cu" "F.Paste" "F.Mask"))',
      '(embedded_fonts no))']
    (fpdir/f'{L_FP_NAME}.kicad_mod').write_text('\n'.join(ind)+'\n',encoding='utf8')


def build():
    sys.path.insert(0, str(ROOT / 'hardware/tools'))
    from kicad_native import Sheet, sx, one, children, library, cache, tag, q

    P.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    write_footprint()
    w = Sheet('panel-supply-review', 'TPS63802 PANEL LOGIC SUPPLY - REVIEW ONLY', 1)
    # Derived from stock Conn_01x10 only for the native pin layout. Functional
    # names/numbers are overwritten from TI TPS63802 datasheet Rev D Table 7-1.
    key = 'TPS63802:TPS63802_REVIEW'
    d = copy.deepcopy(library('Connector_Generic:Conn_01x10'))
    d[1] = key
    for p in children(d, 'property'):
        if p[1] == 'Datasheet': p[2] = 'https://www.ti.com/lit/ds/symlink/tps63802.pdf'
        if p[1] == 'Description': p[2] = 'TPS63802 buck-boost converter; pin map from TI datasheet Rev D Table 7-1'
    pin_names = {'1':'EN','2':'MODE','3':'AGND','4':'FB','5':'PG','6':'VOUT','7':'L2','8':'GND','9':'L1','10':'VIN'}
    for sub in children(d, 'symbol'):
        suffix = str(sub[1]).split('_')[-2:]
        sub[1] = 'TPS63802_REVIEW_' + '_'.join(suffix)
        for pin in children(sub, 'pin'):
            number = str(one(pin, 'number')[1])
            one(pin, 'name')[1] = pin_names[number]
    cache[key] = d
    w.libs[key] = d

    nets = {
        '1':'PANEL_PRE_TPS22919_REVIEW', '2':'PANEL_PRE_TPS22919_REVIEW',
        '3':'GND', '4':'PANEL_FB_REVIEW', '5':None,
        '6':'PANEL_LOGIC_3V15_REVIEW', '7':'L2_REVIEW', '8':'GND',
        '9':'L1_REVIEW', '10':'PANEL_PRE_TPS22919_REVIEW'}
    pins = w.component(key, 'U601', 'TPS63802DLA / 3.15V REVIEW; land unapproved',
                       152.4, 91.44, nets, footprint=f'TPS63802_Review:{FP_NAME}', mpn='TPS63802DLA')
    assert set(pins) == set(pin_names)
    w.component('Device:L', 'L601', 'XFL4015-471MEC; 0.47uH',
                228.6, 68.58, {'1':'L1_REVIEW','2':'L2_REVIEW'}, footprint=f'TPS63802_Review:{L_FP_NAME}', mpn='XFL4015-471MEC')
    w.component('Device:C', 'C601', 'GRM188R61A106ME69D; 10uF 10V X5R',
                60.96, 48.26, {'1':'PANEL_PRE_TPS22919_REVIEW','2':'GND'}, footprint='Capacitor_SMD:C_0603_1608Metric', mpn='GRM188R61A106ME69D')
    w.component('Device:C', 'C603', 'GRM188R61A106ME69D; 10uF 10V X5R',
                86.36, 48.26, {'1':'PANEL_PRE_TPS22919_REVIEW','2':'GND'}, footprint='Capacitor_SMD:C_0603_1608Metric', mpn='GRM188R61A106ME69D')
    w.component('Device:C', 'C602', 'GRM188R60J226ME15J; 22uF 6.3V X5R',
                243.84, 48.26, {'1':'PANEL_LOGIC_3V15_REVIEW','2':'GND'}, footprint='Capacitor_SMD:C_0603_1608Metric', mpn='GRM188R60J226ME15J')
    w.component('Device:R', 'R601', '53.0k 0.1%; TNPW060353K0BEEA',
                236.22, 119.38, {'1':'PANEL_LOGIC_3V15_REVIEW','2':'PANEL_FB_REVIEW'}, footprint='Resistor_SMD:R_0603_1608Metric', mpn='TNPW060353K0BEEA')
    w.component('Device:R', 'R602', '10.0k 0.1%; TNPW060310K0BEEA',
                236.22, 144.78, {'1':'PANEL_FB_REVIEW','2':'GND'}, footprint='Resistor_SMD:R_0603_1608Metric', mpn='TNPW060310K0BEEA')
    w.component('Device:R', 'R603', '100k 0.1%; TNPW0603100KBEEA',
                60.96, 106.68, {'1':'PANEL_PRE_TPS22919_REVIEW','2':'GND'}, footprint='Resistor_SMD:R_0603_1608Metric', mpn='TNPW0603100KBEEA')
    # Nonphysical boundary makes upstream TPS22919-controlled rail and output
    # explicit without implying a production connector or adding a package.
    w.component('Connector_Generic:Conn_01x02', 'X601', 'NONPHYSICAL POWER BOUNDARY',
                48.26, 190.5, {'1':'PANEL_PRE_TPS22919_REVIEW','2':'GND'}, footprint='')
    for i, obj in enumerate(w.objects):
        if '(reference "X601"' in obj:
            w.objects[i] = obj.replace('(in_bom yes)', '(in_bom no)').replace('(on_board yes)', '(on_board no)')
    w.text('UPSTREAM: PANEL_PRE is the switched output of existing TPS22919 precursor; this candidate does not change that circuit.', 25.4, 220.98, 1.1)
    w.text('EN=switched PANEL_PRE with 100k pull-down: OFF when precursor is off, ON when precursor is present. MODE=VIN forces PWM.', 25.4, 228.6, 1.1)
    w.text('TI nominal values: 0.47uH L, two 10uF CIN, 22uF COUT. Verify effective capacitance under DC bias/temp and layout.', 25.4, 236.22, 1.1)
    w.text('SMD footprints assigned from supplier case size/land recommendations. TPS63802 review land remains isolated; pin map from TI Rev D Table 7-1.', 25.4, 243.84, 1.1)
    sch = P/'panel-supply-review.kicad_sch'
    header = f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{w.id}") (paper "A3") (title_block (title "TPS63802 panel logic rail candidate") (date "2026-10-26") (rev "REVIEW ONLY"))'
    sch.write_text(header+' (lib_symbols '+''.join(sx.dumps(x) for x in w.libs.values())+')\n'+'\n'.join(w.objects)+' (embedded_fonts no))\n', encoding='utf8')
    libdir = P/'TPS63802.kicad_sym'
    libdir.write_text('(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor") '+sx.dumps(d)+')\n', encoding='utf8')
    (P/'sym-lib-table').write_text('(sym_lib_table (lib (name "TPS63802") (type "KiCad") (uri "${KIPRJMOD}/TPS63802.kicad_sym") (options "") (descr "Isolated review symbol derived from generic 10-pin pin layout; function map from TI datasheet Rev D Table 7-1")))\n', encoding='utf8')
    project=json.loads((ROOT/'hardware/popcalc.kicad_pro').read_text()); project['erc']['erc_exclusions']=[]
    (P/'panel-supply-review.kicad_pro').write_text(json.dumps(project, indent=2), encoding='utf8')
    strict_dir=OUT/'expanded-project'
    strict_dir.mkdir(exist_ok=True)
    shutil.copy2(sch,strict_dir/sch.name)
    for name in ['TPS63802.kicad_sym','sym-lib-table','fp-lib-table']:
        shutil.copy2(P/name,strict_dir/name)
    shutil.copytree(P/'TPS63802_Review.pretty',strict_dir/'TPS63802_Review.pretty',dirs_exist_ok=True)
    strict_project=copy.deepcopy(project)
    for key in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']:
        strict_project['erc']['rule_severities'][key]='warning'
    (strict_dir/'panel-supply-review.kicad_pro').write_text(json.dumps(strict_project,indent=2),encoding='utf8')
    commands=[]
    for label,args in [('netlist',['sch','export','netlist','-o',OUT/'review.net',sch]),
                       ('erc',['sch','erc','--format','json','-o',OUT/'erc.json',sch]),
                       ('erc-expanded',['sch','erc','--severity-all','--format','json','-o',OUT/'erc-expanded.json',strict_dir/sch.name]),
                       ('svg',['sch','export','svg','-o',OUT/'svg',sch])]:
        cmd=[str(K/'kicad-cli.exe')]+list(map(str,args)); r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf8',errors='replace')
        (OUT/(label+'.log')).write_text(r.stdout+r.stderr,encoding='utf8')
        commands.append({'label':label,'command':cmd,'returncode':r.returncode})
        assert r.returncode==0,(label,r.stderr)
    (OUT/'commands.json').write_text(json.dumps(commands,indent=2))
    tree=sx.loads((OUT/'review.net').read_text(encoding='utf8'))
    comps={str(one(c,'ref')[1]):c for c in children(one(tree,'components'),'comp')}
    def comp_mpn(c):
        prop=next((p for p in children(c,'property') if one(p,'name')[1]=='MPN'),None)
        return str(one(prop,'value')[1]) if prop else ''
    selected={
      'U601':('TPS63802DLA','TPS63802_Review:TPS63802_DLA0010A_REVIEW'),
      'L601':('XFL4015-471MEC',f'TPS63802_Review:{L_FP_NAME}'),
      'C601':('GRM188R61A106ME69D','Capacitor_SMD:C_0603_1608Metric'),
      'C603':('GRM188R61A106ME69D','Capacitor_SMD:C_0603_1608Metric'),
      'C602':('GRM188R60J226ME15J','Capacitor_SMD:C_0603_1608Metric'),
      'R601':('TNPW060353K0BEEA','Resistor_SMD:R_0603_1608Metric'),
      'R602':('TNPW060310K0BEEA','Resistor_SMD:R_0603_1608Metric'),
      'R603':('TNPW0603100KBEEA','Resistor_SMD:R_0603_1608Metric')}
    actual_selected={ref:{'mpn':comp_mpn(comps[ref]),'footprint':str(one(comps[ref],'footprint')[1])} for ref in selected}
    assert all(actual_selected[ref]=={'mpn':mpn,'footprint':fp} for ref,(mpn,fp) in selected.items()),actual_selected
    cin_floor=2*10.0*0.8*0.5
    cout_floor=22.0*0.8*0.5
    assert cin_floor>=4.0 and cout_floor>=7.0,(cin_floor,cout_floor)
    (OUT/'component-selections.json').write_text(json.dumps({'expected':{r:{'mpn':m,'footprint':f} for r,(m,f) in selected.items()},'actual':actual_selected,'passed':True},indent=2))
    (OUT/'capacitance-screen.json').write_text(json.dumps({'input':{'count':2,'nominal_each_uF':10,'illustrative_tolerance_factor':0.8,'illustrative_dc_bias_factor':0.5,'screen_uF':cin_floor,'minimum_effective_uF':4.0,'passed':cin_floor>=4.0},'output':{'count':1,'nominal_uF':22,'illustrative_tolerance_factor':0.8,'illustrative_dc_bias_factor':0.5,'screen_uF':cout_floor,'minimum_effective_uF':7.0,'passed':cout_floor>=7.0},'limitation':'Illustrative screens only; manufacturer effective-capacitance curves over bias/temperature and layout are not verified.'},indent=2))
    nodes={(str(one(n,'ref')[1]),str(one(n,'pin')[1])):str(one(net,'name')[1])
           for net in children(one(tree,'nets'),'net') for n in children(net,'node')}
    expected={('U601','1'):'/PANEL_PRE_TPS22919_REVIEW',('U601','2'):'/PANEL_PRE_TPS22919_REVIEW',
      ('U601','3'):'/GND',('U601','4'):'/PANEL_FB_REVIEW',('U601','6'):'/PANEL_LOGIC_3V15_REVIEW',
      ('U601','7'):'/L2_REVIEW',('U601','8'):'/GND',('U601','9'):'/L1_REVIEW',('U601','10'):'/PANEL_PRE_TPS22919_REVIEW',
      ('L601','1'):'/L1_REVIEW',('L601','2'):'/L2_REVIEW',('C601','1'):'/PANEL_PRE_TPS22919_REVIEW',('C601','2'):'/GND',
      ('C603','1'):'/PANEL_PRE_TPS22919_REVIEW',('C603','2'):'/GND',
      ('C602','1'):'/PANEL_LOGIC_3V15_REVIEW',('C602','2'):'/GND',('R601','1'):'/PANEL_LOGIC_3V15_REVIEW',
      ('R601','2'):'/PANEL_FB_REVIEW',('R602','1'):'/PANEL_FB_REVIEW',('R602','2'):'/GND',
      ('R603','1'):'/PANEL_PRE_TPS22919_REVIEW',('R603','2'):'/GND'}
    assert all(nodes.get(k)==v for k,v in expected.items()), (expected,nodes)
    # MODE forced-PWM ties directly to VIN. EN shares switched upstream rail,
    # with R603 guaranteeing a pull-down at precursor-off.
    assert nodes['U601','1']==nodes['U601','2']==nodes['U601','10']
    assert 'unconnected-(U601-PG-Pad5)' in nodes.get(('U601','5'), '')
    corners=subprocess.run([sys.executable,str(ROOT/'hardware/tools/check_tps63802_corners.py'),str(OUT/'review.net')],
                           capture_output=True,text=True,check=True)
    (OUT/'corner-check.txt').write_text(corners.stdout,encoding='utf8')
    subprocess.run([str(K/'python.exe'),str(ROOT/'hardware/tools/check_tps63802_footprint.py')],
                   capture_output=True,text=True,check=True)
    erc=json.loads((OUT/'erc.json').read_text(encoding='utf8'))
    expanded=json.loads((OUT/'erc-expanded.json').read_text(encoding='utf8'))
    violations=[v for s in erc['sheets'] for v in s['violations']]
    expanded_v=[v for s in expanded['sheets'] for v in s['violations']]
    (OUT/'pin-net-assertions.json').write_text(json.dumps({'expected':{f'{a}.{b}':c for (a,b),c in expected.items()},'actual':{f'{a}.{b}':v for (a,b),v in nodes.items()},'assertions':len(expected),'passed':True},indent=2))
    result={'status':'ISOLATED CIRCUIT CONNECTIVITY CHECKED; COMPONENT REVIEW AND SYSTEM APPROVAL OPEN',
      'schematic':str(sch.relative_to(ROOT)).replace('\\','/'),'schematic_sha256':sha(sch),
      'native_netlist_sha256':sha(OUT/'review.net'),'critical_pin_net_assertions':len(expected),
      'default_erc_violations':len(violations),'expanded_erc_violations':len(expanded_v),
      'expanded_unassigned_footprint_findings':[v for v in expanded_v if 'footprint' in json.dumps(v).lower()],
      'review_footprint':'isolated DLA0010A land assigned; not approved for production',
      'native_footprint_check':json.loads((OUT/'footprint-check.json').read_text(encoding='utf8')),
      'panel_max_current_A':None,'sequence_qualified':False,'production_modified':False,
      'corner_checker':'hardware/tools/check_tps63802_corners.py parsed R601/R602 from exported netlist',
      'corner_result':corners.stdout.strip(),
      'component_selection_checks':len(selected),'component_selections_passed':True,
      'input_capacitance_nominal_uF':20,'input_capacitance_screen_uF':cin_floor,
      'output_capacitance_screen_uF':cout_floor,
      'input_capacitance_screen_assumptions':'two 10uF caps, each 80% tolerance factor and 50% DC-bias factor; aggregate screen = 2*10*0.8*0.5 = 8uF, before other losses'}
    (OUT/'result.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result,indent=2))


if __name__=='__main__': build()
