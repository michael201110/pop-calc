"""Isolated panel-reset circuit and manufacturer-bound display closure checks.

Never edits a production schematic, BOM, library, PCB, or Fusion document.
The candidate circuit is not approval to populate it or to connect the panel.
"""
from pathlib import Path
from decimal import Decimal as D
import argparse
import csv
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'hardware/rev1/proposals/display-closure'
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin'
OUT = Path('D:/popcalc-offload/display-closure-20261026')
CONNECTOR = 'Hirose_FH12-20S-0.5SH_1x20-1MP_P0.50mm_Horizontal'
RESET_LAND = 'TI_DBV0005A_REVIEW'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def bounds_checks():
    """Boundary screens deliberately reject incomplete panel release evidence."""
    # Targeted 7C20 V3-1 tail drawing, physical page 6: 0.30 +/- 0.05 mm.
    panel_tail = (D('.25'), D('.35'))
    hirose_accepts = (D('.25'), D('.35'))
    full_tail_fit = (panel_tail[0] >= hirose_accepts[0]
                     and panel_tail[1] <= hirose_accepts[1])
    assert full_tail_fit
    assert D('.30') >= hirose_accepts[0] and D('.30') <= hirose_accepts[1]
    led_i = D('.2') / D('2.61')
    ideal_logic_ldo_current = (D('12') + D('.2')) * led_i / D('3.1')
    assert ideal_logic_ldo_current > D('.300')
    ldo_no_load_low = D('3.1') * D('.97')
    after_separate_load_change_screen = ldo_no_load_low - D('.040')
    assert after_separate_load_change_screen < D('3.0')
    # Not a prediction: independent table limits cannot prove the rail window.
    existing_rail_upper_screen = D('3.5055')
    assert existing_rail_upper_screen > D('3.3')
    return {
        'tail_compatibility': {
            'HOTHMI_7C20_V3_1_drawing_mm': list(map(str, panel_tail)),
            'FH12_spec_ELC4_150229_51_p1_mm': list(map(str, hirose_accepts)),
            'nominal_fits': True, 'full_tolerance_fits': full_tail_fit,
            'interpretation': 'Drawing interval is contained in Hirose stated acceptance interval; exact FPC construction and physical mating still unverified',
            'release': 'NEEDS EXACT MATE/CONTACT-FACE REVIEW AND SUPPLIER ACCEPTANCE'},
        'power_screens': {
            'LED_nominal_setpoint_A': str(led_i),
            'minimum_ideal_backlight_3V1_current_A': str(ideal_logic_ldo_current),
            'backlight_from_300mA_logic_LDO': 'REJECTED',
            '3V1_LDO_full_temperature_initial_low_V': str(ldo_no_load_low),
            'separate_40mV_load_variation_screen_low_V': str(after_separate_load_change_screen),
            'interpretation': 'Conservative table-bound screen, not an expected measured output',
            'existing_3V3_upper_screen_V': str(existing_rail_upper_screen),
            'direct_VCI_from_existing_3V3': 'NOT JUSTIFIED',
            'max_panel_current_A': None, 'logic_rail_release': 'BLOCKED'},
        'reset_screen': reset_calculations()}


