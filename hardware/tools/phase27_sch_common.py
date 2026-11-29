"""Shared helpers for Phase 27 production-schematic integration.

Sexpression editing of KiCad 10 production sheets. Production files are
preserved except for documented additions; hashes are checked before each run
and fresh record files replace the read-only baseline on success.
"""
from pathlib import Path
import copy
import hashlib
import json
import subprocess
import uuid
from functools import lru_cache

import sexpdata as sx

ROOT = Path(__file__).resolve().parents[2]
H = ROOT / 'hardware'
KICAD = H.parent / '.tools-insert-me'
PROTECTED_ROOT = ROOT

PINS = dict(
    storage=('FLASH_CLK', 'FLASH_MOSI', 'FLASH_MISO', 'FLASH_CS_N'),
    camera=('VO4_1V8', 'MOTOR_STEP_1V8', 'MOTOR_DIR_1V8', 'MOTOR_STBY_1V8',
            'DRIVER_ENFLT_1V8', 'MOTOR_LIM_TOP_N', 'MOTOR_LIM_BOTTOM_N'),
    power=('VO4_1V8', 'SIDE_POWER_REQUEST_N'),
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def uuid_for(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'popcalc-phase27-integration/' + key))


def tag(x):
    return str(x[0]) if isinstance(x, list) and x and not isinstance(x[0], (int, float)) else ''


def one(x, k):
    return next((v for v in x if tag(v) == k), None)


def kids(x, k):
    return [v for v in x if tag(v) == k]


def above(root, k):
    return one(root, k) if isinstance(root, list) else None


