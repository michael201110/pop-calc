"""Phase 27 continuation: complete prototype endpoints on four production sheets.

Adds, as an ENGINEERING DRAFT only (not production-qualified):

- display.kicad_sch : J50 FH12-20S display FPC, MIC5504-3.1YMT / TPS61165
  backlight chain, ferrite, sense resistor, bypasses and test points.
- camera.kicad_sch  : J55 FH12-15S camera FPC, camera position/aux harnesses,
  side-power and endpoint harnesses, SN74AVC4T774PW + STSPIN220 + SN74LVC1G17DBV
  motor chain, sense/current/time-off/fault/limit passives, motor rail filter.
- exam.kicad_sch    : J58 exam-sense harness, series/pull-up/filter network.
- processor.kicad_sch: U1 RF pad 2 network (0R series + DNP shunt pads + U.FL),
  U1 pads 66/67-72/76 global-label stubs, and removal of the superseded NC
  markers on those pads.

The script never routes, places or synchronizes the PCB. It defaults to a staged
review copy and validates its netlist/ERC. Production promotion is disabled:
unverified camera, display and motor interfaces must not be adopted merely
because the review schematic passes ERC. Unused storage I2C hierarchy branches
and the processor-local RF port are removed in the review copy only.

Subsheet pinout caveats are recorded in the schematic notes and in
hardware/validation/phase27-integration/display-stepper/result.json.
"""
from pathlib import Path
import json
import os
import math
import shutil
import subprocess
import sys

import sexpdata as sx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase27_sch_common import (H, ROOT, settings, sha, uuid_for, tag, one, kids,
                                load, save, std_symbol, legacy_symbol_from,
                                wire, label, global_label, no_connect,
                                symbol_instance, erc_summary, parse_netlist)

ROOT_PROJ_UUID = 'bbab4028-6164-514e-b3df-68ecb5e535bb'
SHEET_UUIDS = {
    'display': 'd687b0a1-d3c2-59f4-9f86-dff3fb21bdd4',
    'camera': 'c542814a-74ff-5cc4-8ce7-f0b7d57c9d97',
    'exam': 'dbc8cf76-cdf6-5cc1-8023-3c2905401339',
    'processor': '0cfd365c-09cb-505b-a6b8-1d53aa1b5eb0',
}
TARGET_SCHEMATICS = ['display', 'camera', 'exam', 'processor']
SYM_LIB_REL = 'hardware/libraries/symbols/popcalc.kicad_sym'
FP_REL = 'hardware/libraries/footprints/popcalc.pretty/L_Bourns_SRN5040TA.kicad_mod'
FP_SRC = H / 'rev1/proposals/phase27-backlight-land/Phase27BacklightReview.pretty/L_Bourns_SRN5040TA_Review.kicad_mod'
MIC_SRC = H / 'rev1/proposals/phase27-display-logic/display-logic-review.kicad_sym'
MOTOR_SRC = H / 'rev1/proposals/phase27-motor-logic/motor-logic-review.kicad_sym'
V = Path(os.environ.get('POP_CALC_ENDPOINT_EVIDENCE',
                       str(H / 'validation/phase27-integration/display-stepper')))
TMP = Path(os.environ.get('POP_CALC_ENDPOINT_WORK',
                         r'C:\Users\michael\AppData\Local\Temp\opencode\popcalc-complete'))
STAGE = TMP / 'stage-display-stepper'

FP_FH20 = 'Connector_FFC-FPC:Hirose_FH12-20S-0.5SH_1x20-1MP_P0.50mm_Horizontal'
FP_FH15 = 'Connector_FFC-FPC:Hirose_FH12-15S-0.5SH_1x15-1MP_P0.50mm_Horizontal'
FP_SH02 = 'Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal'
FP_SH03 = 'Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal'
FP_SH04 = 'Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal'
FP_R = 'Resistor_SMD:R_0603_1608Metric'
FP_C = 'Capacitor_SMD:C_0603_1608Metric'
FP_C1206 = 'Capacitor_SMD:C_1206_3216Metric'
FP_L0603 = 'Inductor_SMD:L_0603_1608Metric'
FP_FUSE = 'Fuse:Fuse_1206_3216Metric'
FP_TP = 'TestPoint:TestPoint_Pad_D1.0mm'
FP_UFL = 'Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical'
FP_MIC = 'Package_DFN_QFN:UDFN-4-1EP_1x1mm_P0.65mm_EP0.48x0.48mm'
FP_AVC = 'Package_SO:TSSOP-16_4.4x5mm_P0.65mm'
FP_SCHMITT = 'Package_TO_SOT_SMD:SOT-23-5'
FP_STSPIN = 'Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.8x1.8mm'
FP_TPS = 'Package_TO_SOT_SMD:SOT-23-6'

# Nets that leave the sheet and therefore need global labels on every stub.
# +3V1_DISP is a power net created by the custom power symbol at U7.VOUT.
GLOBAL_NETS = {
    'VO4_1V8', 'MOTOR_STEP_1V8', 'MOTOR_DIR_1V8', 'MOTOR_STBY_1V8',
    'MOTOR_FAULT_1V8', 'MOTOR_LIMIT_RETRACTED_N', 'MOTOR_LIMIT_DEPLOYED_N',
    'SIDE_POWER_REQUEST_N', '+3V1_DISP',
}


# --------------------------------------------------------------------------
# generic geometry / object builders
# --------------------------------------------------------------------------
def round4(v):
    return round(float(v), 4)


def sheet_pin_map(tree, lib_id):
    libs = one(tree, 'lib_symbols')
    sym = next((s for s in kids(libs, 'symbol') if str(s[1]) == lib_id), None)
    assert sym is not None, ('embedded symbol missing: ' + lib_id)
    out = {}
    for sub in kids(sym, 'symbol'):
        for pin in kids(sub, 'pin'):
            at = one(pin, 'at')
            num = str(one(pin, 'number')[1])
            if at is None:
                continue
            out[num] = (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0)
    return out


def conn_point(pinmap, at, angle, num):
    px, py, pang = pinmap[num]
    x, y = at
    a = int(round(angle)) % 360
    if a == 0:
        p = (x + px, y - py)
    elif a == 90:
        p = (x - py, y - px)
    elif a == 180:
        p = (x - px, y + py)
    elif a == 270:
        p = (x + py, y + px)
    else:
        raise AssertionError('unsupported rotation ' + str(angle))
    return (round4(p[0]), round4(p[1])), int(round(pang)) % 360


def outward_vector(pin_angle, angle):
    """Sheet-space outward unit vector from the pin connection point."""
    ox, oy = {0: (-1.0, 0.0), 90: (0.0, -1.0),
              180: (1.0, 0.0), 270: (0.0, 1.0)}[pin_angle]
    a = int(round(angle)) % 360
    if a == 0:
        return (ox, -oy)
    if a == 90:
        return (-oy, -ox)
    if a == 180:
        return (-ox, oy)
    return (oy, ox)


def label_angle(v):
    if v[0] > 0.5:
        return 0, 'left'
    if v[0] < -0.5:
        return 180, 'right'
    if v[1] > 0.5:
        return 270, 'right'
    return 90, 'left'


def note_text(body, at, uid):
    esc = body.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    return sx.loads(f'(text "{esc}" (exclude_from_sim no) (at {at[0]} {at[1]} 0) '
                    f'(effects (font (size 1.05 1.05)) (justify left top)) '
                    f'(uuid "{uuid_for(uid)}"))')


def power_instance(lib_id, ref, value, at, uid, inst_path):
    p = [
        ('Reference', ref, (at[0] - 3.81, at[1] - 10.16), True),
        ('Value', value, (at[0] - 3.81, at[1] - 8.46), False),
        ('Footprint', '', (at[0], at[1]), True),
        ('Datasheet', '', (at[0], at[1]), True),
        ('Description', '', (at[0], at[1]), True),
    ]
    fmt = []
    for name, val, coord, hide in p:
        h = ' (hide yes)' if hide else ''
        fmt.append(f'(property "{name}" "{val}" (at {coord[0]} {coord[1]} 0)'
                   f' (show_name no) (do_not_autoplace no)'
                   f' (effects (font (size 1 1)){h}))')
    body = (f'(symbol (lib_id "{lib_id}") (at {at[0]} {at[1]} 0) (unit 1) (body_style 1) '
            f'(exclude_from_sim no) (in_bom yes) (on_board yes) (in_pos_files yes) (dnp no) '
            f'(uuid "{uuid_for(uid)}") ' + ' '.join(fmt) + ' '
            f'(pin "1" (uuid "{uuid_for(uid + "/pin")}")) '
            f'(instances (project "popcalc" (path "{inst_path}" '
            f'(reference "{ref}") (unit 1)))))')
    return sx.loads(body)


