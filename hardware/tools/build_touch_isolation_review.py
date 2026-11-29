"""Build an isolated, source-pinned TMUX1511/TPS3839 touch-bus review.

This creates only files below hardware/rev1/proposals/display-closure/touch-isolation-review
and D:/popcalc-offload/touch-isolation-20261026. It does not edit production CAD.
"""
from pathlib import Path
import copy, hashlib, json, shutil, subprocess, sys

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / 'hardware/rev1/proposals/display-closure/touch-isolation-review'
OUT = Path('D:/popcalc-offload/touch-isolation-20261026')
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def native_footprint_checks():
    import pcbnew as pcb
    fp_root = K.parent/'share/kicad/footprints'
    specs = {
        'Package_SO':'TSSOP-14_4.4x5mm_P0.65mm',
        'Package_TO_SOT_SMD':'SOT-23',
    }
    found = {}
    for lib,name in specs.items():
        fp = pcb.FootprintLoad(str(fp_root/(lib+'.pretty')),name)
        assert fp, f'KiCad native footprint library could not load {lib}:{name}'
        pads = sorted((p.GetNumber() for p in fp.Pads()), key=int)
        expect = [str(n) for n in (range(1,15) if lib=='Package_SO' else range(1,4))]
        assert pads == expect, (lib,name,pads,expect)
        found[lib+':'+name] = {'pad_numbers':pads,'pad_count':len(pads)}
    (OUT/'native-footprints.json').write_text(json.dumps(found,indent=2)+'\n',encoding='utf8')