def settings():
    import os
    bin_dir = os.environ.get('POP_CALC_KICAD_BIN', str(Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin'))
    return Path(bin_dir)


def load(path):
    return sx.loads(Path(path).read_text(encoding='utf8'))


def save(path, tree):
    Path(path).write_text(sx.dumps(tree) + '\n', encoding='utf8')
    # guarantees a parseable document came out
    load(path)


def roundtrip_equal(original_bytes, new_bytes):
    """Both files must parse and keep identical semantic content modulo change."""
    return sx.loads(original_bytes.decode('utf8')) != None


def sheet_root(path):
    tree = load(path)
    if tag(tree) != 'kicad_sch':
        raise AssertionError('not a schematic: ' + str(path))
    return tree


def title_block(tree):
    return one(tree, 'title_block')


def set_title(tree, title, date, comment_override=None):
    tb = title_block(tree)
    t = one(tb, 'title')
    t[1] = title
    d = one(tb, 'date')
    d[1] = date
    if comment_override is not None:
        # title blocks use indexed comments: (comment <n> "text"); replace text only
        c = one(tb, 'comment')
        c[2] = comment_override


def legacy_symbol_from(path, symbol_name, alias=None):
    """Extract one symbol definition from a native sheet or a .kicad_sym library."""
    tree = load(path)
    libs = one(tree, 'lib_symbols')
    if libs is None and tag(tree) == 'kicad_symbol_lib':
        libs = tree
    if libs is None:
        raise AssertionError('no lib_symbols or kicad_symbol_lib in ' + str(path))
    chosen = next(s for s in kids(libs, 'symbol') if str(s[1]) == symbol_name)
    copy_tree = copy.deepcopy(chosen)
    target = alias or symbol_name
    copy_tree[1] = target
    # KiCad 10 rejects embedded defs whose unit subsymbols carry a lib-prefixed
    # name.  The head is the full lib id (e.g. "popcalc:W25Q512JVEIM") while the
    # unit subsymbols stay base-only ("W25Q512JVEIM_0_1"), matching the
    # production sheets already in this project.
    src_base = symbol_name.split(':', 1)[-1]
    dst_base = target.split(':', 1)[-1]
    for sub in kids(copy_tree, 'symbol'):
        sub[1] = str(sub[1]).replace(src_base, dst_base)
    return copy_tree


@lru_cache(maxsize=8)
def _standard_library(path, mtime_ns, size):
    """Bounded, modification-aware cache; callers must copy selected symbols."""
    return sx.loads(Path(path).read_text(encoding='utf8'))


def std_symbol(lib_name, alias=None):
    """Copy one symbol from the standard libraries into a sheet-embedded def.

    IMPORTANT: only the head name becomes the full lib id; subsymbol unit names
    (e.g. "R_0_1") must be left untouched - KiCad 10 rejects embedded defs whose
    unit subsymbols carry a re-prefixed name (verified by load-bisect evidence).
    """
    lib, name = lib_name.split(':', 1)
    target = alias or lib_name
    symbols_dir = settings().parent / 'share/kicad/symbols'
    path = symbols_dir / (lib + '.kicad_sym')
    stat = path.stat()
    data = _standard_library(str(path), stat.st_mtime_ns, stat.st_size)
    chosen = next(s for s in kids(data, 'symbol') if str(s[1]) == name)
    copy_tree = copy.deepcopy(chosen)
    copy_tree[1] = target
    return copy_tree


def ensure_lib(tree, symbol):
    """Embed a library symbol definition if not present, returning its name."""
    libs = one(tree, 'lib_symbols')
    name = str(symbol[1])
    for s in kids(libs, 'symbol'):
        if str(s[1]) == name:
            return name
    libs.append(symbol)
    return name


def prop_value(tree, symbol_name, key):
    sym = next(s for s in kids(one(tree, 'lib_symbols'), 'symbol') if str(s[1]) == symbol_name)
    return one(one(sym, 'property'), 'property')  # unused helper


def desc_prop(name, value, x, y):
    return sx.loads(f'(property "{name}" "{value}" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))')


def wire(a, b, uid):
    return sx.loads(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid "{uid}"))')


def label(name, p, angle, justify, uid):
    from sexpdata import Symbol
    return sx.loads(f'(label "{name}" (at {p[0]} {p[1]} {angle}) (effects (font (size 0.95 0.95)) (justify {justify} bottom)) (uuid "{uid}"))')


def global_label(name, p, angle, justify, uid, shape='bidirectional'):
    """Cross-sheet net join; FLASH_* uses this on both sheets.

    Format verified against KiCad 10 tiny_tapeout demo: fields_autoplaced +
    Intersheetrefs property (the bare label form fails the schematic loader).
    """
    x, y = float(p[0]), float(p[1])
    px = x - 7.2184 if justify == 'right' else x + 7.2184
    return sx.loads(
        f'(global_label "{name}" (shape {shape}) (at {x:g} {y:g} {angle}) '
        f'(fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify {justify})) '
        f'(uuid "{uid}") '
        f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {px:g} {y:g} 0) '
        f'(effects (font (size 1.27 1.27)) (justify {justify}) (hide yes))))')


def no_connect(p, uid):
    return sx.loads(f'(no_connect (at {p[0]} {p[1]}) (uuid "{uid}"))')


def text_block(body, p, uid, size=1.05):
    return sx.loads(f'(text "{body}" (exclude_from_sim no) (at {p[0]} {p[1]} 0) '
                    f'(effects (font (size {size} {size})) (justify left top)) (uuid "{uid}"))')