def place_fields(sym, x, top, ref_dy=-6.35, val_dy=-4.57):
    """Place Reference/Value immediately above the symbol's topmost pin."""
    for prop in kids(sym, 'property'):
        name = str(prop[1])
        at = one(prop, 'at')
        if name == 'Reference':
            at[1], at[2] = x, top + ref_dy
        elif name == 'Value':
            at[1], at[2] = x, top + val_dy


def move_fields(sym, x, ref_y, val_y):
    for prop in kids(sym, 'property'):
        name = str(prop[1])
        at = one(prop, 'at')
        if name == 'Reference':
            at[1], at[2] = x, ref_y
            at[3] = one(sym, 'at')[3]
        elif name == 'Value':
            at[1], at[2] = x, val_y
            at[3] = one(sym, 'at')[3]


class Builder:
    def __init__(self, name, path, inst_uuid):
        self.name = name
        self.path = path
        self.tree = load(path)
        self.inst_path = f'/{ROOT_PROJ_UUID}/{inst_uuid}'
        self.objs = []
        self._pins = {}

    def uid(self, key):
        return uuid_for('endpoint/' + self.name + '/' + key)

    def pinmap(self, lib):
        if lib not in self._pins:
            self._pins[lib] = sheet_pin_map(self.tree, lib)
        return self._pins[lib]

    def add(self, lib, ref, value, fp, at, pins, angle=0, dnp=False,
            field_x=None):
        pm = self.pinmap(lib)
        assert set(pins) <= set(pm), (ref, sorted(set(pins) - set(pm)))
        sym = symbol_instance(lib, ref, value, fp, at, pins, self.uid('sym/' + ref),
                              dnp=dnp, angle=angle, inst_path=self.inst_path)
        ys = []
        for n in pins:
            p, _ = conn_point(pm, at, angle, n)
            ys.append(p[1])
        place_fields(sym, at[0] - 2.54 if field_x is None else field_x, min(ys))
        self.objs.append(sym)
        return sym

    def outward(self, lib, at, angle, num):
        p, pang = conn_point(self.pinmap(lib), at, angle, num)
        return p, outward_vector(pang, angle)

    def stub(self, lib, at, angle, num, net, key, length=5.08, kind=None):
        p, v = self.outward(lib, at, angle, num)
        end = (round4(p[0] + v[0] * length), round4(p[1] + v[1] * length))
        self.objs.append(wire(p, end, self.uid(key + '/w')))
        if kind is None:
            kind = 'global' if net in GLOBAL_NETS else 'label'
        if kind == 'label':
            a, j = label_angle(v)
            self.objs.append(label(net, end, a, j, self.uid(key + '/l')))
        elif kind == 'global':
            a, j = label_angle(v)
            self.objs.append(global_label(net, end, a, j, self.uid(key + '/g')))
        elif kind != 'none':
            raise AssertionError(kind)
        return end

    def nc(self, lib, at, angle, num, key):
        p, _ = conn_point(self.pinmap(lib), at, angle, num)
        self.objs.append(no_connect(p, self.uid(key)))

    def two(self, lib, ref, value, fp, at, net1, net2, angle=None,
            dnp=False, length=3.81, kind1=None, kind2=None):
        a = 0 if (angle is None and lib == 'Device:D_Schottky') else (90 if angle is None else angle)
        sym = self.add(lib, ref, value, fp, at, ['1', '2'], angle=a, dnp=dnp)
        # Compact field block above the horizontal two-terminal body.
        move_fields(sym, at[0], at[1] - 3.81, at[1] - 2.54)
        self.stub(lib, at, a, '1', net1, ref + '/1', length=length, kind=kind1)
        self.stub(lib, at, a, '2', net2, ref + '/2', length=length, kind=kind2)

    def connector(self, ref, lib, value, fp, at, nets, mp_net='GND',
                  field_x=None):
        pins = [str(i) for i in range(1, len(nets) + 1)] + ['MP']
        self.add(lib, ref, value, fp, at, pins, field_x=field_x)
        for i, net in enumerate(nets, 1):
            if net is None:
                self.nc(lib, at, 0, str(i), ref + '/nc' + str(i))
            else:
                self.stub(lib, at, 0, str(i), net, ref + '/p' + str(i))
        self.stub(lib, at, 0, 'MP', mp_net, ref + '/mp')

    def power(self, value, ref, at, key):
        library = 'popcalc:' if value == '+3V1_DISP' else 'power:'
        self.objs.append(power_instance(library + value, ref, value, at,
                                        self.uid(key), self.inst_path))

    def flag(self, ref, at, net, key):
        self.objs.append(power_instance('power:PWR_FLAG', ref, 'PWR_FLAG', at,
                                        self.uid(key + '/sym'), self.inst_path))
        end = (round4(at[0] + 5.08), at[1])
        self.objs.append(wire(at, end, self.uid(key + '/w')))
        self.objs.append(label(net, end, 0, 'left', self.uid(key + '/l')))

    def note(self, body, at, key):
        self.objs.append(note_text(body, at, self.uid(key)))

    def replace_note(self, at, body):
        for obj in self.tree:
            if tag(obj) != 'text':
                continue
            pos = one(obj, 'at')
            if (round4(pos[1]), round4(pos[2])) == (round4(at[0]), round4(at[1])):
                obj[1] = body
                return
        raise AssertionError('note not found at %r' % (at,))

    def embed(self, symbols):
        libs = one(self.tree, 'lib_symbols')
        names = {str(s[1]) for s in kids(libs, 'symbol')}
        for s in symbols:
            if str(s[1]) not in names:
                libs.append(s)
                names.add(str(s[1]))

    def commit(self):
        self.tree.extend(self.objs)
        save(self.path, self.tree)


# --------------------------------------------------------------------------
# symbol definitions
# --------------------------------------------------------------------------
def set_prop(sym, name, value):
    for p in kids(sym, 'property'):
        if str(p[1]) == name:
            p[2] = value
            return
    raise AssertionError('property missing: ' + name)


def custom_symbol(src, name, head, value, fp):
    sym = legacy_symbol_from(src, name, head)
    set_prop(sym, 'Value', value)
    set_prop(sym, 'Footprint', fp)
    return sym


def p31_disp_symbol():
    sym = std_symbol('power:+3V3', 'popcalc:+3V1_DISP')
    for sub in kids(sym, 'symbol'):
        sub[1] = str(sub[1]).replace('+3V3', '+3V1_DISP')
        for pin in kids(sub, 'pin'):
            one(pin, 'name')[1] = '+3V1_DISP'
    set_prop(sym, 'Value', '+3V1_DISP')
    set_prop(sym, 'Description',
             'Power symbol creates a global label with name "+3V1_DISP"')
    return sym


def install_library_symbols(path):
    """Add the three candidate symbols to the staged popcalc.kicad_sym."""
    libs = load(path)
    have = {str(s[1]) for s in kids(libs, 'symbol')}
    if '+3V1_DISP' not in have:
        power = p31_disp_symbol()
        power[1] = '+3V1_DISP'
        libs.append(power)
    additions = [
        (MIC_SRC, 'MIC5504_3V1_YMT', 'MIC5504_3V1_YMT',
         'MIC5504-3.1YMT CANDIDATE', FP_MIC),
        (MOTOR_SRC, 'SN74AVC4T774_PW', 'SN74AVC4T774_PW',
         'SN74AVC4T774PWR CANDIDATE', FP_AVC),
        (MOTOR_SRC, 'SN74LVC1G17_DBV', 'SN74LVC1G17_DBV',
         'SN74LVC1G17DBVR CANDIDATE', FP_SCHMITT),
    ]
    for src, name, head, value, fp in additions:
        if head in have:
            continue
        sym = custom_symbol(src, name, head, value, fp)
        libs.append(sym)
        have.add(head)
    save(path, libs)


def install_footprint(dest_dir):
    text = FP_SRC.read_text(encoding='utf8')
    text = text.replace('(footprint "L_Bourns_SRN5040TA_Review"',
                        '(footprint "L_Bourns_SRN5040TA"', 1)
    text = text.replace('"SRN5040TA-220M_REVIEW"', '"SRN5040TA-220M"')
    text = text.replace(
        'UNAPPROVED SRN5040TA family review.',
        'CANDIDATE SRN5040TA land for prototype placement; not production-qualified.')
    (Path(dest_dir) / 'L_Bourns_SRN5040TA.kicad_mod').write_text(
        text, encoding='utf8')


