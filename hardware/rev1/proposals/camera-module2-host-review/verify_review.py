"""Run native connector net checks and genuinely expanded ERC, outside production."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys

BASE = Path(__file__).resolve().parent
CLI = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'


def main(output):
    output.mkdir(parents=True, exist_ok=False)
    name = 'sc0023-host-review'
    commands = []

    def run(label, args):
        commands.append([str(a) for a in args])
        p = subprocess.run(commands[-1], capture_output=True, text=True, encoding='utf8', errors='replace')
        (output / f'{label}.log').write_text(p.stdout + p.stderr, encoding='utf8')
        assert p.returncode == 0, (label, p.stdout, p.stderr)

    run('csv-contract', [sys.executable, BASE / 'sc0023_pin_contract_test.py'])
    run('native-footprint', [CLI.parent / 'python.exe', BASE / 'verify_native_footprint.py'])
    run('native-netlist', [CLI, 'sch', 'export', 'netlist', '-o', output / 'review.net', BASE / f'{name}.kicad_sch'])
    run('native-pin-contract', [sys.executable, BASE / 'sc0023_netlist_test.py', output / 'review.net'])
    expanded = output / 'expanded'
    expanded.mkdir()
    for filename in [f'{name}.kicad_sch', f'{name}.kicad_pro', 'sym-lib-table', 'fp-lib-table']:
        shutil.copy2(BASE / filename, expanded / filename)
    shutil.copytree(BASE / 'Connector_popcalc_review.pretty', expanded / 'Connector_popcalc_review.pretty')
    project = expanded / f'{name}.kicad_pro'
    cfg = json.loads(project.read_text(encoding='utf8'))
    enabled = ['footprint_filter', 'single_global_label', 'four_way_junction', 'simulation_model_issue']
    for rule in enabled:
        cfg['erc']['rule_severities'][rule] = 'warning'
    project.write_text(json.dumps(cfg, indent=2) + '\n', encoding='utf8')
    results = {}
    for label, folder in [('default', BASE), ('expanded', expanded)]:
        path = output / f'erc-{label}.json'
        run(f'erc-{label}', [CLI, 'sch', 'erc', '--format', 'json', '-o', path, folder / f'{name}.kicad_sch'])
        data = json.loads(path.read_text(encoding='utf8'))
        issues = [v for sheet in data['sheets'] for v in sheet['violations']]
        results[label] = dict(severities=dict(Counter(v['severity'] for v in issues)),
                              types=dict(Counter(v['type'] for v in issues)))
        assert not any(v['severity'] == 'error' for v in issues), results[label]
    result = dict(ERC=results, expanded_categories_enabled=enabled, commands=commands,
                  footprint_pattern_checked_against_manufacturer=True, GPIO_allocated=False, physical_test=False,
                  production_changed=False, status='ISOLATED CONNECTOR REVIEW ONLY')
    (output / 'results.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    main(p.parse_args().output.resolve())
