"""Remove retired storage I2C hierarchy only; prove physical netlist unchanged.

No dangling camera/display endpoint is marked NC or suppressed. Recoverable
before-files and actual native KiCad receipts go to a fresh external directory.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from phase27_sch_common import ROOT, H, load, save, one, kids, sha, settings, erc_summary
from phase27_complete_endpoints import netlist_semantics


def remove_port(tree, container, port):
    name = str(port[1])
    point = tuple(one(port, 'at')[1:3])
    wires = [w for w in kids(tree, 'wire')
             if point in [tuple(p[1:3]) for p in one(w, 'pts')[1:]]]
    assert len(wires) == 1, ('not an isolated hierarchy stub', name)
    endpoints = [tuple(p[1:3]) for p in one(wires[0], 'pts')[1:]]
    other = next(p for p in endpoints if p != point)
    labels = [p for p in kids(tree, 'label')
              if str(p[1]) == name and tuple(one(p, 'at')[1:3]) == other]
    assert len(labels) == 1, ('missing dedicated stub label', name)
    # A branch or junction means the connection is no longer the retired stub.
    assert not any(tuple(one(j, 'at')[1:3]) in endpoints for j in kids(tree, 'junction'))
    assert not any(w is not wires[0] and any(tuple(p[1:3]) in endpoints
                   for p in one(w, 'pts')[1:]) for w in kids(tree, 'wire'))
    removed = [str(one(x, 'uuid')[1]) for x in [port, wires[0], labels[0]]]
    container.remove(port)
    tree.remove(wires[0])
    tree.remove(labels[0])
    return removed


def clean(root, storage, exam):
    removed = []
    sheet = next(s for s in kids(root, 'sheet') if any(
        p[1:3] == ['Sheetfile', 'schematics/storage.kicad_sch'] for p in kids(s, 'property')))
    assert {str(p[1]) for p in kids(sheet, 'pin')} == {'CTRL_SDA', 'CTRL_SCL'}
    assert {str(p[1]) for p in kids(storage, 'hierarchical_label')} == {'CTRL_SDA', 'CTRL_SCL'}
    for name in ['CTRL_SDA', 'CTRL_SCL']:
        removed += remove_port(root, sheet, next(p for p in kids(sheet, 'pin') if p[1] == name))
        removed += remove_port(storage, storage, next(p for p in kids(storage, 'hierarchical_label') if p[1] == name))
    old = next(t for t in kids(storage, 'text') if str(t[1]).startswith('MICROSD REMOVED'))
    old[1] = ('MICROSD REMOVED 2026-10-21. J5/R46-R51/C22-C23/U7-U9 and Phase22 SD isolation proposal retired.\n'
              'Owner-approved W25Q512JVEIM photo/user-file flash is integrated below; module boot flash remains separate.\n'
              'No I2C device remains on this storage sheet: obsolete CTRL_SDA/CTRL_SCL hierarchy stubs removed.\n'
              'Shared camera control bus on processor/camera sheets is preserved. No new GPIO allocation.\n'
              'Do not use historical microSD or pre-flash GPIO reservations as the current pin map.\n'
              'DESIGN IN PROGRESS. PCB deliberately unchanged; review before synchronisation.')
    # Correct a stale annotation, without changing the service contact circuit.
    note = next(t for t in kids(exam, 'text') if str(t[1]).startswith('Software-driven LED indicates'))
    note[1] = ('Software-driven LED indicates a request only, not trusted exam verification.\n'
               'EXAM_SENSE_N now has J58 dry-contact input, R84 pull-up, R85 series resistor and C47 filter.\n'
               'No trusted exam isolation or certification is established by this input.')
    return removed


def main(output):
    output.mkdir(parents=True, exist_ok=False)
    paths = [H/'popcalc.kicad_sch', *sorted((H/'schematics').glob('*.kicad_sch')),
             H/'popcalc.kicad_pro', H/'popcalc.kicad_pcb', H/'libraries/symbols/popcalc.kicad_sym',
             H/'rev1/bom.csv', H/'docs/prototype-bom.csv']
    hashes = {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}
    changed = ['hardware/popcalc.kicad_sch', 'hardware/schematics/storage.kicad_sch',
               'hardware/schematics/exam.kicad_sch']
    for rel in changed:
        dest = output/'before'/rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT/rel, dest)
    commands = []

    def run(name, args):
        cmd = [str(x) for x in args]
        result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding='utf8', errors='replace')
        commands.append(dict(name=name, command=cmd, returncode=result.returncode))
        (output/(name+'.log')).write_text(result.stdout+result.stderr, encoding='utf8')
        assert result.returncode == 0, (name, result.stderr)

    cli = settings()/'kicad-cli.exe'
    run('before-net', [cli, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', output/'before.net', H/'popcalc.kicad_sch'])
    run('before-erc', [cli, 'sch', 'erc', '--format', 'json', '-o', output/'before-erc.json', H/'popcalc.kicad_sch'])
    root, storage, exam = [load(ROOT/p) for p in changed]
    removed = clean(root, storage, exam)
    try:
        for rel, tree in zip(changed, [root, storage, exam]):
            save(ROOT/rel, tree)
        run('after-net', [cli, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', output/'after.net', H/'popcalc.kicad_sch'])
        # Compare both net names and every physical ref/pin group, not counts.
        assert netlist_semantics(output/'before.net') == netlist_semantics(output/'after.net')
        run('after-erc', [cli, 'sch', 'erc', '--format', 'json', '-o', output/'after-erc.json', H/'popcalc.kicad_sch'])
        assert erc_summary(output/'after-erc.json')[0]['error'] == 0
        for rel, expected in hashes.items():
            if rel not in changed:
                assert sha(ROOT/rel) == expected, ('protected file changed', rel)
    except Exception:
        for rel in changed:
            shutil.copy2(output/'before'/rel, ROOT/rel)
        raise
    report = dict(changed_files=changed, removed_dedicated_hierarchy_objects=removed,
                  physical_components_and_every_pin_net_preserved=True,
                  before_erc=erc_summary(output/'before-erc.json'), after_erc=erc_summary(output/'after-erc.json'),
                  source_after={p.relative_to(ROOT).as_posix(): sha(p) for p in paths},
                  PCB_changed=False, charging_enabled=False, erc_suppressions_added=False, commands=commands)
    (output/'result.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k not in ['source_after', 'commands']}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    main(args.output.resolve())
