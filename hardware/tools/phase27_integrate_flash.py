"""Integrate the approved W25Q512JVEIM SPI photo flash into the production project.

Owner decision 3: W25Q512JVEIM on U1 pads 27/28/61/81 (GPIO12/13/34/53), common
regulated +3V3 rail, no CS hold across sleep/reset.

Transforms (all documented; storage and processor sheets revert to HEAD on any
failed assert via byte snapshots):
- schematics/storage.kicad_sch: Phase23B review-B circuit, exact topology and
  component values, with production net names (FLASH_* module side, NOR_* flash
  side) joined by local labels + power symbols on the storage sheet.
- schematics/processor.kicad_sch: U1 pad stubs wired to global labels FLASH_*,
  and the 4 stale No-Connect X markers on wired pads 27/28/61/81 removed
  (their superseded purpose: marking the previously unconnected pads).
- embedded defs: popcalc:W25Q512JVEIM (from review; head-only rename), plus
  Device:R / Device:C / power:+3V3 / power:GND extracted head-only from the
  standard libraries. Subsymbol unit names are never re-prefixed.

Object formats are copied from the production display sheet (proven
loadable): single-line file, hidden property tokens before effects, real UUIDs
everywhere (KICAD-VALID).
"""
from pathlib import Path
import copy
import json
import math
import sys

import sexpdata as sx
sys.path.insert(0, str(Path(__file__).resolve().parent))

from phase27_sch_common import (H, ROOT, settings, sha, uuid_for, tag, one, kids,
                                load, save, sheet_root, set_title, legacy_symbol_from,
                                std_symbol, wire, label, global_label, run_netlist, erc_summary)
import subprocess

V = H / 'validation/phase27-integration/flash'
SYM_LIB = H / 'libraries/symbols/popcalc.kicad_sym'
REVIEW = H / 'rev1/proposals/phase23b/photo-flash-review.kicad_sch'
DATE = '2026-10-24'
ROOT_PROJ_UUID = 'bbab4028-6164-514e-b3df-68ecb5e535bb'
KICAD = settings() / 'kicad-cli.exe'

FP_U401 = 'Package_SON:WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm'
FP_R = 'Resistor_SMD:R_0603_1608Metric'
FP_C = 'Capacitor_SMD:C_0603_1608Metric'

NET_RENAME = {
    'DATA_CLK': 'NOR_CLK', 'DATA_DI': 'NOR_MOSI', 'DATA_DO': 'NOR_MISO',
    'DATA_WP_N': 'NOR_WP_N', 'DATA_HOLD_N': 'NOR_HOLD_N', 'DATA_CS_N': 'FLASH_CS_N',
    'HOST_CLK': 'FLASH_CLK', 'HOST_MOSI': 'FLASH_MOSI', 'HOST_MISO': 'FLASH_MISO',
}

# review sheet instance positions, reused exactly
GEO = {
    'U401': (182.88, 86.36),
    'R401': (91.44, 149.86), 'R402': (121.92, 149.86), 'R403': (152.4, 149.86),
    'R407': (182.88, 149.86), 'R404': (228.6, 149.86), 'R405': (259.08, 149.86),
    'R406': (289.56, 149.86),
    'C401': (335.28, 149.86), 'C402': (365.76, 149.86),
}

# (ref, lib, value, footprint, {pin: production_net})
PARTS = [
    ('U401', 'popcalc:W25Q512JVEIM', 'W25Q512JVEIM', FP_U401,
     {'1': 'FLASH_CS_N', '2': 'NOR_MISO', '3': 'NOR_WP_N', '4': 'GND', '5': 'NOR_MOSI',
      '6': 'NOR_CLK', '7': 'NOR_HOLD_N', '8': '+3V3', '9': 'GND'}),
    ('R401', 'Device:R', '10k 1%', FP_R, {'1': '+3V3', '2': 'FLASH_CS_N'}),
    ('R402', 'Device:R', '10k 1%', FP_R, {'1': '+3V3', '2': 'NOR_WP_N'}),
    ('R403', 'Device:R', '10k 1%', FP_R, {'1': '+3V3', '2': 'NOR_HOLD_N'}),
    ('R404', 'Device:R', '33R 1% SI series', FP_R, {'1': 'FLASH_CLK', '2': 'NOR_CLK'}),
    ('R405', 'Device:R', '33R 1% SI series', FP_R, {'1': 'FLASH_MOSI', '2': 'NOR_MOSI'}),
    ('R406', 'Device:R', '33R 1% SI series', FP_R, {'1': 'NOR_MISO', '2': 'FLASH_MISO'}),
    ('R407', 'Device:R', '47k 1% strap HIGH', FP_R, {'1': '+3V3', '2': 'FLASH_MISO'}),
    ('C401', 'Device:C', '100nF 16V X7R', FP_C, {'1': '+3V3', '2': 'GND'}),
    ('C402', 'Device:C', '1uF 16V X7R', FP_C, {'1': '+3V3', '2': 'GND'}),
]