def reset_calculations():
    """Corner screens for the isolated discrete sink review, not a qualification."""
    rp_min, rp_max = D('9900'), D('10100')
    rs_min, rs_max = D('356.4'), D('363.6')
    c_min, c_max = D('90e-9'), D('110e-9')
    vmin, vmax = D('1.65'), D('3.3')
    # RC recovery is set by production R93/C54 when Q901 turns off.
    tau_min, tau_max = rp_min*c_min, rp_max*c_max
    t70_min = tau_min * D('1.2039728043259361')  # -ln(1 - 0.70)
    t70_max = tau_max * D('1.2039728043259361')
    # R903 limits the capacitor discharge pulse through Q901.
    iedge_minrail = vmin/rs_min
    iedge_maxrail = vmax/rs_min
    max_collector_current = iedge_maxrail + vmax/rp_min
    assert max_collector_current < D('.010')
    # Diodes MMBT3904 VCE(sat) max 0.2V at IC=10mA, IB=1mA.
    # Use that specified point and the worst R93/R903 corners for the DC low.
    vce_sat_max = D('.2')
    vreset_screen = (vmin*rs_max + vce_sat_max*rp_min)/(rs_max+rp_min)
    vil_max = D('.3')*vmin
    tau_fall_screen = (rs_max*rp_max/(rs_max+rp_max))*c_max
    low_ratio_screen = vreset_screen/vmin
    t_to_vil_screen = tau_fall_screen*((D('1')-low_ratio_screen)/(D('.3')-low_ratio_screen)).ln()
    # Q901 base bias is 620R from IOVCC. Bound its current using a conservative
    # 0.85V base-emitter saturation drop at the 10mA/1mA datasheet test point.
    base_current_min = (vmin-D('.85'))/D('626.2')
    assert base_current_min >= D('.001')
    # Screen total IOVCC load while reset is asserted with VBE conservatively set to 0V.
    max_base_current = vmax/D('613.8')
    max_rail_sink_current = vmax/(rp_min+rs_min)
    max_panel_reset_load = max_base_current + max_rail_sink_current
    # ESP32-P4 datasheet v0.7 Table 5-4 lists VOH >= 0.8*VDD, but the
    # specified condition is high impedance at 25 C. This is a nominal
    # unloaded screen only; it is not a guaranteed loaded GPIO corner.
    gpio_rail_nominal = D('3.3')
    gpio_voh_unloaded_screen = D('.8') * gpio_rail_nominal
    gate_pulldown_load_at_3v3 = gpio_rail_nominal / D('9900')
    gate_leakage_max = D('5e-6')  # DMN3200U IGSS maximum, datasheet test condition
    gate_voltage_loss_leakage_screen = gate_leakage_max * D('10100')
    min_bank_rail_for_unloaded_voh = D('1.5') / D('.8')
    return {
        'candidate': 'Q901 Diodes MMBT3904-7-F NPN sink; Q902 Diodes DMN3200U-7 NMOS inhibits Q901 from host GPIO',
        'host_control': 'GPIO32 LOW or high impedance asserts reset; GPIO32 HIGH turns Q902 on and releases reset through production R93',
        'host_gate_pulldown_ohms': 10000,
        'panel_side_Q901_base_bias_ohms': 620,
        'panel_side_Q901_base_bias_tolerance_fraction': '.01',
        'Q901_base_current_min_at_1p65V_A': str(base_current_min),
        'Q901_base_current_max_screen_at_3p3V_A': str(max_base_current),
        'total_panel_IOVCC_load_max_screen_A': str(max_panel_reset_load),
        'Q901_VCEsat_max_V': '.2 at IC=10mA, IB=1mA',
        'production_R93_ohms': 10000, 'production_R93_tolerance_fraction': '.01',
        'production_C54_F': '.0000001', 'production_C54_tolerance_fraction': '.10',
        'series_R903_ohms': 360, 'series_R903_tolerance_fraction': '.01',
        'IOVCC_range_V': [str(vmin), str(vmax)],
        'release_tau_bounds_s': [str(tau_min), str(tau_max)],
        'time_to_70pct_bounds_s': [str(t70_min), str(t70_max)],
        'initial_C54_edge_current_at_1p65V_A': str(iedge_minrail),
        'initial_C54_edge_current_at_3p3V_A': str(iedge_maxrail),
        'Q901_total_sink_current_conservative_sum_at_3p3V_A': str(max_collector_current),
        'low_state_worst_case_screen_V_at_1p65V': str(vreset_screen),
        'ST7701S_VIL_max_at_1p65V_V': str(vil_max),
        'low_state_margin_screen_V_at_1p65V': str(vil_max-vreset_screen),
        'low_edge_to_VIL_time_example_s': str(t_to_vil_screen),
        'low_state_basis': 'MMBT3904 VCE(sat) max 0.2V and VBE(sat) max 0.85V specified at IC=10mA, IB=1mA; R902 worst-case base current exceeds 1mA at 1.65V',
        'host_off_state': 'R901 holds Q902 gate low; Q901 is biased from panel IOVCC and asserts reset while that rail is present',
        'high_state': 'Q902 shunts Q901 base to ground; Q901 releases RESX and production R93 charges C54 with approximately R93*C54',
        'Q901_max_collector_current_A': '.2 continuous; conservative combined edge bound <.0096A',
        'Q902_gate_logic_min_V_for_RDS_contract': '1.5V; verify GPIO32 VOH under R901 load',
        'Q902_gate_drive_screen': {
            'ESP32_P4_VOH_datasheet_v0_7_unloaded_25C_fraction_of_bank_rail': '.8',
            'nominal_VDD_IO_4_V': str(gpio_rail_nominal),
            'nominal_unloaded_VOH_screen_V': str(gpio_voh_unloaded_screen),
            'DMN3200U_RDS_on_test_VGS_V': '1.5',
            'DMN3200U_RDS_on_max_ohm_at_test': '.2 at ID=0.67A, TA=25C short pulse',
            'nominal_unloaded_screen_margin_V': str(gpio_voh_unloaded_screen-D('1.5')),
            'minimum_bank_rail_for_unloaded_screen_V': str(min_bank_rail_for_unloaded_voh),
            'R901_tolerance_ohms': ['9900', '10100'],
            'R901_current_at_1p5V_A': str(D('1.5') / D('9900')),
            'R901_current_at_3p3V_A': str(gate_pulldown_load_at_3v3),
            'DMN3200U_IGSS_max_A_at_datasheet_test_condition': str(gate_leakage_max),
            'DMN3200U_IGSS_condition': 'VGS=+/-8V, VDS=0V, TA=25C',
            'gate_voltage_loss_screen_from_IGSS_and_R901_max_V': str(gate_voltage_loss_leakage_screen),
            'DMN3200U_IDSS_max_A_at_datasheet_test_condition': '1e-6 at VDS=30V, VGS=0V',
            'qualification': 'NOT GUARANTEED: P4 VOH is specified high-impedance at 25C, not at this load or temperature corners; measure GPIO32 VOH with R901 and actual module rail. DMN3200U RDS(on) is specified at VGS=1.5V, ID=0.67A, TA=25C short pulse; actual Q902 drain current is only a few mA. IGSS-to-voltage conversion is a screening estimate at the stated datasheet condition; partial-power behavior is unqualified.'},
        'panel_rail_below_1p65V': 'device behavior and reset threshold are not qualified; no brownout guarantee',
        'MCU_leakage_included': False,
        'GPIO_3V3_to_panel_IOVCC_direct_connection': False,
        'hardware_reset_timing_or_power_sequencing_qualified': False}