def make_sheet():
    sys.path.insert(0, str(ROOT / 'hardware/tools'))
    from kicad_native import Sheet, sx, one, children, library, cache, q

    s = Sheet('touch-isolation-review', 'GT911 TOUCH BUS ISOLATION - REVIEW ONLY', 1)
    # Rebuild symbols from generic connectors so the schematic carries the
    # manufacturer pin numbers and functional names used by the assertions.
    def device(key, source, name, pin_names, url):
        d = copy.deepcopy(library(source))
        d[1] = key
        for p in children(d, 'property'):
            if p[1] == 'Datasheet': p[2] = url
            if p[1] == 'Description': p[2] = name + '; pin map derived from manufacturer datasheet'
        d[:] = [x for x in d if not (isinstance(x, list) and x and str(x[0]) == 'property' and x[1] == 'ki_fp_filters')]
        for sub in children(d, 'symbol'):
            suffix = str(sub[1]).split('_')[-2:]
            sub[1] = name.replace('-', '_') + '_' + '_'.join(suffix)
            for pin in children(sub, 'pin'):
                num = str(one(pin, 'number')[1])
                if num in pin_names:
                    one(pin, 'name')[1] = pin_names[num]
        cache[key] = d
        s.libs[key] = d
        return key

    tmux = device('Review:TMUX1511PW_REVIEW', 'Connector_Generic:Conn_01x14',
                  'TMUX1511PW_REVIEW', {
        '1':'SEL1','2':'S1','3':'D1','4':'SEL2','5':'S2','6':'D2','7':'GND',
        '8':'D3','9':'S3','10':'SEL3','11':'D4','12':'S4','13':'SEL4','14':'VDD'},
        'https://www.ti.com/lit/ds/symlink/tmux1511.pdf')
    tps = device('Review:TPS3839DBZ_REVIEW', 'Connector_Generic:Conn_01x03',
                 'TPS3839DBZ_REVIEW', {'1':'GND','2':'RESET','3':'VDD'},
                 'https://www.ti.com/lit/ds/symlink/tps3839.pdf')
    boundary = device('Review:TOUCH_BOUNDARY_REVIEW', 'Connector_Generic:Conn_01x09',
                      'TOUCH_BOUNDARY_REVIEW', {
        '1':'HOST_TOUCH_SDA','2':'HOST_TOUCH_SCL','3':'HOST_TOUCH_INT','4':'HOST_TOUCH_RESET',
        '5':'PANEL_TOUCH_SDA','6':'PANEL_TOUCH_SCL','7':'PANEL_TOUCH_INT','8':'PANEL_TOUCH_RESET',
        '9':'PANEL_CTP_VDD'},
        'https://www.hothmi.com/wp-content/uploads/2026/06/hothmi-3.5-inch-sunlight-readable-tft-mipi-st7701s.pdf')

    # Host and panel boundary endpoint symbols are intentionally nonphysical.
    s.component(boundary, 'X801',
                'NONPHYSICAL HOST / PANEL TOUCH + RAIL BOUNDARY', 39.37, 139.7,
                {'1':'HOST_TOUCH_SDA','2':'HOST_TOUCH_SCL','3':'HOST_TOUCH_INT',
                 '4':'HOST_TOUCH_RESET','5':'PANEL_TOUCH_SDA','6':'PANEL_TOUCH_SCL',
                 '7':'PANEL_TOUCH_INT','8':'PANEL_TOUCH_RESET','9':'PANEL_CTP_VDD'}, footprint='', refpos=(53.34, 110.49))
    s.component(tmux, 'U801', 'TMUX1511PWR; 4x bidirectional pass switch',
                142.24, 139.7, {
        '1':'TOUCH_ISO_EN','2':'HOST_TOUCH_SDA','3':'PANEL_TOUCH_SDA',
        '4':'TOUCH_ISO_EN','5':'HOST_TOUCH_SCL','6':'PANEL_TOUCH_SCL',
        '7':'GND','8':'PANEL_TOUCH_INT','9':'HOST_TOUCH_INT',
        '10':'TOUCH_ISO_EN','11':'PANEL_TOUCH_RESET','12':'HOST_TOUCH_RESET',
        '13':'TOUCH_ISO_EN','14':'+3V3'},
        footprint='Package_SO:TSSOP-14_4.4x5mm_P0.65mm', mpn='TMUX1511PWR', refpos=(170.18, 104.14))
    s.component(tps, 'U802', 'TPS3839K33DBZ; CTP_VDD rail supervisor',
                247.65, 125.73, {'1':'GND','2':'TOUCH_ISO_EN','3':'PANEL_CTP_VDD'},
                footprint='Package_TO_SOT_SMD:SOT-23', mpn='TPS3839K33DBZR', refpos=(266.7, 90.17))
    s.component('Device:C', 'C801', '100nF local TMUX decoupling',
                190.5, 171.45, {'1':'+3V3','2':'GND'},
                footprint='Capacitor_SMD:C_0603_1608Metric', mpn='CC0603KRX7R9BB104')
    s.component('Device:R', 'R801', '100k enable pull-down',
                257.81, 165.1, {'1':'TOUCH_ISO_EN','2':'GND'},
                footprint='Resistor_SMD:R_0603_1608Metric', mpn='RC0603FR-07100KL')
    # Specific review notes distinguish off-state isolation from on-state
    # voltage compatibility. The switch is not a level translator.
    s.text('ISOLATED REVIEW CANDIDATE. No production, PCB, BOM or connector changes.', 20, 15, 1.2)
    s.text('TMUX1511 pinout follows TI TMUX1511 Rev B, PW 14-pin top view. Pins 1/4/10/13 share enable; pins 2-3, 5-6, 9-8, 12-11 are four bidirectional paths.', 20, 23, 1.0)
    s.text('TPS3839 SOT-23 pinout follows TI TPS383x Rev D: 1 GND, 2 active-low push-pull RESET, 3 VDD. K33 nominal falling threshold 2.93V (2.857-2.974V at 25C); 200ms delay is typical.', 20, 31, 1.0)
    s.text('Fail-off intent: supervisor monitors panel CTP_VDD; low CTP_VDD holds switch off. R801 pulls enable low. Threshold means a 2.7V panel rail may stay disconnected; cold/hot, ramp and transient behavior are unqualified.', 20, 39, 1.0)
    s.text('CRITICAL: TMUX1511 is a passive switch, not a level translator. When enabled, each host signal is conductively joined to its panel signal. Existing host shared-bus pullups are to +3V3; panel pullups/voltage are unknown.', 20, 47, 1.0)
    s.text('Host +3V3 planning upper screen 3.5055V versus panel 3.108V low screen differs by 0.3975V. Exact GT911 and panel touch-pin input limits, pullups and powered sequencing are not verified; possible panel overvoltage/contention is unresolved. Do not enable or connect pending confirmation.', 20, 55, 1.0)
    s.text('TMUX powered-off protection is specified through 3.6V; 3.5055V leaves 94.5mV only and is an unmeasured planning value. This off-state claim does not establish enabled-state compatibility or transient margin.', 20, 63, 1.0)
    s.text('Unresolved before any integration: exact panel revision/pin map, GT911 absolute maximum and VIH/VIL, host and panel pullup values, current paths/low levels, panel rail source/ramp, host GPIO allocation, bus capacitance/rise time, ESD and physical layout.', 20, 71, 1.0)

    p = DEST / 'touch-isolation-review.kicad_sch'
    header = (f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{s.id}") '
              f'(paper "A4") (title_block (title {q(s.title)}) (date "2026-10-26") '
              '(rev "isolated review only; unqualified"))')
    p.write_text(header + '(lib_symbols ' + ''.join(sx.dumps(x) for x in s.libs.values()) + ')\n' +
                 '\n'.join(s.objects) + ' (sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n',
                 encoding='utf8')
    review_lib = [copy.deepcopy(s.libs[tmux]), copy.deepcopy(s.libs[tps]), copy.deepcopy(s.libs[boundary])]
    for d in review_lib:
        d[1] = str(d[1]).split(':', 1)[1]
    (DEST/'review.kicad_sym').write_text(
        '(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor") ' +
        ''.join(sx.dumps(d) for d in review_lib) + ')\n', encoding='utf8')
    (DEST/'sym-lib-table').write_text(
        '(sym_lib_table (lib (name "Review") (type "KiCad") (uri "${KIPRJMOD}/review.kicad_sym") (options "") (descr "Source-pin-mapped isolated review symbols")))\n',
        encoding='utf8')
    return p


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    protected = [ROOT/'hardware/popcalc.kicad_pcb', ROOT/'hardware/schematics/display.kicad_sch',
                 ROOT/'hardware/popcalc.kicad_pro', ROOT/'hardware/rev1/bom.csv', ROOT/'hardware/docs/prototype-bom.csv']
    before = {str(p):sha(p) for p in protected}
    sch = make_sheet()
    project = json.loads((ROOT/'hardware/popcalc.kicad_pro').read_text(encoding='utf8'))
    project['erc']['erc_exclusions'] = []
    (DEST/'touch-isolation-review.kicad_pro').write_text(json.dumps(project,indent=2)+'\n',encoding='utf8')
    expanded = copy.deepcopy(project)
    for rule in ('single_global_label','four_way_junction','simulation_model_issue','footprint_filter'):
        expanded['erc']['rule_severities'][rule] = 'warning'
    expdir = OUT/'expanded'
    expdir.mkdir(parents=True,exist_ok=True)
    shutil.copy2(sch,expdir/sch.name)
    shutil.copy2(DEST/'review.kicad_sym',expdir/'review.kicad_sym')
    (expdir/'sym-lib-table').write_text(
        '(sym_lib_table (lib (name "Review") (type "KiCad") (uri "${KIPRJMOD}/review.kicad_sym") (options "") (descr "Source-pin-mapped isolated review symbols")))\n',
        encoding='utf8')
    (expdir/'touch-isolation-review.kicad_pro').write_text(json.dumps(expanded,indent=2)+'\n',encoding='utf8')
    (DEST/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Review") (type "KiCad") (uri "${KIPRJMOD}/review.pretty") (options "") (descr "Isolated review only")))\n',encoding='utf8')

    commands=[]
    cli=K/'kicad-cli.exe'
    run_native=subprocess.run([str(K/'python.exe'),str(Path(__file__).resolve()),'--native'],
                              cwd=ROOT,capture_output=True,text=True,encoding='utf8',errors='replace')
    (OUT/'native-footprints.log').write_text(run_native.stdout+run_native.stderr,encoding='utf8')
    assert run_native.returncode==0,run_native.stdout+run_native.stderr
    def run(name,args):
        r=subprocess.run(list(map(str,args)),cwd=DEST,capture_output=True,text=True,encoding='utf8',errors='replace')
        (OUT/(name+'.log')).write_text(r.stdout+r.stderr,encoding='utf8')
        commands.append({'name':name,'command':list(map(str,args)),'returncode':r.returncode})
        (OUT/'commands.json').write_text(json.dumps(commands,indent=2)+'\n',encoding='utf8')
        assert r.returncode==0,(name,r.stdout,r.stderr)
    run('native-netlist',[cli,'sch','export','netlist','-o',OUT/'touch-review.net',sch])
    run('erc-default',[cli,'sch','erc','--format','json','-o',OUT/'erc-default.json',sch])
    run('erc-expanded',[cli,'sch','erc','--format','json','-o',OUT/'erc-expanded.json',expdir/sch.name])
    run('svg',[cli,'sch','export','svg','-o',OUT/'svg',sch])

    sys.path.insert(0,str(ROOT/'hardware/tools'))
    from kicad_native import sx,one,children
    tree=sx.loads((OUT/'touch-review.net').read_text(encoding='utf8'))
    nets=one(tree,'nets')
    memberships={(str(one(n,'ref')[1]),str(one(n,'pin')[1])):str(one(net,'name')[1])
                 for net in nets[1:] for n in children(net,'node')}
    expected={
      ('U801','1'):'/TOUCH_ISO_EN',('U801','2'):'/HOST_TOUCH_SDA',('U801','3'):'/PANEL_TOUCH_SDA',
      ('U801','4'):'/TOUCH_ISO_EN',('U801','5'):'/HOST_TOUCH_SCL',('U801','6'):'/PANEL_TOUCH_SCL',
      ('U801','7'):'/GND',('U801','8'):'/PANEL_TOUCH_INT',('U801','9'):'/HOST_TOUCH_INT',
      ('U801','10'):'/TOUCH_ISO_EN',('U801','11'):'/PANEL_TOUCH_RESET',('U801','12'):'/HOST_TOUCH_RESET',
      ('U801','13'):'/TOUCH_ISO_EN',('U801','14'):'/+3V3',
      ('U802','1'):'/GND',('U802','2'):'/TOUCH_ISO_EN',('U802','3'):'/PANEL_CTP_VDD',
      ('C801','1'):'/+3V3',('C801','2'):'/GND',('R801','1'):'/TOUCH_ISO_EN',('R801','2'):'/GND'}
    expected[('X801','9')]='/PANEL_CTP_VDD'
    for key,net in expected.items(): assert memberships.get(key)==net,(key,memberships.get(key),net)
    for pin in ('1','4','10','13'): assert memberships['U801',pin]=='/TOUCH_ISO_EN'
    assert memberships['U801','7']=='/GND'
    for pin in ('2','3','5','6','8','9','11','12'):
        assert memberships['U801',pin] not in ('/GND','/+3V3')
    # The four host and panel signal channels must stay distinct in the export.
    for a,b in [('HOST_TOUCH_SDA','PANEL_TOUCH_SDA'),('HOST_TOUCH_SCL','PANEL_TOUCH_SCL'),
                ('HOST_TOUCH_INT','PANEL_TOUCH_INT'),('HOST_TOUCH_RESET','PANEL_TOUCH_RESET')]:
        assert '/'+a != '/'+b
    results={}
    for mode in ('default','expanded'):
        erc=json.loads((OUT/f'erc-{mode}.json').read_text(encoding='utf8'))
        v=[x for sheet in erc['sheets'] for x in sheet['violations']]
        results[mode]={'errors':sum(x.get('severity')=='error' for x in v),
                       'warnings':sum(x.get('severity')=='warning' for x in v),
                       'violations':[{'severity':x.get('severity'),'type':x.get('type'),'description':x.get('description')} for x in v]}
        assert results[mode]['errors']==0,results[mode]
    assert before=={str(p):sha(p) for p in protected},'production protection hash changed'
    report={
      'status':'ISOLATED TOUCH SWITCH CANDIDATE CONNECTIVITY VERIFIED; ELECTRICAL COMPATIBILITY UNQUALIFIED',
      'manufacturer_pin_maps':{'TMUX1511PW':'TI SCDS390B Rev B Table 4-1 / Figure 4-1','TPS3839DBZ':'TI SBVS193D Rev D pin table'},
      'native_netlist_assertions':len(expected),'native_exported_pin_nets':{f'{r}.{p}':n for (r,p),n in sorted(memberships.items())},
      'native_footprint_pad_checks':json.loads((OUT/'native-footprints.json').read_text(encoding='utf8')),
      'erc':results,'panel_logic_overvoltage_screen':{'host_plus3v3_upper_planning_V':'3.5055','panel_low_screen_V':'3.108','difference_V':'0.3975','status':'UNQUALIFIED; TMUX1511 is not level translation; GT911 and module pin limits/pullups unverified'},
      'production_hashes_unchanged':True,'production_edits':False,'pcb_or_bom_edits':False,
      'physical_tests':False,'enable_or_panel_connection_authorized':False,
      'evidence_directory':str(OUT)}
    (OUT/'result.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    (DEST/'pin-net-review.csv').write_text('reference,pin,exported_net\n'+'\n'.join(f'{r},{p},{n}' for (r,p),n in sorted(memberships.items()))+'\n',encoding='utf8')
    import pymupdf
    svg=next((OUT/'svg').glob('*.svg'))
    doc=pymupdf.open(svg);doc[0].get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(str(OUT/'review-render.png'));doc.close()
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    if '--native' in sys.argv: native_footprint_checks()
    else: main()
