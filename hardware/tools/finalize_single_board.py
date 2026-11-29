"""KiCad Python: verify and inventory the intentionally unrouted one-board handoff."""
from pathlib import Path
import csv
import hashlib
import json
import subprocess
import sys
import pcbnew as p

ROOT = Path(__file__).resolve().parents[2]
HW = ROOT / 'hardware'
S = HW / 'rev1/phase17/single-board'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
architecture = json.loads((HW / 'rev1/architecture.json').read_text())
assert architecture['mode'] == 'single-board' and architecture['device_z_mm'] is None
assert not (HW / 'pcb').exists()
board = p.LoadBoard(str(HW / 'popcalc.kicad_pcb'))
assert board.GetCopperLayerCount() == 2 and not list(board.GetTracks())
assert not [z for z in board.Zones() if not z.GetIsRuleArea()]
bindings = json.loads((S / 'schematic-bindings.json').read_text())
assert len(list(board.GetFootprints())) == 150
assert all(f.GetPath().AsString() in bindings[f.GetReference()] for f in board.GetFootprints())
assert (HW / 'popcalc.kicad_pcb').read_text(encoding='utf8').count('(keepout') == 49
drc = json.loads((HW / 'rev1/validation/drc-main.json').read_text())
assert not drc['violations'] and not drc['ignored_checks']
assert len(drc['unconnected_items']) == 341
rows = list(csv.DictReader((HW / 'rev1/reference-reconciliation.csv').open(encoding='utf8')))
assert all(r['intended_board'] == 'main' for r in rows)
assert len(drc['schematic_parity']) == len(rows)-150
assert sum(r['present_board'] == 'main' for r in rows) == 150
contract = json.loads((HW / 'rev1/board-contract.json').read_text())
assert set(contract['boards']) == {'main'}
assert contract['boards']['main']['sha256'] == sha(HW / 'popcalc.kicad_pcb')
step = json.loads((S / 'step-validation.json').read_text())
assert step['pcb_sha256'] == sha(HW / 'popcalc.kicad_pcb')
assert step['native_valid'] and step['local_reopened'] and not step['physical_fit_verified']
assert step['native_STEP_sha256'] == sha(HW / 'rev1/step/popcalc-unified-board-kicad.step')
assert step['local_STEP_sha256'] == sha(HW / step['local_file'])
assert len(list((HW / 'rev1/step').glob('*.step'))) == 2
for tool in ['rev1_stackup.py', 'phase17_planes.py']:
    result = subprocess.run([sys.executable, str(HW / 'tools' / tool)], capture_output=True, text=True)
    assert result.returncode != 0 and 'Retired split-board tool' in result.stderr + result.stdout
assert step['pcb_sha256'] == sha(HW / 'popcalc.kicad_pcb')
checkpoint = S / 'split-placement-checkpoint'
assert (checkpoint / 'pcb').exists() or any(checkpoint.rglob('popcalc-keyboard.kicad_pcb'))
files = [HW/'popcalc.kicad_pcb', HW/'popcalc.kicad_pro', HW/'popcalc.kicad_sch',
         ROOT/'docs/phases17-18-handover.md']
files += list((HW/'tools').glob('*single_board.py'))
files += [HW/'tools/generate_schematic_bindings.py', HW/'tools/retired_split_design.py']
files += list((HW/'rev1/step').glob('*.step'))
files += list((HW/'mechanical/fusion360/ImportUnifiedPCB').glob('*.*'))
files += [HW/'mechanical/fusion360/PopcalcFusion/PopcalcFusion.py',
          HW/'mechanical/fusion360/README.md', ROOT/'README.md', HW/'README.md']
files += [HW/'docs'/name for name in ['phase17-board-architecture.md','phase17-summary.md',
    'phase18-summary.md','phase17-layer-review.md','design-decisions.md']]
files += [HW/'rev1'/name for name in ['README.md','architecture-routing.md','footprint-status.md',
    'architecture.json','board-contract.json','reference-reconciliation.csv','bom.csv','stackup.json',
    'unassigned-footprints.csv','unified-placement.svg','unified-placement.png']]
files += [HW/'tools'/name for name in ['validate_rev1.py','phase7_boards.py','phase10_boards.py',
    'phase10_restore_rules.py','rev1_place.py','rev1_stackup.py','phase17_planes.py',
    'phase17_group_placement.py','accept_phase17_support.py','leave_boards_unrouted.py',
    'finalize_phase17.py','phase17_copper_audit.py','export_phase17_electronics.py',
    'review_phase17_candidate.py','check_phase17_packaging.py','phase17_engineering_review.py',
    'phase17_outline_review.py','phase17_keyboard_layer_study.py']]
files = [f for f in files if f.is_file()]
manifest = {'classification':'DESIGN IN PROGRESS — single-board placement draft',
    'pcb_sha256':sha(HW/'popcalc.kicad_pcb'), 'two_layers':True, 'placed':150,
    'unplaced':len(rows)-150, 'tracks_vias_fills':0, 'schematic_links_checked':150,
    'drc_geometric':0, 'unrouted_connection_items':341, 'missing_component_parity':len(rows)-150,
    'retired_mutator_guards_tested':['rev1_stackup.py','phase17_planes.py'],
    'step_exports_reopened':True, 'native_fusion_executed':False, 'physical_fit_verified':False,
    'removed_active_split_files':[str(f.relative_to(checkpoint)).replace('\\','/')
        for f in (checkpoint/'pcb').rglob('*') if f.is_file()],
    'inventory':{str(f.relative_to(ROOT)).replace('\\','/'):sha(f) for f in files}}
(S/'final-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
index = HW/'rev1/phase17/final-manifest.json'
old = checkpoint/'previous-phase17-final-manifest.json'
if index.exists() and not old.exists(): old.write_bytes(index.read_bytes())
index.write_text(json.dumps({'current':'single-board/final-manifest.json',
    'architecture':'single-board', 'historical_split_result':str(old.relative_to(HW))},indent=2)+'\n')
print('PASS: single-board handoff, schematic links, current STEP hashes and retired mutator guards')