def native():
    import pcbnew as pcb
    lib = K.parent / 'share/kicad/footprints/Connector_FFC-FPC.pretty'
    fp = pcb.FootprintLoad(str(lib), CONNECTOR)
    assert fp
    pads = list(fp.Pads())
    signals = {p.GetNumber(): p for p in pads if p.GetNumber() != 'MP'}
    assert set(signals) == {str(i) for i in range(1, 21)}
    mp = [p for p in pads if p.GetNumber() == 'MP']
    assert len(mp) == 2
    rows = {}
    for p in pads:
        key = p.GetNumber()
        record = {'position_mm': [pcb.ToMM(p.GetPosition().x), pcb.ToMM(p.GetPosition().y)],
                  'size_mm': [pcb.ToMM(p.GetSize().x), pcb.ToMM(p.GetSize().y)]}
        rows.setdefault(key, []).append(record)
    for i in range(1, 21):
        assert rows[str(i)][0]['size_mm'] == [.3, 1.3]
        assert abs(rows[str(i)][0]['position_mm'][0] - (-4.75 + .5 * (i - 1))) < 1e-6
    sot23_lib = K.parent / 'share/kicad/footprints/Package_TO_SOT_SMD.pretty'
    sot23 = pcb.FootprintLoad(str(sot23_lib), 'SOT-23')
    assert sot23
    sot23_pads = {p.GetNumber(): p for p in sot23.Pads()}
    assert set(sot23_pads) == {'1', '2', '3'}
    # EDC3-150229-11 p5, 20-contact row: F=11.5 inner gap, G=15.1
    # outer span. Thus each mechanical land width=(G-F)/2=1.8,
    # and centres are +/- (F+G)/4=6.65; neither is a 1.5mm pad.
    for record in rows['MP']:
        assert record['size_mm'] == [1.8, 2.2]
        assert abs(abs(record['position_mm'][0]) - 6.65) < 1e-6
    (OUT / 'native-lands.json').write_text(json.dumps({
        'FH12_signals': 20, 'FH12_mechanical_lands': 2,
        'manufacturer_copper_dimensions_checked': True,
        'FH12_pad_records': rows,
        'selected_transistor_footprint': 'Package_TO_SOT_SMD:SOT-23',
        'selected_transistor_footprint_pad_numbers': sorted(sot23_pads),
        'Q901_MMBT3904_package_map': {'1':'B','2':'E','3':'C'},
        'Q902_DMN3200U_package_map': {'1':'G','2':'S','3':'D'},
        'PCB_created_or_modified': False}, indent=2) + '\n')