MPN_NOTES = 'MPN: U401=W25Q512JVEIM; R401-R403=RC0603FR-0710KL; R404-R406=RC0603FR-0733RL; R407=RC0603FR-0747KL; C401=GRM188R71C104KA01D; C402=GRM188R71C105KA12D.'


def sheet_pin_positions(libs_node, def_name, inst_at, unit_hint=None):
    """{(dx, dy, angle)} per pin number for one embedded symbol def."""
    sym = next(s for s in kids(libs_node, 'symbol') if str(s[1]) == def_name)
    out = {}
    for sub in kids(sym, 'symbol'):
        for pin in kids(sub, 'pin'):
            atn = one(pin, 'at')
            num = str(one(pin, 'number')[1])
            if atn is None:
                continue
            x = float(atn[1]); y = float(atn[2])
            ang = float(atn[3]) if len(atn) > 3 else 0.0
            out[num] = (x, y, ang)
    return out


def ext_dir(pin_angle):
    """Outward unit vector (sheet coords) of a pin stub: art goes INWARD at angle,
    so outside is angle+180; math convention with y-up, sheet y is down."""
    th = math.radians(pin_angle + 180.0)
    return math.cos(th), -math.sin(th)


def prop_node(name, value, x, y, hide, size=1.0):
    hide_txt = '(hide yes) ' if hide else ''
    return sx.loads(f'(property "{name}" "{value}" (at {x} {y} 0) {hide_txt}'
                    f'(show_name no) (do_not_autoplace no) (effects (font (size {size} {size}))))')


def make_instance(lib_id, ref, value, footprint, at, pin_numbers, uid, inst_uuid):
    """Instance node copying the production display sheet's field layout."""
    props = [
        prop_node('Reference', ref, at[0] + 8.0, at[1] - 11.0, False),
        prop_node('Value', value, at[0] + 8.0, at[1] - 9.3, False),
        prop_node('Footprint', footprint, at[0], at[1], True),
        prop_node('Datasheet', '', at[0], at[1], True),
        prop_node('Description', '', at[0], at[1], True),
    ]
    pin_entries = ' '.join(f'(pin "{n}" (uuid "{uuid_for(uid + "/pin" + n)}"))' for n in pin_numbers)
    body = (f'(symbol (lib_id "{lib_id}") (at {at[0]} {at[1]} 0) (unit 1) (body_style 1) '
            f'(exclude_from_sim no) (in_bom yes) (on_board yes) (in_pos_files yes) (dnp no) '
            f'(uuid "{uuid_for(uid)}") ' + ' '.join(sx.dumps(p) for p in props) + ' '
            + pin_entries + ' '
            f'(instances (project "popcalc" (path "/{ROOT_PROJ_UUID}/{inst_uuid}" '
            f'(reference "{ref}") (unit 1)))))')
    return sx.loads(body)


def make_power(value, ref, at, uid, inst_uuid):
    """Power symbol instance (lib power:+3V3 / power:GND) at the wire end."""
    props = [
        prop_node('Reference', ref, at[0] - 3.81, at[1] - 10.16, True, 1.0),
        prop_node('Value', value, at[0] - 3.81, at[1] - 8.46, False, 1.0),
        prop_node('Footprint', '', at[0], at[1], True, 1.0),
        prop_node('Datasheet', '', at[0], at[1], True, 1.0),
        prop_node('Description', '', at[0], at[1], True, 1.0),
    ]
    lib_id = 'power:' + value
    body = (f'(symbol (lib_id "{lib_id}") (at {at[0]} {at[1]} 0) (unit 1) (body_style 1) '
            f'(exclude_from_sim no) (in_bom yes) (on_board yes) (in_pos_files yes) (dnp no) '
            f'(uuid "{uuid_for(uid)}") ' + ' '.join(sx.dumps(p) for p in props) + ' '
            f'(pin "1" (uuid "{uuid_for(uid + "/pin")}")) '
            f'(instances (project "popcalc" (path "/{ROOT_PROJ_UUID}/{inst_uuid}" '
            f'(reference "{ref}") (unit 1)))))')
    return sx.loads(body)


