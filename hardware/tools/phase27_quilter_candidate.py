"""Read-only gate for a downloaded Quilter candidate; never adopt it automatically.

Checks the actual submitted 189-part input, not the incomplete canonical PCB.
Native DRC uses a separate copy with canonical project/custom rules restored.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import sexpdata as sx

ROOT = Path(__file__).resolve().parents[2]
BASE = Path('D:/popcalc-offload/phase27-quilter-sync-flash-series')
INPUT = BASE / 'upload-annotated/popcalc.kicad_pcb'
KICAD = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tag(x):
    return str(x[0]) if isinstance(x, list) and x else ''


def one(x, key):
    rows = [v for v in x if tag(v) == key]
    assert len(rows) == 1, (key, len(rows))
    return rows[0]


def footprints(tree):
    result = {}
    for item in tree:
        if tag(item) == 'footprint':
            ref = next(p[2] for p in item if tag(p) == 'property' and p[1] == 'Reference')
            assert ref not in result, ('Duplicate reference', ref)
            result[ref] = item
    return result


def pad_signature(fp, fixed):
    keys = {'size', 'drill', 'net', 'roundrect_rratio', 'chamfer_ratio', 'chamfer'}
    if fixed:
        keys |= {'at', 'layers'}
    result = []
    for pad in fp:
        if tag(pad) != 'pad':
            continue
        attrs = [p for p in pad[4:] if tag(p) in keys]
        # KiCad versions may encode (net name) or (net code name).
        normalized = [(p[0], p[-1]) if tag(p) == 'net' else p for p in attrs]
        result.append(repr([pad[1:4], sorted(normalized, key=repr)]))
    return sorted(result)


def outline(tree):
    return sorted(repr([v for v in item if tag(v) != 'uuid'])
                  for item in tree if tag(item).startswith('gr_')
                  and any(tag(v) == 'layer' and v[1] == 'Edge.Cuts' for v in item))


def compare(reference, candidate, staged):
    before, after = footprints(reference), footprints(candidate)
    assert set(before) == set(after), 'Missing or unexpected footprint'
    assert outline(reference) == outline(candidate), 'Board outline changed'
    assert one(one(reference, 'setup'), 'stackup') == one(one(candidate, 'setup'), 'stackup'), 'Stackup changed'
    assert one(reference, 'layers') == one(candidate, 'layers'), 'Layer configuration changed'
    fixed = set(before) - set(staged)
    for ref, fp in after.items():
        old = before[ref]
        assert fp[1] == old[1], (ref, 'Footprint identity changed')
        for key in ['Value', 'MPN', 'Manufacturer']:
            a = [p[2] for p in old if tag(p) == 'property' and p[1] == key]
            b = [p[2] for p in fp if tag(p) == 'property' and p[1] == key]
            assert a == b, (ref, key, 'Source property changed')
        assert one(fp, 'path') == one(old, 'path'), (ref, 'Schematic link changed')
        assert pad_signature(fp, ref in fixed) == pad_signature(old, ref in fixed), (ref, 'Pad/net/land change')
        if ref in fixed:
            assert one(fp, 'at') == one(old, 'at') and one(fp, 'layer') == one(old, 'layer'), (ref, 'Fixed placement changed')
            assert [p for p in fp if tag(p) == 'zone'] == [p for p in old if tag(p) == 'zone'], (ref, 'Owned keepout changed')
    return {'fixed_components_checked': len(fixed), 'movable_components_checked': len(staged),
            'footprints': len(after), 'mechanical_and_net_gate_pass': True}


def fault_tests(reference, staged):
    detected = []
    for fault in ['moved_key', 'wrong_net', 'missing_part', 'wrong_MPN', 'outline_change', 'stackup_change']:
        bad = copy.deepcopy(reference)
        fps = footprints(bad)
        if fault == 'moved_key':
            one(fps['SW1'], 'at')[1] += 0.1
        elif fault == 'wrong_net':
            one(next(p for p in fps['U401'] if tag(p) == 'pad' and p[1] == '8'), 'net')[-1] = 'WRONG'
        elif fault == 'missing_part':
            bad.remove(fps['U401'])
        elif fault == 'wrong_MPN':
            next(p for p in fps['R404'] if tag(p) == 'property' and p[1] == 'MPN')[2] = 'WRONG'
        elif fault == 'outline_change':
            edge = next(p for p in bad if tag(p) == 'gr_line' and one(p, 'layer')[1] == 'Edge.Cuts')
            one(edge, 'start')[1] += 0.1
        elif fault == 'stackup_change':
            stack = one(one(bad, 'setup'), 'stackup')
            one(next(p for p in stack if tag(p) == 'layer' and p[1] == 'dielectric 1'), 'thickness')[1] += 0.1
        try:
            compare(reference, bad, staged)
        except AssertionError:
            detected.append(fault)
        else:
            raise AssertionError('Accepted fault: ' + fault)
    return detected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--drc', action='store_true')
    args = parser.parse_args()
    assert args.self_test or args.candidate, 'Provide a real downloaded candidate or explicit self-test'
    protected = json.loads(Path('D:/popcalc-offload/phase27-power-annotations/source-after.json').read_text())
    assert all(sha(ROOT / p) == h for p, h in protected.items())
    assert sha(INPUT) == json.loads((BASE / 'creation.json').read_text())['output_sha256']
    reference = sx.loads(INPUT.read_text())
    staged = json.loads((BASE / 'creation.json').read_text())['staged_refs']
    args.output.mkdir(parents=True, exist_ok=False)
    report = {'actual_candidate_tested': bool(args.candidate), 'submitted_input_sha256': sha(INPUT),
              'status': 'INCOMPLETE DESIGN; NOT A MANUFACTURING RELEASE'}
    if args.self_test:
        report['self_test_identity'] = compare(reference, reference, staged)
        report['rejected_in_memory_faults'] = fault_tests(reference, staged)
    if args.candidate:
        assert args.candidate.resolve() != (ROOT / 'hardware/popcalc.kicad_pcb').resolve()
        digest = sha(args.candidate)
        report['candidate_sha256'] = digest
        report['comparison'] = compare(reference, sx.loads(args.candidate.read_text()), staged)
        if args.drc:
            board = args.output / 'candidate.kicad_pcb'
            shutil.copy2(args.candidate, board)
            for suffix in ['.kicad_pro', '.kicad_dru']:
                shutil.copy2(ROOT / ('hardware/popcalc' + suffix), board.with_suffix(suffix))
            command = [str(KICAD), 'pcb', 'drc', '--format', 'json', '-o', str(args.output / 'drc.json'), str(board)]
            run = subprocess.run(command, capture_output=True, text=True)
            (args.output / 'drc.log').write_text(run.stdout + run.stderr)
            assert run.returncode == 0, run.stdout + run.stderr
            report['native_DRC_command'] = command
            report['native_DRC'] = json.loads((args.output / 'drc.json').read_text())
        assert sha(args.candidate) == digest
    assert all(sha(ROOT / p) == h for p, h in protected.items())
    report['production_unchanged'] = True
    (args.output / 'candidate-review.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
