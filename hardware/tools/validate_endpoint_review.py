"""Read-only production checks and native KiCad checks of the endpoint draft.

Example: python hardware/tools/validate_endpoint_review.py --stage D:/review/work/stage-display-stepper --output D:/review/checks
No PCB is loaded for writing. Expanded ERC changes only the review project,
restoring its bytes in a finally block. Native pad checks prove mapping, not
manufacturer qualification or suitability for the selected device.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def native(inventory, output):
    import pcbnew
    rows = json.loads(Path(inventory).read_text(encoding='utf8'))
    assert rows, 'empty footprint inventory'
    cache = {}
    results = []
    for row in rows:
        key = row['path']
        if key not in cache:
            fp = pcbnew.FootprintLoad(str(Path(key).parent), Path(key).stem)
            cache[key] = None if fp is None else sorted({p.GetNumber() for p in fp.Pads()})
        pads = cache[key]
        missing = sorted(set(row['pins']) - set(pads or []))
        results.append(dict(reference=row['reference'], footprint=row['footprint'],
                            loaded=pads is not None, missing_pads=missing))
    Path(output).write_text(json.dumps(results, indent=2)+'\n', encoding='utf8')
    assert all(r['loaded'] and not r['missing_pads'] for r in results), results


def validate(stage, output):
    import phase27_complete_endpoints as e
    from phase27_sch_common import H, ROOT, sha, settings, erc_summary
    output.mkdir(parents=True, exist_ok=False)
    sources = [H/'popcalc.kicad_pcb', H/'popcalc.kicad_sch', H/'popcalc.kicad_pro',
               H/'libraries/symbols/popcalc.kicad_sym',
               *sorted((H/'schematics').glob('*.kicad_sch'))]
    before = {str(p.relative_to(ROOT)): sha(p) for p in sources}
    cli = settings()/'kicad-cli.exe'
    commands = []

    def run(args):
        commands.append([str(a) for a in args])
        r = subprocess.run([str(a) for a in args], capture_output=True,
                           text=True, encoding='utf8', errors='replace')
        assert r.returncode == 0, (args, r.stdout, r.stderr)

    for name, project in [('production', H/'popcalc.kicad_sch'),
                          ('review', stage/'popcalc.kicad_sch')]:
        run([cli, 'sch', 'erc', '--format', 'json', '-o', output/(name+'-erc.json'), project])
        run([cli, 'sch', 'export', 'netlist', '--format', 'kicadsexpr',
             '-o', output/(name+'.net'), project])
    pro = stage/'popcalc.kicad_pro'
    original = pro.read_bytes()
    try:
        data = json.loads(original)
        for key in ('single_global_label', 'four_way_junction',
                    'simulation_model_issue', 'footprint_filter'):
            data['erc']['rule_severities'][key] = 'warning'
        pro.write_text(json.dumps(data), encoding='utf8')
        run([cli, 'sch', 'erc', '--format', 'json', '-o', output/'review-expanded-erc.json',
             stage/'popcalc.kicad_sch'])
    finally:
        pro.write_bytes(original)

    components, nets = e.netlist_semantics(output/'review.net')
    assert len(components) == 269, ('review component census', len(components))
    inventory = []
    for ref, (value, fp) in sorted(components.items()):
        assert fp, ('missing footprint', ref)
        library, name = fp.split(':', 1)
        directory = (stage/'libraries/footprints/popcalc.pretty' if library == 'popcalc'
                     else settings().parent/'share/kicad/footprints'/(library+'.pretty'))
        inventory.append(dict(reference=ref, value=value, footprint=fp,
                              path=str(directory/(name+'.kicad_mod')),
                              pins=sorted({p for pins in nets.values() for r, p in pins if r == ref})))
    inv = output/'footprint-inventory.json'
    inv.write_text(json.dumps(inventory, indent=2)+'\n', encoding='utf8')
    run([settings()/'python.exe', Path(__file__).resolve(), '--native', inv,
         output/'native-footprints.json'])
    after = {str(p.relative_to(ROOT)): sha(p) for p in sources}
    assert before == after, 'production changed during validation'
    erc = {mode: erc_summary(output/(mode+'-erc.json'))
           for mode in ('production', 'review', 'review-expanded')}
    assert all(v[0]['error'] == 0 for v in erc.values()), erc
    result = dict(erc=erc, components=len(components), native_footprints_checked=len(inventory),
                  production_sha256_unchanged=after, commands=commands,
                  qualification='Engineering draft only; no production integration or PCB synchronization')
    (output/'results.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print(json.dumps({k: v for k, v in result.items() if k not in ('commands', 'production_sha256_unchanged')}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', nargs=2)
    parser.add_argument('--stage', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.native:
        native(*args.native)
    else:
        assert args.stage and args.output
        validate(args.stage.resolve(), args.output.resolve())