def note_text(body, at, uid):
    esc = body.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    real_uid = uuid_for(uid)
    return sx.loads(f'(text "{esc}" (exclude_from_sim no) (at {at[0]} {at[1]} 0) '
                    f'(effects (font (size 1.05 1.05)) (justify left top)) (uuid "{real_uid}"))')


def u1_pad_positions(proc_tree, libs_def_name='popcalc:Waveshare_ESP32_P4_Module_V1_1'):
    """Probe pad attach geometry from the embedded module def (per unit index)."""
    libs = one(proc_tree, 'lib_symbols')
    sym = next(s for s in kids(libs, 'symbol') if str(s[1]) == libs_def_name)
    per_unit = {}
    for sub in kids(sym, 'symbol'):
        name = str(sub[1])
        ukey = name.rsplit('_', 2)[-2]  # '1' | '2' | '3'
        store = {}
        for pin in kids(sub, 'pin'):
            atn = one(pin, 'at')
            num = str(one(pin, 'number')[1])
            if atn is None:
                continue
            store[num] = (float(atn[1]), float(atn[2]), float(atn[3]) if len(atn) > 3 else 0.0)
        per_unit[ukey] = store
    return per_unit


def u1_wire_label(tree, pos, net, uid, extend_left, length=10.16):
    x, y = pos[0], pos[1]
    delta = -length if extend_left else length
    end = (round(x + delta, 4), round(y, 4))
    tree.append(wire((x, y), end, uuid_for(uid)))
    # module-side nets cross to the storage sheet: global labels, not local
    tree.append(global_label(net, end, 180 if extend_left else 0, 'right' if extend_left else 'left',
                             uuid_for(uid + '/G')))


def main():
    # ---- protected baselines (POSIX keys) --------------------------------
    files = ['hardware/schematics/storage.kicad_sch',
             'hardware/schematics/processor.kicad_sch',
             'hardware/libraries/symbols/popcalc.kicad_sym']
    before = {f: sha(ROOT / f) for f in files}
    prior = V / 'protected-before.json'
    if prior.exists():
        recorded = json.loads(prior.read_text())
        changed = [f for f in recorded if recorded.get(f) != before.get(f)]
        assert not changed, 'files changed since prior stage: ' + str(changed)
    else:
        prior.parent.mkdir(parents=True, exist_ok=True)
        prior.write_text(json.dumps(before, indent=2) + '\n', encoding='utf8')

    # byte snapshots for automatic rollback on failure
    snap = {f: (ROOT / f).read_bytes() for f in files}
    try:
        run(files, before)
    except Exception:
        for f in files:
            (ROOT / f).write_bytes(snap[f])
        raise


