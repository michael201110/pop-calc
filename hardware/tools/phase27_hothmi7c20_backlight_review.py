"""Generate and verify an isolated native KiCad HOTHMI 7C20 backlight review."""
from pathlib import Path
import copy
import csv
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'hardware/rev1/proposals/phase27-hothmi7c20-backlight'
E = P / 'evidence'
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin'
SCH = P / 'hothmi-7c20-backlight-review.kicad_sch'
PROJECT = P / 'hothmi-7c20-backlight-review.kicad_pro'
SYMBOL_LIB = P / 'TPS61169_Review.kicad_sym'
PANEL_LIB = P / 'HOTHMI_7C20_Review.kicad_sym'
U_LIB = 'TPS61169_Review:TPS61169DCKR'
J_LIB = 'HOTHMI_7C20_Review:Conn_01x20_7C20'
B_LIB = 'Review_Boundary:Conn_01x02'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    sys.path.insert(0, str(ROOT / 'hardware/tools'))
    import kicad_native as kn

    E.mkdir(parents=True, exist_ok=True)
    w = kn.Sheet('hothmi-7c20-backlight-review',
                 'HOTHMI 7C20 V3-1 BACKLIGHT - ISOLATED REVIEW', 1)

    # Start with standard numbered connector graphics and replace the labels,
    # pin electrical types and part metadata from the TI datasheet.
    u = copy.deepcopy(kn.library('Connector_Generic:Conn_01x05'))
    u[1] = U_LIB
    pin_names = {'1': 'SW', '2': 'GND', '3': 'FB', '4': 'CTRL', '5': 'VIN'}
    pin_types = {'1': 'output', '2': 'power_in', '3': 'input',
                 '4': 'input', '5': 'power_in'}
    for prop in kn.children(u, 'property'):
        if prop[1] == 'Reference': prop[2] = 'U'
        if prop[1] == 'Value': prop[2] = 'TPS61169DCKR'
        if prop[1] == 'Footprint': prop[2] = 'Package_TO_SOT_SMD:SOT-353_SC-70-5'
        if prop[1] == 'Datasheet': prop[2] = 'https://www.ti.com/lit/ds/symlink/tps61169.pdf'
        if prop[1] == 'Description': prop[2] = 'TI TPS61169 38V WLED boost driver, pin mapping from TI SNVSA40B Rev B Table 4-1'
    u[:] = [x for x in u if not (kn.tag(x)=='property' and x[1]=='ki_fp_filters')]
    for sub in kn.children(u, 'symbol'):
        tail = str(sub[1]).rsplit('_', 2)
        sub[1] = 'TPS61169DCKR_' + '_'.join(tail[-2:])
        for pin in kn.children(sub, 'pin'):
            number = str(kn.one(pin, 'number')[1])
            pin[1] = kn.sx.Symbol(pin_types[number])
            kn.one(pin, 'name')[1] = pin_names[number]
    kn.cache[U_LIB] = u
    w.libs[U_LIB] = u

    j = copy.deepcopy(kn.library('Connector_Generic:Conn_01x20'))
    j[1] = J_LIB
    panel_names = {
        '1':'CTP_INT','2':'CTP_SDA','3':'CTP_SCL','4':'CTP_RTN','5':'CTP_VDD',
        '6':'VCI','7':'IOVCC','8':'GND','9':'D1P','10':'D1N','11':'GND',
        '12':'DCKP','13':'DCKN','14':'GND','15':'D0P','16':'D0N',
        '17':'GND','18':'RESX','19':'LEDK','20':'LEDA'}
    for prop in kn.children(j, 'property'):
        if prop[1] == 'Reference': prop[2] = 'J'
        if prop[1] == 'Value': prop[2] = 'HOTHMI TFT-H035B22WVIST7C20 V3-1'
        if prop[1] == 'Footprint': prop[2] = ''
        if prop[1] == 'Description': prop[2] = 'Nonphysical panel boundary; 20-pin names from HOTHMI series drawing Rev 0-1 p9-10'
    j[:] = [x for x in j if not (kn.tag(x)=='property' and x[1]=='ki_fp_filters')]
    for sub in kn.children(j, 'symbol'):
        tail = str(sub[1]).rsplit('_', 2)
        sub[1] = 'Conn_01x20_7C20_' + '_'.join(tail[-2:])
        for pin in kn.children(sub, 'pin'):
            number = str(kn.one(pin, 'number')[1])
            kn.one(pin, 'name')[1] = panel_names[number]
    kn.cache[J_LIB] = j
    w.libs[J_LIB] = j

    b = copy.deepcopy(kn.library('Connector_Generic:Conn_01x02'))
    b[1] = B_LIB
    for prop in kn.children(b, 'property'):
        if prop[1] == 'Reference': prop[2] = 'X'
        if prop[1] == 'Value': prop[2] = 'REVIEW INTERFACE BOUNDARY'
        if prop[1] == 'Footprint': prop[2] = ''
        if prop[1] == 'Description': prop[2] = 'Nonphysical off-sheet rail/signal boundary for isolated review only'
    b[:] = [x for x in b if not (kn.tag(x)=='property' and x[1]=='ki_fp_filters')]
    for sub in kn.children(b, 'symbol'):
        tail = str(sub[1]).rsplit('_', 2)
        sub[1] = 'Conn_01x02_' + '_'.join(tail[-2:])
    kn.cache[B_LIB] = b
    w.libs[B_LIB] = b

    # Physical circuit candidates.
    w.component(U_LIB, 'U701', 'TPS61169DCKR / 2.7-5.5V WLED boost',
                154.94, 104.14,
                {'1':'BL_SW','2':'GND','3':'BL_LED_K','4':'LCD_BL_PWM','5':'SYS_RAW'},
                footprint='Package_TO_SOT_SMD:SOT-353_SC-70-5',
                mpn='TPS61169DCKR', refpos=(154.94, 73.66))
    w.component('Device:L', 'L701', '10uH / LPS4018-103MRC',
                116.84, 58.42, {'1':'SYS_RAW','2':'BL_SW'},
                footprint='Inductor_SMD:L_Coilcraft_LPS4018',
                mpn='LPS4018-103MRC', refpos=(116.84, 38.1))
    # KiCad Device:D_Schottky pin 1 is K (cathode), pin 2 is A (anode).
    w.component('Device:D_Schottky', 'D701', '60V 3A / ROHM RBR3MM60BTFTR',
                205.74, 58.42, {'1':'BL_LED_A','2':'BL_SW'},
                footprint='Diode_SMD:D_SOD-123F',
                mpn='RBR3MM60BTFTR', refpos=(205.74, 38.1))
    w.component('Device:C', 'C701', '4.7uF 10V X7R / GMC10X7R475K10NT',
                64.77, 157.48, {'1':'SYS_RAW','2':'GND'},
                footprint='Capacitor_SMD:C_0603_1608Metric',
                mpn='GMC10X7R475K10NT', refpos=(64.77, 137.16))
    w.component('Device:C', 'C702', '1uF 100V X7R / MAASH31LSB7105KTCA01',
                243.84, 157.48, {'1':'BL_LED_A','2':'GND'},
                footprint='Capacitor_SMD:C_1206_3216Metric',
                mpn='MAASH31LSB7105KTCA01', refpos=(243.84, 137.16))
    w.component('Device:R', 'R701', '2.80R 1% / CRCW06032R80FKEA',
                205.74, 137.16, {'1':'BL_LED_K','2':'GND'},
                footprint='Resistor_SMD:R_0603_1608Metric',
                mpn='CRCW06032R80FKEA', refpos=(205.74, 116.84))
    w.component('Device:R', 'R702', '100k 1% / RC0603FR-07100KL',
                64.77, 218.44, {'1':'LCD_BL_PWM','2':'GND'},
                footprint='Resistor_SMD:R_0603_1608Metric',
                mpn='RC0603FR-07100KL', refpos=(64.77, 198.12))

    panel_map = {str(n):None for n in range(1,19)}
    panel_map.update({'19':'BL_LED_K','20':'BL_LED_A'})
    pins = w.component(J_LIB, 'J701', '7C20 V3-1 FPC / NONPHYSICAL BOUNDARY',
                       48.26, 81.28, panel_map, footprint='',
                       mpn='TFT-H035B22WVIST7C20 V3-1', refpos=(25.4, 52.07))
    # This connector is an interface witness only. No physical connector is
    # added to the production design by this review sheet.
    for i, obj in enumerate(w.objects):
        if '(reference "J701"' in obj:
            # Keep this non-BOM boundary in the review netlist so its two LED
            # endpoints can be asserted; it has no assigned physical land.
            w.objects[i] = obj.replace('(in_bom yes)', '(in_bom no)')

    # Off-sheet rail and host PWM interfaces. Boundary flags are ERC markers,
    # not literal power sources.
    w.component(B_LIB, 'X701', 'NONPHYSICAL SYS_RAW INPUT',
                64.77, 254.0, {'1':'SYS_RAW','2':'GND'}, footprint='',
                refpos=(64.77, 238.76))
    w.component(B_LIB, 'X702', 'NONPHYSICAL HOST PWM',
                154.94, 254.0, {'1':'LCD_BL_PWM','2':'GND'}, footprint='',
                refpos=(154.94, 238.76))
    for i, obj in enumerate(w.objects):
        if '(reference "X701"' in obj or '(reference "X702"' in obj:
            w.objects[i] = obj.replace('(in_bom yes)', '(in_bom no)').replace('(on_board yes)', '(on_board no)')
    w.component('power:PWR_FLAG', '#FLG0701', 'EXTERNAL SYS_RAW BOUNDARY',
                104.14, 254.0, {'1':'SYS_RAW'}, footprint='')
    w.component('power:PWR_FLAG', '#FLG0702', 'EXTERNAL PWM BOUNDARY',
                200.66, 254.0, {'1':'LCD_BL_PWM'}, footprint='')
    w.component('power:PWR_FLAG', '#FLG0703', 'GROUND REFERENCE',
                243.84, 254.0, {'1':'GND'}, footprint='')

    w.text('ISOLATED REVIEW ONLY — no production schematic, PCB, BOM, or panel power changed.', 25.4, 292.1, 1.35)
    w.text('HOTHMI 7C20 V3-1: Vf=12.0 +/-1.0V; If=80mA at 700 +/-100 cd/m2; 55mA at 500 +/-100 cd/m2. 80mA is typical, not a published maximum.', 25.4, 302.26, 1.05)
    w.text('R701=2.80R 1% gives 66.48 / 72.86 / 79.37mA across TPS61169 VREF 188/204/220mV; VREF bounds are specified only at TA >=25C.', 25.4, 312.42, 1.05)
    w.text('TPS61169 VIN 2.7-5.5V; use planned SYS_RAW 2.85-4.4V only after rail bounds are measured. PWM logic: VIH>=1.2V, VIL<=0.4V; R702 defaults CTRL low.', 25.4, 322.58, 1.05)
    w.text('Current screen: 1.2A min / 1.8A typ / 2.4A max switch limit. LPS4018 peak estimate (~0.640A) assumes 80% efficiency, L=8uH and f=0.75MHz; not a worst-case guarantee.', 25.4, 332.74, 1.05)
    w.text('D701 60V reverse / 3A average ROHM RBR3MM60BTFTR. Its 30A IFSM is one-cycle only; validate repetitive peak and thermal behavior. OVP max 39V vs SW abs max 40V; measure overshoot.', 25.4, 342.9, 1.05)
    w.text('CTRL low stops switching after 2.5ms but TI documents a DC path VIN->L701->D701->LEDs; Vf 11V minimum at stated test condition exceeds 4.4V planned VIN. Validate off leakage, panel-open/short, startup, hot-plug and partial power.', 25.4, 353.06, 1.05)

    header = ('(kicad_sch (version 20250114) (generator "eeschema") '
              f'(uuid "{w.id}") (paper "A3") '
              '(title_block (title "HOTHMI 7C20 V3-1 backlight review") '
              '(date "2026-10-26") (rev "ISOLATED REVIEW ONLY") '
              '(comment 1 "not production; do not power until listed gates close"))')
    libblock = '(lib_symbols ' + ''.join(kn.sx.dumps(x) for x in w.libs.values()) + ')'
    SCH.write_text(header + ' ' + libblock + '\n' + '\n'.join(w.objects) +
                   ' (embedded_fonts no))\n', encoding='utf8')
    SYMBOL_LIB.write_text('(kicad_symbol_lib (version 20231120) '
                          '(generator "kicad_symbol_editor") ' + kn.sx.dumps(u) + ')\n', encoding='utf8')
    PANEL_LIB.write_text('(kicad_symbol_lib (version 20231120) '
                         '(generator "kicad_symbol_editor") ' + kn.sx.dumps(j) + ')\n', encoding='utf8')
    (P/'Review_Boundary.kicad_sym').write_text('(kicad_symbol_lib (version 20231120) '
                         '(generator "kicad_symbol_editor") ' + kn.sx.dumps(b) + ')\n', encoding='utf8')
    (P/'sym-lib-table').write_text(
        '(sym_lib_table '
        '(lib (name "TPS61169_Review") (type "KiCad") (uri "${KIPRJMOD}/TPS61169_Review.kicad_sym") (options "") (descr "TI TPS61169 pinout from TI SNVSA40B Rev B")) '
        '(lib (name "HOTHMI_7C20_Review") (type "KiCad") (uri "${KIPRJMOD}/HOTHMI_7C20_Review.kicad_sym") (options "") (descr "HOTHMI 7C20 V3-1 panel connector pin names from manufacturer drawing")) '
        '(lib (name "Review_Boundary") (type "KiCad") (uri "${KIPRJMOD}/Review_Boundary.kicad_sym") (options "") (descr "Nonphysical interface boundary for isolated review")))\n',
        encoding='utf8')
    project = json.loads((ROOT/'hardware/popcalc.kicad_pro').read_text(encoding='utf8'))
    project['erc']['erc_exclusions'] = []
    PROJECT.write_text(json.dumps(project, indent=2), encoding='utf8')
    (P/'fp-lib-table').write_text('(fp_lib_table (version 7))\n', encoding='utf8')

    strict = E/'expanded-project'
    strict.mkdir(exist_ok=True)
    for path in (SCH, SYMBOL_LIB, PANEL_LIB, P/'Review_Boundary.kicad_sym', P/'sym-lib-table', P/'fp-lib-table'):
        shutil.copy2(path, strict/path.name)
    strict_project = copy.deepcopy(project)
    for rule in ('single_global_label','four_way_junction','simulation_model_issue','footprint_filter'):
        strict_project['erc']['rule_severities'][rule] = 'warning'
    (strict/PROJECT.name).write_text(json.dumps(strict_project, indent=2), encoding='utf8')

    commands = [
        ('netlist', ['sch','export','netlist','-o',E/'review.net',SCH]),
        ('erc', ['sch','erc','--format','json','-o',E/'erc.json',SCH]),
        ('erc-expanded', ['sch','erc','--severity-all','--format','json','-o',E/'erc-expanded.json',strict/SCH.name]),
        ('svg', ['sch','export','svg','-o',E/'svg',SCH]),
    ]
    receipts=[]
    for name,args in commands:
        r=subprocess.run([str(K/'kicad-cli.exe'),*map(str,args)],cwd=P,capture_output=True,text=True,encoding='utf8',errors='replace')
        (E/f'{name}.log').write_text(r.stdout+r.stderr,encoding='utf8')
        receipts.append({'name':name,'returncode':r.returncode,'command':[str(K/'kicad-cli.exe'),*map(str,args)]})
        assert r.returncode==0,(name,r.stdout,r.stderr)
    (E/'commands.json').write_text(json.dumps(receipts,indent=2)+'\n',encoding='utf8')

    tree=kn.sx.loads((E/'review.net').read_text(encoding='utf8'))
    net_names={}
    for net in kn.children(kn.one(tree,'nets'),'net'):
        name=str(kn.one(net,'name')[1])
        for node in kn.children(net,'node'):
            net_names[(str(kn.one(node,'ref')[1]),str(kn.one(node,'pin')[1]))]=name
    with (P/'pin-net.csv').open(newline='',encoding='utf8') as f:
        expected={(row['reference'],row['pin']):'/'+row['net'] for row in csv.DictReader(f)}
    assert all(net_names.get(k)==v for k,v in expected.items()), {'expected':expected,'actual':net_names}
    # Validate that each of the 18 intentionally unused panel contacts is a
    # native no-connect marker rather than an accidental open ERC pin.
    nc_nodes={}
    for net in kn.children(kn.one(tree,'nets'),'net'):
        netname=str(kn.one(net,'name')[1])
        for node in kn.children(net,'node'):
            key=(str(kn.one(node,'ref')[1]),str(kn.one(node,'pin')[1]))
            if key[0]=='J701' and key[1] in {str(n) for n in range(1,19)}:
                nc_nodes[key]=(netname,str(kn.one(node,'pintype')[1]))
    assert len(nc_nodes)==18 and all(name.startswith('unconnected-(J701-') and ptype=='passive+no_connect'
                                     for name,ptype in nc_nodes.values()),nc_nodes
    refs={str(kn.one(c,'ref')[1]):c for c in kn.children(kn.one(tree,'components'),'comp')}
    assert {r for r in refs if not r.startswith('#')}=={'U701','L701','D701','C701','C702','R701','R702','J701'}
    for ref,mpn,fp in [
        ('U701','TPS61169DCKR','Package_TO_SOT_SMD:SOT-353_SC-70-5'),
        ('L701','LPS4018-103MRC','Inductor_SMD:L_Coilcraft_LPS4018'),
        ('D701','RBR3MM60BTFTR','Diode_SMD:D_SOD-123F'),
        ('C701','GMC10X7R475K10NT','Capacitor_SMD:C_0603_1608Metric'),
        ('C702','MAASH31LSB7105KTCA01','Capacitor_SMD:C_1206_3216Metric'),
        ('R701','CRCW06032R80FKEA','Resistor_SMD:R_0603_1608Metric'),
        ('R702','RC0603FR-07100KL','Resistor_SMD:R_0603_1608Metric')]:
        props={str(kn.one(p,'name')[1]):str(kn.one(p,'value')[1]) for p in kn.children(refs[ref],'property')}
        assert props.get('MPN')==mpn and str(kn.one(refs[ref],'footprint')[1])==fp,(ref,props)

    erc=json.loads((E/'erc.json').read_text(encoding='utf8'))
    expanded=json.loads((E/'erc-expanded.json').read_text(encoding='utf8'))
    violations=[v for sheet in erc['sheets'] for v in sheet['violations']]
    violations_expanded=[v for sheet in expanded['sheets'] for v in sheet['violations']]
    result={
        'status':'NATIVE REVIEW SCHEMATIC EXPORTED; CONNECTIVITY AND ERC RECORDED; NOT PRODUCTION',
        'schematic':str(SCH.relative_to(ROOT)).replace('\\','/'),
        'schematic_sha256':sha(SCH),'native_netlist_sha256':sha(E/'review.net'),
        'native_pin_net_assertions':len(expected),'pin_net_passed':True,
        'unconnected_panel_contacts_marked_no_connect':len(nc_nodes),
        'component_mpn_footprint_pairs_checked':7,
        'default_erc_violation_count':len(violations),
        'default_erc_violations':violations,
        'expanded_erc_violation_count':len(violations_expanded),
        'expanded_erc_violations':violations_expanded,
        'production_modified':False,'pcb_modified':False,'physical_tested':False,
        'remaining_gates':['HOTHMI continuous current and low-temperature feedback/current confirmation','SYS_RAW 2.85-4.4V guarantee measured at U701 under battery/load/transient conditions','inductor saturation and diode repetitive peak/thermal validation','SW overshoot with 39V maximum OVP versus 40V absolute maximum; open/short/startup/partial-power/off-leakage bring-up','mechanical/connector review']}
    (E/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    build()