def main():
    from kicad_native import Sheet, sx, children, one
    P.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    # These two inputs are owned by the parent; retain an exact read-only guard.
    protected = [ROOT / 'hardware/popcalc.kicad_pcb',
                 ROOT / 'hardware/schematics/display.kicad_sch']
    before = {str(p): sha(p) for p in protected}
    land = P / 'DisplayClosure.pretty'
    land.mkdir(exist_ok=True)
    original_land = ROOT / 'hardware/rev1/proposals/phase27-motor-logic/MotorLogicReview.pretty' / (RESET_LAND + '.kicad_mod')
    (land / original_land.name).write_bytes(original_land.read_bytes())
    (P / 'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "DisplayClosure") (type "KiCad") (uri "${KIPRJMOD}/DisplayClosure.pretty") (options "") (descr "Isolated unapproved reset review")))\n')
    w = Sheet('display-closure-reset-review', 'ISOLATED DISPLAY RESET CANDIDATE - NOT PRODUCTION', 1)
    # Q901 is the panel-side NPN sink. Q902 pulls its base low to release reset.
    w.component('Transistor_BJT:Q_NPN_BEC', 'Q901', 'MMBT3904-7-F PANEL RESET SINK',
                175.26, 76.2,
                {'1': 'Q901_BASE', '2': 'GND', '3': 'Q901_COLLECTOR'},
                footprint='Package_TO_SOT_SMD:SOT-23', mpn='MMBT3904-7-F',
                refpos=(137.16, 53.34))
    w.component('Transistor_FET:Q_NMOS_GSD', 'Q902', 'DMN3200U-7 HOST INHIBIT',
                101.6, 76.2,
                {'1': 'MCU_LCD_RESET_N', '2': 'GND', '3': 'Q901_BASE'},
                footprint='Package_TO_SOT_SMD:SOT-23', mpn='DMN3200U-7',
                refpos=(68.58, 53.34))
    w.component('Device:R', 'R901', '10k 1% HOST GATE PULLDOWN', 86.36, 121.92,
                {'1': 'MCU_LCD_RESET_N', '2': 'GND'}, footprint='Resistor_SMD:R_0603_1608Metric',
                mpn='RC0603FR-0710KL', refpos=(58.42, 101.6))
    w.component('Device:R', 'R902', '620R 1% Q901 BASE BIAS', 152.4, 121.92,
                {'1': 'PANEL_IOVCC_3V1_REVIEW', '2': 'Q901_BASE'},
                footprint='Resistor_SMD:R_0603_1608Metric', mpn='RC0603FR-07620RL',
                refpos=(124.46, 101.6))
    w.component('Device:R', 'R903', '360R 1% RC0603FR-07360RL REVIEW', 218.44, 76.2,
                {'1': 'Q901_COLLECTOR', '2': 'PANEL_RESET_N'},
                footprint='Resistor_SMD:R_0603_1608Metric',
                mpn='RC0603FR-07360RL', refpos=(185.42, 53.34))
    w.component('Device:R', 'R93', '10k 1% RC0603FR-0710KL PRODUCTION MATCH', 238.76, 121.92,
                {'1': 'PANEL_IOVCC_3V1_REVIEW', '2': 'PANEL_RESET_N'},
                footprint='Resistor_SMD:R_0603_1608Metric',
                mpn='RC0603FR-0710KL', refpos=(208.28, 101.6))
    w.component('Device:C', 'C54', '100nF CC0603KRX7R9BB104 PRODUCTION MATCH', 299.72, 121.92,
                {'1': 'PANEL_RESET_N', '2': 'GND'},
                footprint='Capacitor_SMD:C_0603_1608Metric',
                mpn='CC0603KRX7R9BB104', refpos=(261.62, 101.6))
    w.component('Connector_Generic:Conn_01x04', 'X901', 'NONPHYSICAL MODULE / PANEL BOUNDARY',
                322.58, 76.2,
                {'1': 'MCU_LCD_RESET_N', '2': 'PANEL_RESET_N',
                 '3': 'PANEL_IOVCC_3V1_REVIEW', '4': 'GND'},
                footprint='', refpos=(261.62, 50.8))
    for i, obj in enumerate(w.objects):
        if '(reference "X901"' in obj:
            w.objects[i] = obj.replace('(in_bom yes)', '(in_bom no)').replace('(on_board yes)', '(on_board no)')
    for i, net in enumerate(['GND', 'PANEL_IOVCC_3V1_REVIEW']):
        w.component('power:PWR_FLAG', f'#FLG90{i}', 'PWR_FLAG', 86.36 + 76.2 * i, 160.02,
                    {'1': net}, footprint='')
    w.text('REVIEW ONLY. GPIO32 LOW or high impedance asserts reset; GPIO32 HIGH releases it. Q901 is biased from panel IOVCC; Q902 isolates host logic to Q901 base.\nR93 and C54 match production 10k pull-up and 100nF reset capacitor. R903=360R limits the capacitor edge; R902=620R biases Q901 from panel IOVCC.\nR901 holds Q902 gate low while GPIO32 is high impedance, so reset defaults asserted whenever IOVCC is present. Q902 on shunts Q901 base; R93 then charges C54.\nThe boundary is NOT a populated connector. No direct MCU-to-panel copper. No production schematic/library/PCB edits.',25.4,185.42,1.05)
    w.text('Q901 Diodes MMBT3904-7-F: VCE(sat) <=0.2V and VBE(sat) <=0.85V at IC=10mA, IB=1mA; worst-case R902 base-current screen exceeds 1mA at IOVCC=1.65V. Q902 Diodes DMN3200U-7: RDS(on) <=200mOhm at VGS=1.5V, ID=0.67A, TA=25C (short pulse). P4 datasheet v0.7 VOH >=0.8*VDD is specified high-impedance at 25C; at nominal 3.3V this is an unloaded 2.64V screen, 1.14V above the MOSFET test voltage. R901=10k draws 0.15mA at 1.5V (0.33mA at 3.3V): loaded GPIO32 VOH is still NOT guaranteed; measure at actual rail and temperature. DMN3200U IGSS is up to 5uA at +/-8V, VDS=0; across R901 max this is a 50.5mV leakage-only screen, not a partial-power guarantee.\nST7701S logic thresholds: VIL<=0.3*IOVCC, VIH>=0.7*IOVCC. At 1.65V, limits are 0.495V / 1.155V. Calculated reset-low screen is below 0.26V at 1.65V; R903/C54 discharge reaches VIL in <0.07ms.\nR903 plus R93 give a conservative summed Q901 edge-current bound below 9.6mA at 3.3V. R93*C54 recovery reaches 70% in up to 1.337ms. Use >=3ms first HIGH, >=10.2ms LOW, >=122ms final HIGH from GPIO edges as timing screens.\nReset waveforms, device leakage in the actual topology, partial-power states and exact panel limits are not qualified. Physical tests remain open.',25.4,223.52,1.05)
    sch = P / 'display-reset-review.kicad_sch'
    header = f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{w.id}") (paper "A3") (title_block (title "Display reset domain isolation - unapproved review") (date "2026-10-26") (rev "REVIEW ONLY"))'
    sch.write_text(header + ' (lib_symbols ' + ''.join(sx.dumps(x) for x in w.libs.values()) + ')\n' + '\n'.join(w.objects) + ' (embedded_fonts no))\n', encoding='utf8')
    project = json.loads((ROOT / 'hardware/popcalc.kicad_pro').read_text())
    project['erc']['erc_exclusions'] = []
    (P / 'display-reset-review.kicad_pro').write_text(json.dumps(project, indent=2) + '\n')
    commands = []
    def run(name, args):
        r = subprocess.run(list(map(str,args)), cwd=ROOT, capture_output=True, text=True, encoding='utf8', errors='replace')
        (OUT / (name + '.log')).write_text(r.stdout + r.stderr, encoding='utf8')
        commands.append({'name': name, 'command': list(map(str,args)), 'returncode': r.returncode})
        (OUT / 'commands.json').write_text(json.dumps(commands,indent=2) + '\n')
        assert r.returncode == 0, (name,r.stdout,r.stderr)
    cli = K / 'kicad-cli.exe'
    run('netlist', [cli,'sch','export','netlist','-o',OUT/'review.net',sch])
    run('ERC', [cli,'sch','erc','--format','json','-o',OUT/'erc.json',sch])
    run('SVG', [cli,'sch','export','svg','-o',OUT/'svg',sch])
    run('native', [K/'python.exe',Path(__file__),'--native'])
    tree = sx.loads((OUT/'review.net').read_text())
    memberships = {(one(n,'ref')[1],str(one(n,'pin')[1])):one(net,'name')[1]
                   for net in one(tree,'nets')[1:] for n in children(net,'node')}
    assert memberships['Q901','1'] == '/Q901_BASE'
    assert memberships['Q901','2'] == '/GND'
    assert memberships['Q901','3'] == '/Q901_COLLECTOR'
    assert memberships['Q902','1'] == '/MCU_LCD_RESET_N'
    assert memberships['Q902','2'] == '/GND'
    assert memberships['Q902','3'] == '/Q901_BASE'
    assert memberships['R901','1'] == memberships['Q902','1']
    assert memberships['R902','2'] == memberships['Q901','1']
    assert memberships['R902','1'] == '/PANEL_IOVCC_3V1_REVIEW'
    assert memberships['R903','1'] == memberships['Q901','3']
    assert memberships['R903','2'] == memberships['R93','2'] == memberships['C54','1']
    assert memberships['R93','1'] == '/PANEL_IOVCC_3V1_REVIEW'
    assert memberships['C54','2'] == '/GND'
    assert memberships['R901','2'] == memberships['C54','2'] == memberships['Q901','2'] == memberships['Q902','2'] == '/GND'
    erc = json.loads((OUT/'erc.json').read_text())
    violations = [v for sheet in erc['sheets'] for v in sheet['violations']]
    assert not violations, violations
    result = bounds_checks()
    result.update({'status':'RESET CANDIDATE CONNECTIVITY VERIFIED; COMPLETE DISPLAY RELEASE BLOCKED',
                   'isolated_ERC_errors':0,'isolated_ERC_warnings':0,
                   'reset_semiconductor_pin_contracts':6,
                   'production_display_and_PCB_unchanged': before == {str(p):sha(p) for p in protected},
                   'charging_enabled':False,'physical_tests':False})
    assert result['production_display_and_PCB_unchanged']
    with (P/'reset-pin-net-review.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f);writer.writerow(['reference','terminal','exported_net'])
        writer.writerows((r,p,n) for (r,p),n in sorted(memberships.items()) if not r.startswith('#'))
    (OUT/'result.json').write_text(json.dumps(result,indent=2) + '\n')
    import pymupdf
    svg = next((OUT/'svg').glob('*.svg'))
    doc=pymupdf.open(svg);doc[0].get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(str(OUT/'review-render.png'));doc.close()
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    if '--native' in sys.argv:
        native()
    else:
        main()