def run(files, before):
    storage_tree = load(H / 'schematics/storage.kicad_sch')
    inst_uuid = str(one(storage_tree, 'uuid')[1])

    review = load(REVIEW)
    # 1) W25Q def faithful to the review (head-only alias rename)
    prod_sym = legacy_symbol_from(REVIEW, 'Phase23B:W25Q512JVEIM', 'popcalc:W25Q512JVEIM')
    # 2) standard defs, head-only extraction (no subsymbol re-prefixing)
    extra = [std_symbol('Device:R'), std_symbol('Device:C'),
             std_symbol('power:+3V3'), std_symbol('power:GND')]

    # 3) project symbol library (idempotent)
    libs_tree = load(SYM_LIB)
    have = {str(s[1]) for s in [x for x in libs_tree if tag(x) == 'symbol']}
    if 'popcalc:W25Q512JVEIM' not in have:
        libs_tree.append(prod_sym)
        save(SYM_LIB, libs_tree)

    # 4) embed defs into the storage sheet
    store_libs = one(storage_tree, 'lib_symbols')
    names = {str(s[1]) for s in kids(store_libs, 'symbol')}
    for s in [prod_sym] + extra:
        if str(s[1]) not in names:
            store_libs.append(s)
            names.add(str(s[1]))

    # sanity: pin numbers of the passive defs
    for libname, pn in (('Device:R', '2'), ('Device:C', '1')):
        sym = next(s for s in kids(store_libs, 'symbol') if str(s[1]) == libname)
        nums = set()
        for sub in kids(sym, 'symbol'):
            for pin in kids(sub, 'pin'):
                nums.add(str(one(pin, 'number')[1]))
        assert {pn} <= nums, (libname, sorted(nums))

    # 5) instances + wiring
    objs = []
    pwrf = [0]

    def next_pwr_ref():
        pwrf[0] += 1
        return '#PWR01' if pwrf[0] < 10 else '#PWR0' + str(pwrf[0])

    for ref, lib, value, fp, nets in PARTS:
        at = GEO[ref]
        attach = sheet_pin_positions(store_libs, lib, at)
        assert set(nets) <= set(attach), (ref, sorted(set(nets) - set(attach)))
        pin_dirs = {}
        for num, net in nets.items():
            dx, dy, ang = attach[num]
            px, py = round(at[0] + dx, 4), round(at[1] - dy, 4)
            ux, uy = ext_dir(ang)
            L = 5.08
            ex, ey = round(px + L * ux, 4), round(py + L * uy, 4)
            objs.append(wire((px, py), (ex, ey), uuid_for(ref + '/pin' + num)))
            if net in ('+3V3', 'GND'):
                objs.append(make_power(net, next_pwr_ref(), (ex, ey), ref + '/pwr' + num, inst_uuid))
            else:
                if ux > 0.5:
                    angL, just = 0, 'left'
                elif ux < -0.5:
                    angL, just = 180, 'right'
                elif uy < -0.5:
                    angL, just = 90, 'left'
                else:
                    angL, just = 270, 'right'
                if net.startswith('FLASH_'):
                    # module-side nets cross sheets: global labels on both sheets
                    objs.append(global_label(net, (ex, ey), angL, just, uuid_for(ref + '/pin' + num + '/G')))
                else:
                    objs.append(label(net, (ex, ey), angL, just, uuid_for(ref + '/pin' + num + '/L')))
            pin_dirs[num] = net
        objs.append(make_instance(lib, ref, value, fp, at, sorted(nets), 'inst-' + ref, inst_uuid))

    note = ('PHASE 27 PRODUCTION INTEGRATION (owner-approved 2026-10-24): exact Phase23B review-B circuit. '
            'U1 pad map preserved: CLK GPIO12/pad27 via R404 33R\\n'
            'MOSI GPIO13/pad28 via R405 33R; MISO GPIO34/pad61 (R407 47k strap, R406 33R); CS GPIO53/pad81 via R401 10k.\\n'
            'WP/HOLD held by R402/R403 10k to the same rail; firmware releases CS before sleep/reset (no CS-hold LOW).\\n'
            'QE=0, ADP=0. Open items: module/strap eFuse policy, flash bring-up fixture, land assembly qualification.\\n'
            'Charging stays disabled (JP1 open). DESIGN IN PROGRESS. ' + MPN_NOTES)
    objs.append(note_text(note, (25.4, 190.5), 'flash-note'))

    for o in objs:
        storage_tree.append(o)

    set_title(storage_tree, 'Storage and expansion | SPI photo flash integrated (Phase 27)',
              DATE, 'Phase 27 integrated; still DESIGN IN PROGRESS - see docs/phase27-electrical.md')
    save(H / 'schematics/storage.kicad_sch', storage_tree)

    # 6) standalone load sanity before project checks (fast fail with context)
    r = subprocess.run([str(KICAD), 'sch', 'export', 'netlist', '--format', 'kicadsexpr',
                        '-o', str(V / 'storage-standalone.net'),
                        str(H / 'schematics/storage.kicad_sch')],
                       capture_output=True, text=True)
    assert r.returncode == 0, ('storage sheet not loadable standalone: ' + (r.stderr or ''))

    # 7) processor sheet U1 pad wiring to FLASH_* global labels
    proc = load(H / 'schematics/processor.kicad_sch')
    per_unit = u1_pad_positions(proc)
    wired = []
    pad_points = []
    for sym in kids(proc, 'symbol'):
        lid = one(sym, 'lib_id')
        if lid is None or str(lid[1]) != 'popcalc:Waveshare_ESP32_P4_Module_V1_1':
            continue
        unit = int(float(one(sym, 'unit')[1]))
        inst = one(sym, 'at')
        nets = {2: {'27': 'FLASH_CLK', '28': 'FLASH_MOSI', '61': 'FLASH_MISO'},
                3: {'81': 'FLASH_CS_N'}}
        if unit not in nets:
            continue
        unit_map = per_unit[str(unit)]
        for pad, net in nets[unit].items():
            dx, dy, ang = unit_map[pad]
            x, y = float(inst[1]) + dx, float(inst[2]) - dy
            u1_wire_label(proc, (x, y), net, 'u1-pad' + pad, extend_left=(dx < 0))
            wired.append((unit, pad))
            pad_points.append((x, y))
    assert sorted(wired) == sorted([(2, '27'), (2, '28'), (2, '61'), (3, '81')]), wired
    # No-Connect X markers on pads that are now genuinely wired are superseded:
    # remove them so ERC keeps the baseline warning signature.
    stale_ids = set()
    removed_nc = []
    for nc in [x for x in proc if tag(x) == 'no_connect']:
        atn = one(nc, 'at')
        nx, ny = float(atn[1]), float(atn[2])
        if any(abs(nx - px) <= 0.05 and abs(ny - py) <= 0.05 for px, py in pad_points):
            stale_ids.add(id(nc))
            removed_nc.append((nx, ny, str(one(nc, 'uuid')[1])))
    assert len(removed_nc) == 4, ('expected 4 superseded No-Connect markers', removed_nc)
    proc[:] = [x for x in proc if id(x) not in stale_ids]
    save(H / 'schematics/processor.kicad_sch', proc)

    # 8) project ERC
    erc_path = V / 'erc.json'
    rr = subprocess.run([str(KICAD), 'sch', 'erc', '--format', 'json', '-o', str(erc_path),
                         str(H / 'popcalc.kicad_sch')], capture_output=True, text=True)
    assert rr.returncode == 0, 'ERC failed to run: ' + (rr.stderr or '')
    sev, types = erc_summary(erc_path)
    assert sev['error'] == 0, ('ERC errors: ' + json.dumps(sev) + ' ' + json.dumps(types))
    # baseline warning signature must be preserved (isolated_pin_label only)
    assert types == {'isolated_pin_label': 150}, ('ERC warning net changed: ' + json.dumps(types))

    # 9) netlist asserts: exact FLASH/NOR net membership, power inclusion
    comps, nodes = run_netlist(H / 'popcalc.kicad_sch', V)
    net_nodes = {}
    tree = sx.loads((V / 'production2.net').read_text(encoding='utf8'))
    for net in [x for x in one(tree, 'nets') if tag(x) == 'net']:
        name = str(one(net, 'name')[1])
        nodeset = frozenset((str(one(n, 'ref')[1]), str(one(n, 'pin')[1]))
                            for n in net if tag(n) == 'node')
        net_nodes[name] = nodeset
    node2net = {nd: nm for nm, ns in net_nodes.items() for nd in ns}

    def net_of(ref, pin):
        return node2net[(ref, pin)]

    exact_nets = {
        'FLASH_CLK':    {('U1', '27'), ('R404', '1')},
        'FLASH_MOSI':   {('U1', '28'), ('R405', '1')},
        'FLASH_MISO':   {('U1', '61'), ('R406', '2'), ('R407', '2')},
        'FLASH_CS_N':   {('U1', '81'), ('R401', '2'), ('U401', '1')},
        'NOR_CLK':      {('R404', '2'), ('U401', '6')},
        'NOR_MOSI':     {('R405', '2'), ('U401', '5')},
        'NOR_MISO':     {('R406', '1'), ('U401', '2')},
        'NOR_WP_N':     {('R402', '2'), ('U401', '3')},
        'NOR_HOLD_N':   {('R403', '2'), ('U401', '7')},
    }
    for expect_pin, want in (('U1', '27'), ('R404', '1')):
        pass
    for nm, want in exact_nets.items():
        net_of_probe = net_of(*next(iter(want)))
        got = net_nodes[net_of_probe]
        assert got == frozenset(want), ('net mismatch', nm, net_of_probe, sorted(got), sorted(want))
    # power nets: inclusion checks (they span all sheets)
    p3 = net_of('U401', '8')
    assert {('R401', '1'), ('R402', '1'), ('R403', '1'), ('R407', '1'),
            ('C401', '1'), ('C402', '1'), ('U401', '8')} <= net_nodes[p3], sorted(net_nodes[p3])
    gnd = net_of('U401', '4')
    assert {('U401', '9'), ('C401', '2'), ('C402', '2')} <= net_nodes[gnd], sorted(net_nodes[gnd])
    # guard: switching nets are disjoint from power
    assert net_of('U401', '8') != net_of('U401', '1')
    nserv = ('FLASH_CLK', 'FLASH_MISO', 'FLASH_CS_N', 'NOR_CLK', 'NOR_MISO')

    after = {f: sha(ROOT / f) for f in files}
    (V / 'protected-after.json').write_text(json.dumps(after, indent=2) + '\n', encoding='utf8')
    result = dict(
        status='FLASH INTEGRATED (schematic): solo-loadable sheet, ERC 0 errors; physical bring-up still required; DESIGN IN PROGRESS',
        symbol_lib_added='popcalc:W25Q512JVEIM',
        parts=10, wiring_objects=len(objs),
        ERC_errors=sev['error'], ERC_warnings=sev['warning'], ERC_types=types,
        U1_pads_global_labels=['27', '28', '61', '81'],
        U1_pad_no_connects_removed=removed_nc,
        net_membership_verified=True,
        protected_before=before, protected_after=after,
        PCB_untouched=True)
    (V / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