def embeds_for(sheet):
    std = {
        'display': [
            std_symbol('Connector_Generic_MountingPin:Conn_01x20_MountingPin'),
            std_symbol('Driver_LED:TPS61165DBV'),
            std_symbol('Device:L'),
            std_symbol('Device:D_Schottky'),
            std_symbol('Device:FerriteBead'),
            std_symbol('Connector:TestPoint'),
            std_symbol('power:PWR_FLAG'),
            p31_disp_symbol(),
            custom_symbol(MIC_SRC, 'MIC5504_3V1_YMT', 'popcalc:MIC5504_3V1_YMT',
                          'MIC5504-3.1YMT CANDIDATE', FP_MIC),
        ],
        'camera': [
            std_symbol('Connector_Generic_MountingPin:Conn_01x15_MountingPin'),
            std_symbol('Connector_Generic_MountingPin:Conn_01x02_MountingPin'),
            std_symbol('Connector_Generic_MountingPin:Conn_01x03_MountingPin'),
            std_symbol('Connector_Generic_MountingPin:Conn_01x04_MountingPin'),
            std_symbol('Driver_Motor:STSPIN220'),
            std_symbol('Device:FerriteBead'),
            std_symbol('Device:Fuse'),
            std_symbol('Connector:TestPoint'),
            std_symbol('power:PWR_FLAG'),
            custom_symbol(MOTOR_SRC, 'SN74AVC4T774_PW', 'popcalc:SN74AVC4T774_PW',
                          'SN74AVC4T774PWR CANDIDATE', FP_AVC),
            custom_symbol(MOTOR_SRC, 'SN74LVC1G17_DBV', 'popcalc:SN74LVC1G17_DBV',
                          'SN74LVC1G17DBVR CANDIDATE', FP_SCHMITT),
        ],
        'exam': [
            std_symbol('Connector_Generic_MountingPin:Conn_01x02_MountingPin'),
            std_symbol('Device:C'),
        ],
        'processor': [
            std_symbol('Device:R'),
            std_symbol('Connector:Conn_Coaxial'),
        ],
    }
    return std[sheet]


# --------------------------------------------------------------------------
# sheet content
# --------------------------------------------------------------------------
def display(b):
    b.embed(embeds_for('display'))
    b.connector(
        'J50', 'Connector_Generic_MountingPin:Conn_01x20_MountingPin',
        'FH12-20S-0.5SH(55) CANDIDATE', FP_FH20, (60.96, 76.2),
        [None, None, None, None, None,
         '+3V1_DISP', '+3V1_DISP', 'GND',
         'DSI_DATAP1', 'DSI_DATAN1', 'GND', 'DSI_CLKP', 'DSI_CLKN', 'GND',
         'DSI_DATAP0', 'DSI_DATAN0', 'GND', 'LCD_RESET_N',
         'LCD_BL_LEDK', 'LCD_BL_LEDA'])

    u7 = (127.0, 45.72)
    b.add('popcalc:MIC5504_3V1_YMT', 'U7', 'MIC5504-3.1YMT CANDIDATE', FP_MIC,
          u7, ['1', '2', '3', '4', '5'])
    end = b.stub('popcalc:MIC5504_3V1_YMT', u7, 0, '1', '+3V1_DISP', 'U7/VOUT',
                 length=15.24, kind='none')
    b.power('+3V1_DISP', '#PWR28', end, 'U7/+3V1_DISP')
    b.stub('popcalc:MIC5504_3V1_YMT', u7, 0, '2', 'GND', 'U7/GND')
    b.stub('popcalc:MIC5504_3V1_YMT', u7, 0, '3', 'LCD_3V3', 'U7/EN')
    b.stub('popcalc:MIC5504_3V1_YMT', u7, 0, '4', 'LCD_3V3', 'U7/VIN')
    b.stub('popcalc:MIC5504_3V1_YMT', u7, 0, '5', 'GND', 'U7/EP')

    u9 = (177.8, 45.72)
    b.add('Driver_LED:TPS61165DBV', 'U9', 'TPS61165DBVR CANDIDATE', FP_TPS,
          u9, ['1', '2', '3', '4', '5', '6'])
    b.stub('Driver_LED:TPS61165DBV', u9, 0, '1', 'LCD_BL_VIN', 'U9/VIN')
    b.stub('Driver_LED:TPS61165DBV', u9, 0, '2', 'LCD_BL_PWM', 'U9/CTRL')
    b.stub('Driver_LED:TPS61165DBV', u9, 0, '3', 'LCD_BL_SW', 'U9/SW')
    b.stub('Driver_LED:TPS61165DBV', u9, 0, '4', 'GND', 'U9/GND')
    b.stub('Driver_LED:TPS61165DBV', u9, 0, '5', 'LCD_BL_COMP', 'U9/COMP')
    b.stub('Driver_LED:TPS61165DBV', u9, 0, '6', 'LCD_BL_LEDK', 'U9/FB')

    b.two('Device:L', 'L50', '22uH SRN5040TA-220M CANDIDATE',
          'popcalc:L_Bourns_SRN5040TA', (238.76, 45.72), 'LCD_BL_VIN', 'LCD_BL_SW')
    b.two('Device:D_Schottky', 'D51', 'NRVB0540T3G CANDIDATE',
          'Diode_SMD:D_SOD-123', (279.4, 45.72), 'LCD_BL_LEDA', 'LCD_BL_SW')

    row_a = 78.74
    b.two('Device:C', 'C26', '4.7uF >=10V CANDIDATE', FP_C1206,
          (162.56, row_a), 'LCD_BL_VIN', 'GND')
    b.two('Device:C', 'C27', '1uF >=50V CANDIDATE', FP_C1206,
          (187.96, row_a), 'LCD_BL_LEDA', 'GND')
    b.two('Device:C', 'C28', '220nF CANDIDATE', FP_C,
          (213.36, row_a), 'LCD_BL_COMP', 'GND')
    b.two('Device:C', 'C29', '100nF CANDIDATE', FP_C,
          (238.76, row_a), '+3V1_DISP', 'GND')
    b.two('Device:C', 'C30', '100nF CANDIDATE', FP_C,
          (264.16, row_a), '+3V1_DISP', 'GND')
    b.two('Device:C', 'C31', '1uF CANDIDATE', FP_C,
          (289.56, row_a), '+3V1_DISP', 'GND')

    row_b = 101.6
    b.two('Device:C', 'C32', '1uF CANDIDATE', FP_C,
          (162.56, row_b), 'LCD_3V3', 'GND')
    b.two('Device:R', 'R53', '2.61R 1% CANDIDATE', FP_R,
          (187.96, row_b), 'LCD_BL_LEDK', 'GND')
    b.two('Device:R', 'R54', '47k CANDIDATE', FP_R,
          (213.36, row_b), 'LCD_BL_PWM', 'GND')
    b.two('Device:R', 'R55', '100k DNP reset-level study', FP_R,
          (238.76, row_b), 'LCD_RESET_N', 'GND', dnp=True)
    b.two('Device:FerriteBead', 'FB1', '600R@100MHz CANDIDATE', FP_L0603,
          (264.16, row_b), 'LCD_3V3', 'LCD_BL_VIN')

    for ref, at, net in (
            ('TP15', (289.56, row_b), '+3V1_DISP'),
            ('TP16', (314.96, row_b), 'LCD_3V3'),
            ('TP17', (340.36, row_b), 'LCD_BL_VIN')):
        b.add('Connector:TestPoint', ref, net, FP_TP, at, ['1'])
        end = (at[0], round4(at[1] + 5.08))
        b.objs.append(wire(at, end, b.uid(ref + '/w')))
        kind = 'global' if net in GLOBAL_NETS else 'label'
        if kind == 'global':
            b.objs.append(global_label(net, end, 0, 'left', b.uid(ref + '/g')))
        else:
            b.objs.append(label(net, end, 0, 'left', b.uid(ref + '/l')))

    # PWR_FLAG belongs only on the boost input, which has a power_in pin but
    # no power_out pin (TPS61165 VIN).
    flag = (154.94, 74.93)
    b.flag('#FLG04', flag, 'LCD_BL_VIN', 'FLG/LCD_BL_VIN')

    b.replace_note((25.4, 25.4),
                   'PROTOTYPE / ENGINEERING DRAFT - display endpoint candidates only.\n'
                   'J50 FH12-20S and the HOTHMI tail pinout are inferred; board-side contact order, tail face/bend and mate require continuity/fit checks.\n'
                   '2-lane DSI, ST7701S, 480x800 native scan, 30MHz vendor reference (~60.23Hz).\n'
                   'VCI/IOVCC limits, LED boost, reset level and backlight current remain unqualified.\n'
                   'LCD_3V3 is a precursor domain, NOT a qualified panel/backlight supply.\n'
                   'Touch-only GPIO12/13 and display I2C branch retired; shared camera/expansion bus retained elsewhere.\n'
                   'Current vendor module has NRW32X marker; actual purchased variant not established.')
    b.replace_note((165.1, 83.82),
                   'LANDSCAPE >=3.5 inch; NON-TOUCH Rev1. HOTHMI TFT-H035B22WVIST8N20 V3-0 development candidate.\n'
                   '800x480 after physical rotation; body max86.81 x51.52 x3.80mm.\n'
                   'Exact two-lane reference timing/init documented; endpoint drawn with candidate FH12/FPC lands.\n'
                   'See docs/display-qualification.md and docs/phase6-readiness.md.')
    b.replace_note((165.1, 213.36),
                   'Verified load switch: IN1 / GND2 / ON3 / NC4 / QOD5 / OUT6.\n'
                   'QOD via 100R to output for controlled discharge. 100k ON pulldown defaults OFF.\n'
                   'This is ONE 3.3V precursor rail, not all sensor/panel supplies.\n'
                   'Endpoint signal backfeed, further rails and sequence remain unresolved.\n'
                   'TPS22919 is self-protected, NOT a reverse-current blocking barrier.\n'
                   'J50.6/7 (assumed VCI/IOVCC) tie to +3V1_DISP; this is a prototype assumption, not a qualified 3.0V panel rail.\n'
                   'Backlight chain is drawn with candidate TPS61165/L50/D51/R53 values; brightness, current and revision remain unqualified.')
    b.note('Backlight prototype: TPS61165 candidate fed from LCD_3V3 through FB1.\n'
           '+3V1_DISP is a MIC5504-3.1YMT candidate (300mA class), not a production-qualified rail.\n'
           'L50 22uH, D51 Schottky, R53 2.61R and C26-C32 are candidate values; LED current/brightness unqualified.\n'
           'R55 is DNP reset-level study only.',
           (250.19, 25.4), 'note/backlight')