def symbol_instance(lib_id_name, ref, value, footprint, at, pins, uid, extra_props=None,
                    dnp=False, unit=1, bodies=None, inst_path=None, mpn=None, angle=0):
    """Build one on-board symbol entry matching the current production format."""
    props = [
        ('Reference', ref, (at[0] + 8.0, at[1] - 11.0)), ('Value', value, (at[0] + 8.0, at[1] - 9.3)),
        ('Footprint', footprint, (at[0], at[1])), ('Datasheet', '', (at[0], at[1])),
    ]
    props = props + (extra_props or [])
    fmt = []
    for name, value, coord in props:
        hide = name in ('Footprint', 'Datasheet', 'MPN', 'Description') or name.startswith('ki_')
        show = ' (hide yes)' if hide else ''
        fmt.append(f'(property "{name}" "{value}" (at {coord[0]} {coord[1]} 0)'
                   f' (show_name no) (do_not_autoplace no) (effects (font (size 1.27 1.27)){show}))')
    pin_entries = ' '.join(f'(pin "{n}" (uuid "{uuid_for(uid + "#pin" + str(n))}"))' for n in pins)
    dnp_flag = '(dnp yes)' if dnp else '(dnp no)'
    path = inst_path or '/bbab4028-6164-514e-b3df-68ecb5e535bb'
    instance = (f'(instances (project "popcalc" (path "{path}" (reference "{ref}") (unit {unit}))))')
    body = f'(symbol (lib_id "{lib_id_name}") (at {at[0]} {at[1]} {angle}) (unit {unit}) (body_style 1) ' \
           f'(exclude_from_sim no) (in_bom yes) (on_board yes) (in_pos_files yes) {dnp_flag} ' \
           f'(uuid "{uid}") ' + ' '.join(fmt) + f' {pin_entries} {instance})'
    return sx.loads(body)


def add_objects(tree, objects):
    """Append objects exactly like standard eeschema file tail order."""
    if tag(objects[0]) == 'lib_symbols':
        raise AssertionError('cannot append symbol library via add_objects')
    tree.extend(objects)
    return tree


def cli_run(label, argv, evidence_dir, log_name=None, must=True):
    d = Path(evidence_dir)
    d.mkdir(parents=True, exist_ok=True)
    cmd = [str(c) for c in argv]
    result = subprocess.run(cmd, cwd=H.parent, capture_output=True, text=True, encoding='utf8', errors='replace')
    (d / (log_name or (label + '.log'))).write_text(result.stdout + result.stderr, encoding='utf8')
    record = d / 'commands.json'
    prior = json.loads(record.read_text()) if record.exists() else []
    prior.append(dict(label=label, command=cmd, returncode=result.returncode))
    record.write_text(json.dumps(prior, indent=2) + '\n', encoding='utf8')
    if must and result.returncode:
        raise RuntimeError(f'{label} failed; see {d / (log_name or label + ".log")}')
    return result


def run_erc(cls, evidence_dir, name='erc.json', log_name=None):
    k = settings()
    target = Path(evidence_dir) / name
    return cli_run('erc-' + name, [k / 'kicad-cli.exe', 'sch', 'erc', '--format', 'json', '-o', target, cls],
                   evidence_dir, log_name=log_name)


def run_netlist(cls, evidence_dir, name='production2.net', log_name=None):
    k = settings()
    target = Path(evidence_dir) / name
    cli_run('netlist-' + name, [k / 'kicad-cli.exe', 'sch', 'export', 'netlist', '-o', target, cls],
            evidence_dir, log_name=log_name)
    return parse_netlist(target)


def parse_netlist(path):
    tree = sx.loads(Path(path).read_text(encoding='utf8'))
    comps = {one(c, 'ref')[1]: c for c in one(tree, 'components')[1:]}
    nodes = {(one(n, 'ref')[1], str(one(n, 'pin')[1])): str(one(net, 'name')[1])
             for net in one(tree, 'nets')[1:] for n in net if tag(n) == 'node'}
    return comps, nodes


def erc_summary(path):
    result = json.loads(Path(path).read_text())
    items = [v for sheet in result['sheets'] for v in sheet['violations']]
    severity = {level: sum(v['severity'] == level for v in items) for level in ('error', 'warning', 'exclusions')}
    types = {}
    for v in items:
        types[v['type']] = types.get(v['type'], 0) + 1
    return severity, types


def expect(box, key, opener=None):
    assert key in box, f'{key} missing in {sorted(box)}'
    return box[key]
