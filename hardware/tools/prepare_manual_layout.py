"""Source-bound manual-layout handoff. Never route or select unverified parts.

Run with system Python, then --apply after reviewing the generated report.
Backups and working evidence are stored on D: to conserve the system disk.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
H = ROOT / 'hardware'
OUT = Path(os.environ.get('POP_CALC_MANUAL_OUT', 'D:/popcalc-offload/manual-layout-handoff-20261026'))
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, obj):
    p.write_text(json.dumps(obj, indent=2) + '\n', encoding='utf8')


def native():
    import pcbnew as pcb
    plan = json.loads((OUT / 'plan.json').read_text(encoding='utf8'))
    board = pcb.LoadBoard(str(OUT / 'before/hardware/popcalc.kicad_pcb'))
    assert board.GetCopperLayerCount() == 4
    assert not list(board.GetTracks()) and not list(board.Zones())
    edges = lambda b: sorted((int(d.GetShape()), d.GetStart().x, d.GetStart().y,
                             d.GetEnd().x, d.GetEnd().y, d.GetWidth())
                            for d in b.GetDrawings() if d.GetLayer() == pcb.Edge_Cuts)
    original_edges = edges(board)
    original_stack = board.GetDesignSettings().GetBoardThickness()
    present = {f.GetReference(): f for f in board.GetFootprints()}
    assert len(present) == len(list(board.GetFootprints()))
    assert set(present) <= set(plan['components'])
    assigned = {r: c for r, c in plan['components'].items() if c['footprint']}
    added, moved_keys, staged, net_changes, flipped = [], [], [], [], []
    for name in sorted({n for c in assigned.values() for n in c['pins'].values()}):
        if not board.FindNet(name):
            board.Add(pcb.NETINFO_ITEM(board, name))
    for ref, c in sorted(assigned.items()):
        if ref not in present:
            lib, name = c['footprint'].split(':', 1)
            directory = H / 'libraries/footprints/popcalc.pretty' if lib == 'popcalc' else K.parent / 'share/kicad/footprints' / (lib + '.pretty')
            f = pcb.FootprintLoad(str(directory), name)
            assert f, (ref, c['footprint'])
            f.SetReference(ref)
            f.SetFPID(pcb.LIB_ID(lib, name))
            board.Add(f)
            present[ref] = f
            added.append(ref)
        f = present[ref]
        assert f.GetFPIDAsString() == c['footprint'], ('Unreviewed footprint replacement', ref)
        if f.GetLayer() != pcb.F_Cu:
            assert ref not in plan['keys'], ('Fixed key side changed', ref)
            f.Flip(f.GetPosition(), False)
            flipped.append(ref)
        assert f.GetLayer() == pcb.F_Cu
        f.SetValue(c['value'])
        f.SetPath(pcb.KIID_PATH(c['path']))
        for key, value in c['fields'].items():
            fresh = not f.HasField(key)
            f.SetField(key, value)
            if fresh:
                f.GetField(key).SetVisible(False)
        numbers = {p.GetNumber() for p in f.Pads()}
        assert set(c['pins']) <= numbers, (ref, 'Missing symbol terminal')
        assert not numbers - set(c['pins']) - {''}, (ref, 'Unmapped pad')
        for p in f.Pads():
            if not p.GetNumber():
                assert p.GetNetCode() == 0
                continue
            name = c['pins'][p.GetNumber()]
            if p.GetNetname() != name:
                net_changes.append([ref, p.GetNumber(), p.GetNetname(), name])
            p.SetNet(board.FindNet(name))
        if ref in plan['keys']:
            row = plan['keys'][ref]
            target = pcb.VECTOR2I(pcb.FromMM(float(row['target_pcb_x_mm'])), pcb.FromMM(float(row['target_pcb_y_mm'])))
            if f.GetPosition() != target:
                moved_keys.append(ref)
                f.Move(target - f.GetPosition())
            f.SetLocked(True)
        else:
            # Deliberately unplaced: the owner will choose actual placement.
            i = len(staged)
            target = pcb.VECTOR2I(pcb.FromMM(210 + 50 * (i % 8)), pcb.FromMM(30 + 50 * (i // 8)))
            f.Move(target - f.GetPosition())
            f.SetLocked(False)
            staged.append(ref)
    target = OUT / 'popcalc.kicad_pcb'
    assert pcb.SaveBoard(str(target), board)
    saved = pcb.LoadBoard(str(target))
    assert edges(saved) == original_edges
    assert saved.GetCopperLayerCount() == 4
    assert saved.GetDesignSettings().GetBoardThickness() == original_stack
    assert not list(saved.GetTracks()) and not list(saved.Zones())
    fps = {f.GetReference(): f for f in saved.GetFootprints()}
    assert set(fps) == set(assigned) and len(fps) == len(list(saved.GetFootprints()))
    rows = []
    for ref, c in sorted(assigned.items()):
        f = fps[ref]
        assert f.GetFPIDAsString() == c['footprint'] and f.GetValue() == c['value']
        assert f.GetPath().AsString() == c['path']
        assert f.GetLayer() == pcb.F_Cu
        assert f.IsLocked() == (ref in plan['keys'])
        for p in f.Pads():
            if p.GetNumber():
                assert p.GetNetname() == c['pins'][p.GetNumber()], (ref, p.GetNumber())
        if ref in plan['keys']:
            key = plan['keys'][ref]
            assert abs(pcb.ToMM(f.GetPosition().x) - float(key['target_pcb_x_mm'])) < 1e-6
            assert abs(pcb.ToMM(f.GetPosition().y) - float(key['target_pcb_y_mm'])) < 1e-6
            assert abs(f.GetOrientationDegrees() - float(key['orientation_deg_preserve'])) < 1e-6
        else:
            assert pcb.ToMM(f.GetPosition().x) >= 210
        rows.append(dict(reference=ref, footprint=c['footprint'], value=c['value'],
                         x_mm=pcb.ToMM(f.GetPosition().x), y_mm=pcb.ToMM(f.GetPosition().y),
                         rotation_deg=f.GetOrientationDegrees(), locked=f.IsLocked(),
                         role='FIXED KEY' if ref in plan['keys'] else 'STAGED FOR MANUAL PLACEMENT'))
    with (OUT / 'placement.csv').open('w', newline='', encoding='utf8') as out:
        w = csv.DictWriter(out, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    write(OUT / 'native.json', dict(kicad=pcb.GetBuildVersion(), footprint_count=len(fps),
          added=added, moved_keys=moved_keys, locked_keys=49, staged=staged, moved_to_front=flipped,
          unresolved={r: c for r, c in plan['components'].items() if not c['footprint']},
          pad_net_updates=net_changes, all_smt_front=True, outline_preserved=True,
          copper_layers=4, thickness_mm=pcb.ToMM(original_stack), tracks=0, vias=0, copper_zones=0,
          output_sha256=sha(target), physical_verified=False))


def main():
    import sexpdata as sx
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    cli = K / 'kicad-cli.exe'
    def run(label, command):
        p = subprocess.run([str(x) for x in command], capture_output=True, text=True, encoding='utf8', errors='replace', cwd=ROOT)
        (OUT / (label + '.log')).write_text(p.stdout + p.stderr, encoding='utf8')
        assert p.returncode == 0, (label, p.stderr)
    if not (OUT / 'plan.json').exists():
        sources = [H / 'popcalc.kicad_pcb', H / 'popcalc.kicad_sch', H / 'popcalc.kicad_pro',
                   H / 'popcalc.kicad_dru', *sorted((H / 'schematics').glob('*.kicad_sch'))]
        hashes = {}
        for p in sources:
            rel = p.relative_to(ROOT)
            dest = OUT / 'before' / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            hashes[rel.as_posix()] = sha(p)
        run('netlist', [cli, 'sch', 'export', 'netlist', '-o', OUT / 'production.net', H / 'popcalc.kicad_sch'])
        tag = lambda x: str(x[0]) if isinstance(x, list) and x else ''
        one = lambda x, k: next(v for v in x if tag(v) == k)
        net = sx.loads((OUT / 'production.net').read_text(encoding='utf8'))
        root_id = one(sx.loads((H / 'popcalc.kicad_sch').read_text(encoding='utf8')), 'uuid')[1]
        comps = {}
        for c in one(net, 'components')[1:]:
            fields = {one(f, 'name')[1]: f[2] if len(f) > 2 else '' for f in one(c, 'fields')[1:]}
            ref = one(c, 'ref')[1]
            comps[ref] = dict(value=one(c, 'value')[1], footprint=next((v[1] for v in c if tag(v) == 'footprint'), ''),
                fields={k: v for k, v in fields.items() if k in ['MPN','Manufacturer','Datasheet','Description']},
                path='/' + root_id + one(one(c, 'sheetpath'), 'tstamps')[1] + one(c, 'tstamps')[1], pins={})
        for n in one(net, 'nets')[1:]:
            name = one(n, 'name')[1]
            for pin in n:
                if tag(pin) == 'node':
                    comps[one(pin, 'ref')[1]]['pins'][str(one(pin, 'pin')[1])] = name
        with (H / 'validation/phase27/keyboard-move-proposal.csv').open(newline='', encoding='utf8') as f:
            keys = {r['switch']: r for r in csv.DictReader(f)}
        assert len(keys) == 49 and len(comps) >= 198
        write(OUT / 'plan.json', dict(sources=hashes, components=comps, keys=keys))
    plan = json.loads((OUT / 'plan.json').read_text(encoding='utf8'))
    if not (OUT / 'native.json').exists():
        assert all(sha(ROOT / n) == d for n, d in plan['sources'].items())
        run('native', [K / 'python.exe', Path(__file__), '--native'])
    report = json.loads((OUT / 'native.json').read_text(encoding='utf8'))
    assert sha(OUT / 'popcalc.kicad_pcb') == report['output_sha256']
    for name, digest in plan['sources'].items():
        if name == 'hardware/popcalc.kicad_pcb' and sha(ROOT / name) == report['output_sha256']:
            continue
        note = OUT / 'schematic-note-correction.json'
        if name == 'hardware/popcalc.kicad_sch' and note.exists():
            correction = json.loads(note.read_text(encoding='utf8'))
            if digest == correction['before_sha256'] and sha(ROOT / name) == correction['after_sha256']:
                continue
        assert sha(ROOT / name) == digest, ('Source changed; review before applying', name)
    if args.apply:
        shutil.copy2(OUT / 'popcalc.kicad_pcb', H / 'popcalc.kicad_pcb')
        assert sha(H / 'popcalc.kicad_pcb') == report['output_sha256']
        write(OUT / 'applied.json', dict(board_sha256=report['output_sha256'], schematic_changed=False,
              routing_created=False, authorization='Owner requested schematic, footprints, fixed footprints and outline for manual placement/routing'))
    print(json.dumps({k: report[k] for k in ['footprint_count','added','moved_keys','locked_keys','outline_preserved','tracks','vias','copper_zones']}, indent=2))


if __name__ == '__main__':
    if '--native' in sys.argv:
        native()
    else:
        main()