def camera(b):
    b.embed(embeds_for('camera'))
    b.connector(
        'J55', 'Connector_Generic_MountingPin:Conn_01x15_MountingPin',
        'FH12-15S-0.5SH(55) CANDIDATE / Seeed 114992267 inferred', FP_FH15,
        (101.6, 71.12),
        ['GND', 'CSI_DATAN0', 'CSI_DATAP0', 'GND', 'CSI_DATAN1',
         'CSI_DATAP1', 'GND', 'CSI_CLKN', 'CSI_CLKP', 'GND',
         'CAM_PWR_EN', None, 'CTRL_SCL', 'CTRL_SDA', 'CAM_3V3'])

    b.connector('J56', 'Connector_Generic_MountingPin:Conn_01x03_MountingPin',
                'JST SM03B-SRSS-TB CANDIDATE', FP_SH03, (177.8, 83.82),
                ['+3V3', 'CAM_POSITION_N', 'GND'], field_x=186.69)
    b.connector('J57', 'Connector_Generic_MountingPin:Conn_01x03_MountingPin',
                'JST SM03B-SRSS-TB CANDIDATE', FP_SH03, (177.8, 104.14),
                ['CAM_PWDN', 'CAM_RESET_N', 'GND'], field_x=186.69)
    b.connector('J53', 'Connector_Generic_MountingPin:Conn_01x02_MountingPin',
                'JST SM02B-SRSS-TB CANDIDATE', FP_SH02, (177.8, 121.92),
                ['SIDE_POWER_REQUEST_N', 'GND'], field_x=186.69)
    b.connector('J52', 'Connector_Generic_MountingPin:Conn_01x03_MountingPin',
                'JST SM03B-SRSS-TB CANDIDATE', FP_SH03, (177.8, 142.24),
                ['MOTOR_LIMIT_RETRACTED_N', 'GND', 'MOTOR_LIMIT_DEPLOYED_N'],
                field_x=186.69)
    b.connector('J51', 'Connector_Generic_MountingPin:Conn_01x04_MountingPin',
                'JST SM04B-SRSS-TB CANDIDATE', FP_SH04, (269.24, 180.34),
                ['COIL_A1', 'COIL_A2', 'COIL_B1', 'COIL_B2'])

    u8 = (260.35, 55.88)
    b.add('popcalc:SN74AVC4T774_PW', 'U8', 'SN74AVC4T774PWR CANDIDATE',
          FP_AVC, u8, [str(i) for i in range(1, 17)])
    u8nets = {
        '16': ('VO4_1V8', 'global'), '15': ('+3V3', 'label'),
        '14': ('MOTOR_STEP_3V3', 'label'), '13': ('MOTOR_DIR_3V3', 'label'),
        '12': ('MOTOR_STBY_3V3', 'label'), '11': ('MOTOR_FAULT_FAST_3V3_N', 'label'),
        '10': ('GND', 'label'), '9': ('MOTOR_OE_FAST_N', 'label'),
        '1': ('VO4_1V8', 'global'), '2': ('VO4_1V8', 'global'),
        '3': ('MOTOR_STEP_1V8', 'global'), '4': ('MOTOR_DIR_1V8', 'global'),
        '5': ('MOTOR_STBY_1V8', 'global'), '6': ('MOTOR_FAULT_1V8', 'global'),
        '7': ('VO4_1V8', 'global'), '8': ('GND', 'label'),
    }
    for num, (net, kind) in u8nets.items():
        b.stub('popcalc:SN74AVC4T774_PW', u8, 0, num, net, 'U8/' + num, kind=kind)

    u10 = (350.52, 55.88)
    b.add('Driver_Motor:STSPIN220', 'U10', 'STSPIN220 CANDIDATE',
          FP_STSPIN, u10, [str(i) for i in range(1, 18)], field_x=340.36)
    u10nets = {
        '1': 'MOTOR_DIR_3V3', '2': 'MOTOR_STEP_3V3',
        '16': 'GND', '15': 'GND', '13': 'MOTOR_FAULT_OD_3V3',
        '14': 'MOTOR_STBY_3V3', '11': 'MOTOR_REF', '12': 'MOTOR_TOFF',
        '3': 'COIL_A1', '5': 'COIL_A2', '4': 'SENSE_A',
        '10': 'COIL_B1', '8': 'COIL_B2', '9': 'SENSE_B',
    }
    for num, net in u10nets.items():
        b.stub('Driver_Motor:STSPIN220', u10, 0, num, net, 'U10/' + num)
    b.stub('Driver_Motor:STSPIN220', u10, 0, '6', 'MOTOR_VS_FILT', 'U10/VS')
    b.stub('Driver_Motor:STSPIN220', u10, 0, '7', 'GND', 'U10/GND')
    b.stub('Driver_Motor:STSPIN220', u10, 0, '17', 'GND', 'U10/EPAD', length=10.16)

    u11 = (381.0, 95.25)
    b.add('popcalc:SN74LVC1G17_DBV', 'U11', 'SN74LVC1G17DBVR CANDIDATE',
          FP_SCHMITT, u11, ['1', '2', '3', '4', '5'], field_x=370.84)
    b.nc('popcalc:SN74LVC1G17_DBV', u11, 0, '1', 'U11/NC')
    b.stub('popcalc:SN74LVC1G17_DBV', u11, 0, '2', 'MOTOR_FAULT_OD_3V3', 'U11/A')
    b.stub('popcalc:SN74LVC1G17_DBV', u11, 0, '3', 'GND', 'U11/GND')
    b.stub('popcalc:SN74LVC1G17_DBV', u11, 0, '4', 'MOTOR_FAULT_FAST_3V3_N', 'U11/Y')
    b.stub('popcalc:SN74LVC1G17_DBV', u11, 0, '5', '+3V3', 'U11/VCC')

    # 3 columns x 11 rows, all on the 1.27 mm grid.
    cols = [55.88, 106.68, 157.48]
    rows = [round4(205.74 + 7.62 * i) for i in range(11)]
    parts = [
        ('R61', 'Device:R', '1.50R 1% CANDIDATE', FP_R, 'SENSE_A', 'GND', False),
        ('R62', 'Device:R', '1.50R 1% CANDIDATE', FP_R, 'SENSE_B', 'GND', False),
        ('R63', 'Device:R', '200k 1% CANDIDATE', FP_R, '+3V3', 'MOTOR_REF', False),
        ('R64', 'Device:R', '10k 1% CANDIDATE', FP_R, 'MOTOR_REF', 'GND', False),
        ('R65', 'Device:R', '47k CANDIDATE', FP_R, 'MOTOR_TOFF', 'GND', False),
        ('R70', 'Device:R', '1k CANDIDATE', FP_R, 'MOTOR_TOFF', 'MOTOR_TOFF_RC', False),
        ('R71', 'Device:R', '18k CANDIDATE', FP_R, '+3V3', 'MOTOR_FAULT_OD_3V3', False),
        ('R72', 'Device:R', '100k CANDIDATE', FP_R, 'MOTOR_STBY_3V3', 'GND', False),
        ('R73', 'Device:R', '100k CANDIDATE', FP_R, 'MOTOR_STEP_3V3', 'GND', False),
        ('R74', 'Device:R', '100k CANDIDATE', FP_R, 'MOTOR_DIR_3V3', 'GND', False),
        ('R75', 'Device:R', '47k CANDIDATE', FP_R, 'SIDE_POWER_REQUEST_N', 'VO4_1V8', False),
        ('R76', 'Device:R', '100k CANDIDATE', FP_R, 'MOTOR_LIMIT_RETRACTED_N', 'VO4_1V8', False),
        ('R77', 'Device:R', '100k CANDIDATE', FP_R, 'MOTOR_LIMIT_DEPLOYED_N', 'VO4_1V8', False),
        ('R78', 'Device:R', '100k CANDIDATE', FP_R, 'MOTOR_FAULT_1V8', 'GND', False),
        ('R79', 'Device:R', '4.7k CANDIDATE', FP_R, 'CTRL_SDA', '+3V3', False),
        ('R80', 'Device:R', '4.7k CANDIDATE', FP_R, 'CTRL_SCL', '+3V3', False),
        ('R81', 'Device:R', '100k CANDIDATE', FP_R, 'MOTOR_OE_FAST_N', 'GND', False),
        ('R82', 'Device:R', '10k CANDIDATE', FP_R, 'CAM_POSITION_N', '+3V3', False),
        ('R83', 'Device:R', '0R DNP bypass study', FP_R, 'MOTOR_VS', 'MOTOR_VS_FILT', True),
        ('C34', 'Device:C', '1uF CANDIDATE', FP_C, 'VO4_1V8', 'GND', False),
        ('C35', 'Device:C', '100nF CANDIDATE', FP_C, '+3V3', 'GND', False),
        ('C36', 'Device:C', '100nF CANDIDATE', FP_C, '+3V3', 'GND', False),
        ('C37', 'Device:C', '2.2uF >=16V CANDIDATE', FP_C1206, 'MOTOR_VS_FILT', 'GND', False),
        ('C38', 'Device:C', '22uF >=16V CANDIDATE', FP_C1206, 'MOTOR_VS_FILT', 'GND', False),
        ('C44', 'Device:C', '100nF 50V CANDIDATE', FP_C, 'MOTOR_VS_FILT', 'GND', False),
        ('C39', 'Device:C', '100nF CANDIDATE', FP_C, 'MOTOR_REF', 'GND', False),
        ('C40', 'Device:C', '22nF CANDIDATE', FP_C, 'MOTOR_TOFF_RC', 'GND', False),
        ('C41', 'Device:C', '10nF CANDIDATE', FP_C, 'MOTOR_FAULT_OD_3V3', 'GND', False),
        ('C42', 'Device:C', '1nF CANDIDATE', FP_C, 'MOTOR_STBY_3V3', 'GND', False),
        ('C43', 'Device:C', '100nF 50V CANDIDATE', FP_C, 'MOTOR_VS', 'GND', False),
        ('C45', 'Device:C', '100nF CANDIDATE', FP_C, 'MOTOR_OE_FAST_N', 'VO4_1V8', False),
        ('F2', 'Device:Fuse', '0.5A CANDIDATE', FP_FUSE, '+3V3', 'MOTOR_VS', False),
        ('FB2', 'Device:FerriteBead', '600R@100MHz CANDIDATE', FP_L0603,
         'MOTOR_VS', 'MOTOR_VS_FILT', False),
    ]
    assert len(parts) == len(cols) * len(rows), (len(parts), len(cols) * len(rows))
    for i, (ref, lib, value, fp, n1, n2, dnp) in enumerate(parts):
        at = (cols[i % 3], rows[i // 3])
        b.two(lib, ref, value, fp, at, n1, n2, dnp=dnp)

    tp14 = (170.18, 274.32)
    b.add('Connector:TestPoint', 'TP14', 'MOTOR_VS', FP_TP, tp14, ['1'])
    end = (round4(tp14[0] + 5.08), tp14[1])
    b.objs.append(wire(tp14, end, b.uid('TP14/w')))
    b.objs.append(label('MOTOR_VS', end, 0, 'left', b.uid('TP14/l')))

    b.flag('#FLG05', (190.5, 274.32), 'MOTOR_VS_FILT', 'FLG/MOTOR_VS_FILT')

    b.replace_note((25.4, 25.4),
                   'PROTOTYPE / ENGINEERING DRAFT - camera and motor endpoints.\n'
                   'Seeed 114992267 IMX219-77 replacement module is the candidate; its 15-pin FPC host interface is an INFERENCE from the Pi camera map, not a published Seeed pinout. Continuity check required.\n'
                   'J55 is drawn as a 15-pin FH12 land; J56/J57 are harness endpoints, not on-board sensors.\n'
                   'CAM_PWR_EN controls U5 precursor rail; full multi-rail and signal isolation pending.\n'
                   'CAM_POSITION_N, CAM_PWDN and CAM_RESET_N are reserved/prototype controls; sensor type, clock, rails, I2C address and lens focus remain unqualified.\n'
                   'Motor chain uses STSPIN220 + SN74AVC4T774 + SN74LVC1G17 candidates; mechanism, stall current, end stops, pinch protection and an independent safety permit are unresolved.\n'
                   'No motor-supply qualification and no Seeed continuity check; do not power or move hardware.\n'
                   'Rear-facing retractable assembly needs flex bend-life/EMI/clearance study.')
    b.replace_note((165.1, 213.36),
                   'Verified load switch: IN1 / GND2 / ON3 / NC4 / QOD5 / OUT6.\n'
                   'QOD via 100R to output for controlled discharge. 100k ON pulldown defaults OFF.\n'
                   'This is ONE 3.3V precursor rail, not all sensor/panel supplies.\n'
                   'Endpoint signal backfeed, further rails and sequence remain unresolved.\n'
                   'TPS22919 is self-protected, NOT a reverse-current blocking barrier.\n'
                   'The motor driver chain drawn on this sheet is a candidate prototype; all parts and values remain unqualified.')
    b.note('Motor prototype chain: U8 SN74AVC4T774PW level translator, U10 STSPIN220, U11 SN74LVC1G17; all candidates.\n'
           'U8 OE is hardware-managed: R81 pulls MOTOR_OE_FAST_N low; C45 couples to VO4_1V8. Firmware must not rely on a GPIO enable.\n'
           'MOTOR_VS is fused from +3V3 via F2 and filtered by FB2; R83 is a DNP bypass study. Current limit set by R61/R62 1.50R; verify motor and supply.\n'
           'J52 is a harness endpoint for retracted/deployed limit switches; J51 for coils; J53 for side-power request. No independent safety permit is implemented.',
           (165.1, 233.68), 'note/motor')
    b.note('J55 host pinout (inferred): 1 GND, 2/3 D0_N/P, 4 GND, 5/6 D1_N/P, 7 GND, 8/9 CK_N/P, 10 GND, 11 CAM_PWR_EN, 12 NC, 13/14 SCL/SDA, 15 CAM_3V3; MP to GND.\n'
           'This is the Pi 15-pin camera map applied to Seeed 114992267; verify module flex and pin 11/12 usage.',
           (165.1, 250.19), 'note/camera')


def exam(b):
    b.embed(embeds_for('exam'))
    b.connector('J58', 'Connector_Generic_MountingPin:Conn_01x02_MountingPin',
                'JST SM02B-SRSS-TB CANDIDATE', FP_SH02, (101.6, 241.3),
                ['EXAM_SENSE_RAW', 'GND'])
    b.two('Device:R', 'R85', '1k CANDIDATE', FP_R, (127.0, 236.22),
          'EXAM_SENSE_RAW', 'EXAM_SENSE_N')
    b.two('Device:R', 'R84', '10k CANDIDATE', FP_R, (152.4, 228.6),
          '+3V3', 'EXAM_SENSE_N')
    b.two('Device:C', 'C47', '100nF CANDIDATE', FP_C, (190.5, 236.22),
          'EXAM_SENSE_N', 'GND')
    b.replace_note((25.4, 25.4),
                   'PROTOTYPE / ENGINEERING DRAFT - no claim of examination-board approval.\n'
                   'J58 is an external exam-sense harness endpoint; contact type, cable, ESD and authority approval are unresolved.\n'
                   'Camera hardware isolation must cut every sensor rail and address I/O backfeed.\n'
                   'Module C6 shares ESP_3V3 with P4; external independent wireless power cut is NOT available on this module.\n'
                   'Holding GPIO54/C6 reset low is a firmware restriction, not independent tamper-resistant radio power isolation.\n'
                   'Hardware exam verification needs a defined threat model, independent authority, physical service procedure, fail-safe state and authority-approved indication.\n'
                   'Consider another module/custom processor board if separate RF supply is mandatory.\n'
                   'No exam lock, persistent trusted state, or security certification is implemented.')
    b.replace_note((25.4, 190.5),
                   'Software-driven LED indicates a request only, not trusted exam verification.\n'
                   'EXAM_SENSE_N is now drawn to J58 through R85 (1k series), R84 (10k pull-up) and C47 (100nF filter).\n'
                   'This is an engineering-draft input, not a trusted physical mode switch.')
    b.note('J58 exam-sense endpoint: pin 1 EXAM_SENSE_RAW, pin 2 GND, MP to GND.\n'
           'R85 1k series, R84 10k pull-up to +3V3, C47 100nF to GND. Values are candidates; no ESD/EMC or examination-board approval.',
           (25.4, 260.35), 'note/exam')


def processor(b):
    b.embed(embeds_for('processor'))
    b.two('Device:R', 'R86', '0R CANDIDATE', FP_R, (78.74, 99.06),
          'RF_ANT_50R_ANT', 'RF_ANT_50R', length=3.81)
    b.two('Device:C', 'C48', 'DNP shunt matching pad', FP_C, (101.6, 99.06),
          'RF_ANT_50R', 'GND', dnp=True)
    b.two('Device:C', 'C49', 'DNP shunt matching pad', FP_C, (124.46, 99.06),
          'RF_ANT_50R_ANT', 'GND', dnp=True)
    ufl = (147.32, 99.06)
    sym = b.add('Connector:Conn_Coaxial', 'J59', 'U.FL-R-SMT-1 CANDIDATE',
                FP_UFL, ufl, ['1', '2'], angle=180)
    move_fields(sym, 157.48, 91.44, 93.22)
    b.stub('Connector:Conn_Coaxial', ufl, 180, '1', 'RF_ANT_50R_ANT', 'J59/1')
    b.stub('Connector:Conn_Coaxial', ufl, 180, '2', 'GND', 'J59/2')

    # U1 pad stubs (global labels keep the module-side names identical on both
    # sheets; root hierarchy is untouched).
    stubs = [
        ('66', (114.3, 62.23), 0, 'VO4_1V8'),
        ('67', (317.5, 83.82), 180, 'MOTOR_STEP_1V8'),
        ('68', (368.3, 48.26), 0, 'MOTOR_DIR_1V8'),
        ('69', (368.3, 50.8), 0, 'MOTOR_STBY_1V8'),
        ('70', (368.3, 53.34), 0, 'MOTOR_FAULT_1V8'),
        ('71', (368.3, 55.88), 0, 'MOTOR_LIMIT_RETRACTED_N'),
        ('72', (368.3, 58.42), 0, 'MOTOR_LIMIT_DEPLOYED_N'),
        ('76', (368.3, 68.58), 0, 'SIDE_POWER_REQUEST_N'),
    ]
    for pad, p, ang, net in stubs:
        dx = 5.08 if ang == 0 else -5.08
        end = (round4(p[0] + dx), p[1])
        b.objs.append(wire(p, end, b.uid('U1/' + pad + '/w')))
        b.objs.append(global_label(net, end, ang, 'left' if ang == 0 else 'right',
                                   b.uid('U1/' + pad + '/g')))

    remove = {(114.3, 62.23), (317.5, 83.82), (368.3, 48.26), (368.3, 50.8),
              (368.3, 53.34), (368.3, 55.88), (368.3, 58.42), (368.3, 68.58)}
    keep = []
    removed = []
    for obj in b.tree:
        if tag(obj) == 'no_connect':
            at = one(obj, 'at')
            key = (round4(at[1]), round4(at[2]))
            if key in remove:
                removed.append(key)
                continue
        keep.append(obj)
    assert len(removed) == 8, removed
    b.tree[:] = keep

    b.replace_note((25.4, 127),
                   'Internal reservations (no external loads): GPIO0/1 crystal; GPIO6 C6 GPIO2;\n'
                   'GPIO14-19 C6 SDIO; GPIO54 C6 CHIP_PU.\n'
                   'GPIO34,36-38 straps left untouched. VFB_VO4 (pad 66) is a module 1.8V output; it is now routed as VO4_1V8 to the motor level translator and must not be driven externally.')
    b.replace_note((190.5, 149.86),
                   'Carrier bypass proposal; confirm effective capacitance and transient response.\n'
                   'RF_ANT_50R is a module pad feed, not a PCB antenna. R86 0R series, C48/C49 DNP shunt matching pads and J59 U.FL are drawn as prototype candidates.\n'
                   'Antenna choice, matching network, keep-out, coexistence and U.FL placement remain unqualified; no wireless operation until reviewed.')


# --------------------------------------------------------------------------
# staging / validation
# --------------------------------------------------------------------------
def copy_tree(src, dst):
    if dst.exists():
        assert TMP.resolve() in dst.resolve().parents, ('unsafe work path', dst)
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def remove_unused_hierarchy_branches():
    """Review-only: remove empty storage I2C branches and the internal RF port.

    The RF matching components remain connected locally on the processor sheet.
    These ports carry no additional physical pin memberships. Do not replace
    them with global labels or suppress ERC: remove the unused interface itself.
    """
    def branch(tree, point):
        matching = [w for w in kids(tree, 'wire')
                    if any(tuple(p[1:3]) == point for p in one(w, 'pts')[1:])]
        assert len(matching) == 1, ('expected single stub', point)
        wire_ = matching[0]
        ends = {tuple(p[1:3]) for p in one(wire_, 'pts')[1:]}
        labels = [x for x in kids(tree, 'label')
                  if tuple(one(x, 'at')[1:3]) in ends]
        assert len(labels) == 1, ('expected one stub label', point)
        tree.remove(wire_)
        tree.remove(labels[0])

    root_path = STAGE / 'popcalc.kicad_sch'
    root = load(root_path)
    ports = {'schematics/storage.kicad_sch': {'CTRL_SCL', 'CTRL_SDA'},
             'schematics/processor.kicad_sch': {'RF_ANT_50R'}}
    removed = []
    for sheet in kids(root, 'sheet'):
        filename = next(str(p[2]) for p in kids(sheet, 'property')
                        if p[1] == 'Sheetfile')
        names = ports.get(filename, set())
        for pin in list(kids(sheet, 'pin')):
            if pin[1] in names:
                branch(root, tuple(one(pin, 'at')[1:3]))
                sheet.remove(pin)
                removed.append((filename, str(pin[1])))
    assert len(removed) == 3, removed
    save(root_path, root)
    for rel, names in ports.items():
        path = STAGE / rel
        tree = load(path)
        for h in list(kids(tree, 'hierarchical_label')):
            if h[1] in names:
                branch(tree, tuple(one(h, 'at')[1:3]))
                tree.remove(h)
        save(path, tree)


def make_stage():
    if STAGE.exists():
        assert STAGE.resolve().parent == TMP.resolve(), ('unsafe stage path', STAGE)
        shutil.rmtree(STAGE)
    (STAGE / 'schematics').mkdir(parents=True)
    (STAGE / 'libraries/symbols').mkdir(parents=True)
    (STAGE / 'libraries/footprints').mkdir(parents=True)
    for name in ('popcalc.kicad_pro', 'popcalc.kicad_sch', 'popcalc.kicad_dru',
                 'sym-lib-table', 'fp-lib-table'):
        shutil.copy2(H / name, STAGE / name)
    for p in (H / 'schematics').glob('*.kicad_sch'):
        shutil.copy2(p, STAGE / 'schematics' / p.name)
    shutil.copy2(H / 'libraries/symbols/popcalc.kicad_sym',
                 STAGE / 'libraries/symbols/popcalc.kicad_sym')
    copy_tree(H / 'libraries/footprints/popcalc.pretty',
              STAGE / 'libraries/footprints/popcalc.pretty')


def kicad_cli(args, label, must=True, cwd=None):
    k = settings() / 'kicad-cli.exe'
    V.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([str(k)] + [str(a) for a in args], cwd=str(cwd or STAGE),
                       capture_output=True, text=True, encoding='utf8', errors='replace')
    (V / (label + '.log')).write_text(r.stdout + r.stderr, encoding='utf8')
    if must and r.returncode:
        raise RuntimeError(label + ' failed: ' + (r.stderr or r.stdout))
    return r


def parse_nodes(path):
    tree = sx.loads(Path(path).read_text(encoding='utf8'))
    out = {}
    for net in [x for x in one(tree, 'nets') if tag(x) == 'net']:
        name = str(one(net, 'name')[1])
        out[name] = frozenset(
            (str(one(n, 'ref')[1]), str(one(n, 'pin')[1]))
            for n in net if tag(n) == 'node')
    return out


def netlist_semantics(path):
    """Components plus nets, without volatile source/date metadata."""
    tree = sx.loads(Path(path).read_text(encoding='utf8'))
    comps = {}
    for component in kids(one(tree, 'components'), 'comp'):
        ref = str(one(component, 'ref')[1])
        value = str(one(component, 'value')[1]) if one(component, 'value') else ''
        footprint = str(one(component, 'footprint')[1]) if one(component, 'footprint') else ''
        comps[ref] = (value, footprint)
    assert comps, ('empty component inventory', str(path))
    nets = {}
    for net in kids(one(tree, 'nets'), 'net'):
        name = str(one(net, 'name')[1])
        nets[name] = frozenset(
            (str(one(n, 'ref')[1]), str(one(n, 'pin')[1]))
            for n in kids(net, 'node'))
    return comps, nets


def baseline_components():
    out = TMP / 'baseline-production.net'
    kicad_cli(['sch', 'export', 'netlist', '--format', 'kicadsexpr',
               '-o', str(out), 'popcalc.kicad_sch'], 'baseline-production',
              cwd=H)
    comps, _ = parse_netlist(out)
    return set(comps)


def expect_exact(nets, name, want):
    got = nets.get(name)
    assert got == want, ('net ' + name, sorted(got or []), sorted(want))


def validate_stage(baseline_refs):
    for sheet in TARGET_SCHEMATICS:
        kicad_cli(['sch', 'export', 'netlist', '--format', 'kicadsexpr',
                   '-o', str(V / (sheet + '-standalone.net')),
                   str(STAGE / 'schematics' / (sheet + '.kicad_sch'))],
                  'standalone-' + sheet)
    kicad_cli(['sch', 'export', 'netlist', '--format', 'kicadsexpr',
               '-o', str(V / 'production.net'), str(STAGE / 'popcalc.kicad_sch')],
              'project-netlist')
    kicad_cli(['sch', 'erc', '--format', 'json', '-o', str(V / 'erc.json'),
               str(STAGE / 'popcalc.kicad_sch')], 'project-erc')

    comps, _ = parse_netlist(V / 'production.net')
    assert len(comps) == 269, ('component count', len(comps))
    added = set(comps) - baseline_refs
    removed = baseline_refs - set(comps)
    assert added == set(expected_refs()), ('added refs', sorted(added),
                                            sorted(set(expected_refs()) - added))
    assert not removed, ('removed refs', sorted(removed))

    nets = parse_nodes(V / 'production.net')
    baseline_nets = parse_nodes(TMP / 'baseline-production.net')
    # Eight former NC module pads intentionally acquire draft endpoints.
    # Every other existing component pin must retain its complete connectivity
    # group, irrespective of the one processor-local RF net-name change.
    reserved = {('U1', p) for p in ('66', '67', '68', '69', '70', '71', '72', '76')}
    existing = {pin for pins in baseline_nets.values() for pin in pins
                if pin[0] in baseline_refs} - reserved
    def retained_groups(mapping):
        return {frozenset(pins & existing) for pins in mapping.values()
                if pins & existing}
    assert retained_groups(baseline_nets) == retained_groups(nets), \
        'An unrelated existing component connection changed'

    # Exact nets that did not exist before this integration.  Local net names
    # carry the sheet-path prefix; global labels and hierarchical nets are bare.
    exact = {
        '/Display and touch/LCD_BL_VIN':
            {('U9', '1'), ('L50', '1'), ('C26', '1'), ('FB1', '2'), ('TP17', '1')},
        '/Display and touch/LCD_BL_LEDK':
            {('J50', '19'), ('U9', '6'), ('R53', '1')},
        '/Display and touch/LCD_BL_LEDA':
            {('J50', '20'), ('D51', '1'), ('C27', '1')},
        '/Display and touch/LCD_BL_SW':
            {('U9', '3'), ('L50', '2'), ('D51', '2')},
        '/Display and touch/LCD_BL_COMP':
            {('U9', '5'), ('C28', '1')},
        '+3V1_DISP':
            {('U7', '1'), ('J50', '6'), ('J50', '7'), ('C29', '1'),
             ('C30', '1'), ('C31', '1'), ('TP15', '1')},
        'VO4_1V8':
            {('U1', '66'), ('U8', '1'), ('U8', '2'), ('U8', '7'), ('U8', '16'),
             ('C34', '1'), ('R75', '2'), ('R76', '2'), ('R77', '2'), ('C45', '2')},
        'MOTOR_STEP_1V8': {('U1', '67'), ('U8', '3')},
        'MOTOR_DIR_1V8': {('U1', '68'), ('U8', '4')},
        'MOTOR_STBY_1V8': {('U1', '69'), ('U8', '5')},
        'MOTOR_FAULT_1V8': {('U1', '70'), ('U8', '6'), ('R78', '1')},
        'MOTOR_LIMIT_RETRACTED_N': {('U1', '71'), ('J52', '1'), ('R76', '1')},
        'MOTOR_LIMIT_DEPLOYED_N': {('U1', '72'), ('J52', '3'), ('R77', '1')},
        'SIDE_POWER_REQUEST_N': {('U1', '76'), ('J53', '1'), ('R75', '1')},
        '/Retractable camera/MOTOR_STEP_3V3':
            {('U8', '14'), ('U10', '2'), ('R73', '1')},
        '/Retractable camera/MOTOR_DIR_3V3':
            {('U8', '13'), ('U10', '1'), ('R74', '1')},
        '/Retractable camera/MOTOR_STBY_3V3':
            {('U8', '12'), ('U10', '14'), ('R72', '1'), ('C42', '1')},
        '/Retractable camera/MOTOR_FAULT_OD_3V3':
            {('U10', '13'), ('R71', '2'), ('C41', '1'), ('U11', '2')},
        '/Retractable camera/MOTOR_FAULT_FAST_3V3_N':
            {('U8', '11'), ('U11', '4')},
        '/Retractable camera/MOTOR_OE_FAST_N':
            {('U8', '9'), ('R81', '1'), ('C45', '1')},
        '/Retractable camera/MOTOR_REF':
            {('U10', '11'), ('R63', '2'), ('R64', '1'), ('C39', '1')},
        '/Retractable camera/MOTOR_TOFF':
            {('U10', '12'), ('R65', '1'), ('R70', '1')},
        '/Retractable camera/MOTOR_TOFF_RC':
            {('R70', '2'), ('C40', '1')},
        '/Retractable camera/MOTOR_VS':
            {('F2', '2'), ('FB2', '1'), ('R83', '1'), ('C43', '1'), ('TP14', '1')},
        '/Retractable camera/MOTOR_VS_FILT':
            {('U10', '6'), ('C37', '1'), ('C38', '1'), ('C44', '1'),
             ('FB2', '2'), ('R83', '2')},
        '/Retractable camera/SENSE_A': {('U10', '4'), ('R61', '1')},
        '/Retractable camera/SENSE_B': {('U10', '9'), ('R62', '1')},
        '/Retractable camera/COIL_A1': {('U10', '3'), ('J51', '1')},
        '/Retractable camera/COIL_A2': {('U10', '5'), ('J51', '2')},
        '/Retractable camera/COIL_B1': {('U10', '10'), ('J51', '3')},
        '/Retractable camera/COIL_B2': {('U10', '8'), ('J51', '4')},
        '/Exam mode/EXAM_SENSE_RAW': {('J58', '1'), ('R85', '1')},
        '/Processor/RF_ANT_50R': {('U1', '2'), ('R86', '2'), ('C48', '1')},
        '/Processor/RF_ANT_50R_ANT': {('R86', '1'), ('C49', '1'), ('J59', '1')},
    }
    for name, want in exact.items():
        expect_exact(nets, name, want)

    subsets = {
        '/Display and touch/LCD_3V3':
            {('U7', '3'), ('U7', '4'), ('C32', '1'), ('FB1', '1'), ('TP16', '1')},
        '/LCD_RESET_N': {('J50', '18'), ('R55', '1')},
        '/LCD_BL_PWM': {('U9', '2'), ('R54', '1')},
        '/Retractable camera/CAM_3V3': {('J55', '15')},
        '/CAM_PWR_EN': {('J55', '11')},
        '/CSI_DATAN0': {('J55', '2')}, '/CSI_DATAP0': {('J55', '3')},
        '/CSI_DATAN1': {('J55', '5')}, '/CSI_DATAP1': {('J55', '6')},
        '/CSI_CLKN': {('J55', '8')}, '/CSI_CLKP': {('J55', '9')},
        '/CTRL_SCL': {('J55', '13'), ('R80', '1')},
        '/CTRL_SDA': {('J55', '14'), ('R79', '1')},
        '/CAM_POSITION_N': {('J56', '2'), ('R82', '1')},
        '/CAM_PWDN': {('J57', '1')}, '/CAM_RESET_N': {('J57', '2')},
        '/EXAM_SENSE_N': {('U1', '80'), ('R85', '2'), ('R84', '2'), ('C47', '1')},
    }
    for name, want in subsets.items():
        got = nets.get(name, frozenset())
        assert want <= got, ('subset ' + name, sorted(got), sorted(want))

    assert 'VCI' not in nets and 'IOVCC' not in nets, 'VCI/IOVCC must be tied to +3V1_DISP'
    assert nets['GND'] >= {('J50', '8'), ('J50', '11'), ('J50', '14'), ('J50', '17'),
                           ('J50', 'MP'), ('J55', '1'), ('J55', '4'), ('J55', '7'),
                           ('J55', '10'), ('J55', 'MP'), ('J51', 'MP'), ('J52', '2'),
                           ('J52', 'MP'), ('J53', '2'), ('J53', 'MP'), ('J56', '3'),
                           ('J56', 'MP'), ('J57', '3'), ('J57', 'MP'), ('J58', '2'),
                           ('J58', 'MP'), ('U7', '2'), ('U7', '5'), ('U9', '4'),
                           ('U10', '7'), ('U10', '15'), ('U10', '16'), ('U10', '17'),
                           ('U11', '3'), ('J59', '2')}

    # No real single-node nets: every non-unconnected net needs >= 2 pins.
    singles = sorted(n for n, ns in nets.items()
                     if len(ns) == 1 and not n.startswith('unconnected-'))
    assert not singles, ('single-node nets: ' + repr(singles))

    unc = {n for n in nets if n.startswith('unconnected-')}
    assert len(unc) == 32, ('unconnected net count', len(unc), sorted(unc))
    j50_nc = {n for n in unc if any(ref == 'J50' and pin in {'1', '2', '3', '4', '5'}
                                    for ref, pin in nets[n])}
    assert len(j50_nc) == 5, sorted(j50_nc)
    assert any(('J55', '12') in nets[n] for n in unc), 'J55.12 NC missing'
    assert any(('U11', '1') in nets[n] for n in unc), 'U11.1 NC missing'

    sev, types = erc_summary(V / 'erc.json')
    assert sev['error'] == 0, ('ERC errors', sev, types)
    assert 'hier_label_mismatch' not in types, types
    assert set(types) <= {'isolated_pin_label'}, ('unexpected ERC types', types)

    return {
        'components': len(comps),
        'added_refs': sorted(added),
        'unconnected': len(unc),
        'erc': sev,
        'erc_types': types,
        'singles': singles,
        'existing_pin_memberships_preserved': len(existing),
    }


def promote():
    files = [f'hardware/schematics/{s}.kicad_sch' for s in TARGET_SCHEMATICS]
    files += [SYM_LIB_REL, FP_REL]
    before = {}
    snap = {}
    existed = set()
    for f in files:
        path = ROOT / f
        if path.exists():
            before[f] = sha(path)
            snap[f] = path.read_bytes()
            existed.add(f)
    pcb_before = sha(H / 'popcalc.kicad_pcb')
    try:
        for f in files:
            src = STAGE / Path(f).relative_to('hardware')
            dest = ROOT / f
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
        pcb_after = sha(H / 'popcalc.kicad_pcb')
        assert pcb_before == pcb_after, 'PCB changed unexpectedly'
    except Exception:
        for f, data in snap.items():
            (ROOT / f).write_bytes(data)
        for f in files:
            if f not in existed:
                path = ROOT / f
                if path.exists():
                    path.unlink()
        raise
    after = {f: sha(ROOT / f) for f in files}
    return before, after, pcb_before


def validate_production():
    V.mkdir(parents=True, exist_ok=True)
    kicad_cli(['sch', 'export', 'netlist', '--format', 'kicadsexpr',
               '-o', str(V / 'production-recheck.net'), 'popcalc.kicad_sch'],
              'production-recheck-netlist', must=True, cwd=H)
    kicad_cli(['sch', 'erc', '--format', 'json', '-o', str(V / 'erc-recheck.json'),
               'popcalc.kicad_sch'], 'production-recheck-erc', must=True, cwd=H)
    sev, types = erc_summary(V / 'erc-recheck.json')
    assert sev['error'] == 0, (sev, types)
    assert 'hier_label_mismatch' not in types, types
    assert set(types) <= {'isolated_pin_label'}, types
    staged_comps, staged_nets = netlist_semantics(V / 'production.net')
    prod_comps, prod_nets = netlist_semantics(V / 'production-recheck.net')
    assert staged_comps == prod_comps, 'staged and production components differ'
    assert staged_nets == prod_nets, 'staged and production nets differ'
    assert len(prod_comps) == 269, ('production component count', len(prod_comps))
    return sev, types


def expected_refs():
    display = ['J50', 'U7', 'U9', 'L50', 'D51', 'FB1'] + \
              ['R53', 'R54', 'R55'] + ['C%d' % i for i in range(26, 33)] + \
              ['TP15', 'TP16', 'TP17']
    camera = ['J51', 'J52', 'J53', 'J55', 'J56', 'J57'] + ['U8', 'U10', 'U11'] + \
             ['R61', 'R62', 'R63', 'R64', 'R65'] + ['R%d' % i for i in range(70, 84)] + \
             ['C%d' % i for i in range(34, 46)] + ['F2', 'FB2', 'TP14']
    exam = ['J58', 'R84', 'R85', 'C47']
    rf = ['R86', 'C48', 'C49', 'J59']
    return display + camera + exam + rf


def all_reference_list():
    refs = []
    paths = [H / 'popcalc.kicad_sch'] + sorted((H / 'schematics').glob('*.kicad_sch'))
    for path in paths:
        tree = load(path)
        for sym in kids(tree, 'symbol'):
            for prop in kids(sym, 'property'):
                if str(prop[1]) == 'Reference':
                    refs.append(str(prop[2]))
    return refs


def assert_ref_census():
    counts = {}
    for ref in all_reference_list():
        counts[ref] = counts.get(ref, 0) + 1
    duplicates = {ref: n for ref, n in counts.items()
                  if n > 1 and ref != 'U1'}
    assert not duplicates, ('duplicate references', duplicates)
    assert counts.get('U1') == 3, ('U1 unit count', counts.get('U1'))
    expected = set(expected_refs())
    already = sorted(expected & set(counts))
    assert not already, ('endpoints already integrated', already)
    assert len(expected_refs()) == len(expected), 'expected refs contain duplicates'


def main(stage_only=True):
    if not stage_only:
        raise RuntimeError(
            'Production promotion is blocked: J55 is an inferred camera pinout, '
            'the display supply/mate and motor safety circuit are unqualified. '
            'Use --stage-only for review; passing ERC is not electrical approval.')
    before_pcb = sha(H / 'popcalc.kicad_pcb')
    protected = [H / 'popcalc.kicad_sch', H / 'popcalc.kicad_pro',
                 H / 'libraries/symbols/popcalc.kicad_sym',
                 *sorted((H / 'schematics').glob('*.kicad_sch'))]
    before_sources = {str(p.relative_to(ROOT)): sha(p) for p in protected}
    TMP.mkdir(parents=True, exist_ok=True)
    assert_ref_census()
    baseline_refs = baseline_components()

    make_stage()
    install_library_symbols(STAGE / 'libraries/symbols/popcalc.kicad_sym')
    install_footprint(STAGE / 'libraries/footprints/popcalc.pretty')

    # Apply only inside the stage.
    for sheet in TARGET_SCHEMATICS:
        b = Builder(sheet, STAGE / 'schematics' / (sheet + '.kicad_sch'),
                    SHEET_UUIDS[sheet])
        {'display': display, 'camera': camera, 'exam': exam,
         'processor': processor}[sheet](b)
        if sheet == 'camera':
            # Keep review notes clear of the bottom three-column passive grid.
            for obj in b.tree + b.objs:
                if tag(obj) == 'text':
                    at = one(obj, 'at')
                    if round4(at[1]) == 165.1 and float(at[2]) >= 213.36:
                        at[1] = 205.74
        b.commit()

    remove_unused_hierarchy_branches()

    staged = validate_stage(baseline_refs)
    if stage_only:
        assert before_sources == {str(p.relative_to(ROOT)): sha(p) for p in protected}
        assert sha(H / 'popcalc.kicad_pcb') == before_pcb
        V.mkdir(parents=True, exist_ok=True)
        payload = {
            'status': 'stage only - production not modified',
            'baseline_components': len(baseline_refs),
            'staged': staged,
            'production_sources_unchanged': before_sources,
            'pcb_sha256_unchanged': before_pcb,
        }
        (V / 'stage-result.json').write_text(json.dumps(payload, indent=2) + '\n',
                                             encoding='utf8')
        print(json.dumps(payload, indent=2))
        return

    before, after, pcb_hash = promote()
    sev, types = validate_production()
    assert sha(H / 'popcalc.kicad_pcb') == before_pcb == pcb_hash

    V.mkdir(parents=True, exist_ok=True)
    (V / 'protected-before.json').write_text(json.dumps(before, indent=2) + '\n',
                                             encoding='utf8')
    (V / 'protected-after.json').write_text(json.dumps(after, indent=2) + '\n',
                                            encoding='utf8')
    result = {
        'status': 'NOT PRODUCTION READY - engineering draft',
        'date': '2026-10-26',
        'sheets': TARGET_SCHEMATICS,
        'new_refs': expected_refs(),
        'staged': staged,
        'production_erc': {'severity': sev, 'types': types},
        'pcb_sha256': pcb_hash,
        'pcb_notes': 'schematics changed; PCB placement/routing/synchronization deliberately not run',
        'open_items': [
            'Seeed 114992267 15-pin FPC pinout is an inference; continuity check required',
            'HOTHMI panel contacts 1-5, tail face/thickness, VCI/IOVCC limits, LED current unqualified',
            'motor/actuator, MOTOR_VS source, endpoint sensor type, independent safety permit unqualified',
            'exact passive MPNs and production BOM metadata incomplete',
            'charging/pack protection/thermal qualification unresolved; charging stays disabled (JP1 open)',
            'RF antenna/matching/keep-out and U.FL placement unqualified',
        ],
    }
    (V / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main(stage_only='--promote' not in sys.argv)
