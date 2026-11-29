"""Current entry points, verification/GPIO/testpoint exports and final scope audit."""
from pathlib import Path
import csv,hashlib,json,re
HW=Path(__file__).resolve().parents[1];ROOT=HW.parent;V=HW/'validation/phase10'
C=json.loads((HW/'validation/phase8/connectivity.json').read_text());D=json.loads((V/'native-board-manifest.json').read_text(encoding='utf8'))
placed={f['reference']:(name,f) for name,b in D['boards'].items() for f in b['footprints']}
rows=[]
for ref,c in sorted(C.items()):
    if not ref.startswith('TP'):continue
    board,f=placed.get(ref,('UNPLACED',{}));rows.append({'reference':ref,'net':c['pins']['1'],'board':board,'x_mm':f.get('x',''),'y_mm':f.get('y',''),'side':f.get('side',''),'access':'Withdraw cartridge; probe clearance unqualified' if f else 'Position not assigned; not an accessible fitted pad yet'})
with (HW/'docs/rev-a-testpoints.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
gpio=list(csv.DictReader((HW/'docs/gpio-allocation-phase6.csv').open()))
for r in gpio:
    net=r['net_or_external_NC'];r['firmware_status']='Matrix opt-in only' if net.startswith('KEY_') else 'BLOCKED: no charging enable' if net.startswith('USB_EN') else 'Reserved / endpoint or SDK policy separate; no guessed application setup'
with (HW/'docs/gpio-allocation-phase8.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=gpio[0]);w.writeheader();w.writerows(gpio)
matrix=[['module pins/lands','VERIFIED documentary','88-pin audit/source footprint; actual lot conditional'],['switch lands/pairs','VERIFIED documentary','49 exact lands; mounted process/sample conditional'],['power topology','CONDITIONAL','reviewed; loop/thermal/startup/current tests missing'],['pack/charging','BLOCKED','JP1 open; protected NTC pack not approved'],['display/camera endpoints','BLOCKED','mate/rails/flex/module/initialization missing'],['GPIO','CONDITIONAL','allocation unchanged; LDO4 default1.8V gate'],['mechanical assembly','CONDITIONAL','rigid paths clear;4 assumed tolerance margins nonpositive'],['firmware','CONDITIONALLY COMPLETE','native376 assertions/preview68 checks/both target builds; no device'],['populated PCB prototype','BLOCKED','84 unplaced; power/highspeed/matrix routing incomplete']]
with (HW/'docs/phase8-verification-matrix.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['subsystem','status','evidence_or_gate']);w.writerows(matrix)
root=ROOT/'README.md';old=root.read_text(encoding='utf8')
old=old.replace('> Current review: [Phase 6 electrical assessment]','> Historical Phase6/7 review: [Phase 6 electrical assessment]')
banner='> Current Phases8–10: [component qualification](hardware/docs/phase8-summary.md), [tested firmware](firmware/docs/phase9-summary.md), [Rev A engineering candidate](hardware/docs/phase10-summary.md). 104 refs placed,84 unplaced; local switch ties only. Populated prototype/manufacture BLOCKED. [Firmware/build/host preview](firmware/README.md), [current placement drawing](hardware/validation/phase10/placement-overview.svg).'
if not old.startswith(banner):root.write_text(banner+'\n\n'+old,encoding='utf8')
(HW/'README.md').write_text('''# Hardware workspace

Open `popcalc.kicad_pro` in KiCad10. Current reports: [Phase8 qualification](docs/phase8-summary.md), [Phase9 firmware](../firmware/docs/phase9-summary.md), [Phase10 Rev A candidate](docs/phase10-summary.md). **ENGINEERING PREVIEW — NOT RELEASED FOR MANUFACTURE.**

Ten schematic sheets,188 refs/164 nets, all88 module pads and49 key paths independently checked.49 EVP0AFB65 switch lands/MPNs are newly assigned; every original value/net membership and approved mechanical centre is preserved.175 assigned footprints have native pin coverage;13 remain unassigned. ERC0 errors/221 unchanged isolated-label warnings.

Four native candidates: main `popcalc.kicad_pcb`, keyboard/USB/service files in `pcb/`.104 refs placed/84 unplaced.98 local same-pin switch links use294 segments,49 active keepout areas; no vias or copper zones, no power/high-speed or complete matrix routing. DRC0 geometric violations on the subset,144 unconnected connection items,182 missing-footprint main-only findings. No ignored audit checks or exclusions. [Current drawing](validation/phase10/placement-overview.svg), [validation](docs/phase10-validation.md), [BOM](docs/prototype-bom.csv), [pad audit](validation/phase8/footprint-pad-audit.csv), [GPIO report](docs/gpio-allocation-phase8.csv).

Editable CAD under `mechanical/cad/`; new `phase10_integration.py` and six separate STEP exports in `phase10-exports/`.180×95×14mm, square corners and49 approved round key centres preserved. Rigid checked paths clear; four critical variation examples have no positive margin, and actual cables/mechanisms/retention/thermal/RF remain unqualified. [Mechanical review](docs/phase10-mechanical-review.md).

Read [gates](docs/phase10-release-gates.md), [architecture/routing](docs/phase10-architecture.md), [bring-up](docs/rev-a-bringup.md), [testpoint map](docs/rev-a-testpoints.csv), [cost](docs/rev-a-cost.md), [blockers](docs/rev-a-blockers.md). Charging remains disabled. Manufacturing files are withheld. No physical testing, purchase/order, remote or push occurred.

The source-derived module and switch libraries are project-local; installed standard KiCad10 libraries are also needed. Child-board library registration is in `pcb/fp-lib-table`. Historical generators and new candidate generators replace named outputs; do not run over later manual edits. After `phase10_boards.py` exits, run `phase10_restore_rules.py` to retain reviewed project audit settings. Original Phase5/7 studies and pre-Phase10 native files are preserved; their historical counts no longer describe the current candidate.
''',encoding='utf8')
p=HW/'docs/component-selection.md';text=p.read_text(encoding='utf8');text=re.sub(r'^\| 49 momentary keys .*$', '| 49 EVP0AFB65 tactile candidates | Exact source lands/pairing assigned SW1–49 | Phase8 footprint-qualification.md and keypad-construction.md; sample/preload and interconnect gates remain |',text,flags=re.M);p.write_text(text,encoding='utf8')
p=HW/'manufacturing/README.md';text=p.read_text(encoding='utf8');text=text.replace('the boards contain no tracks or planes','the boards contain only local switch-terminal ties and no power/high-speed routing or planes');prefix='> Current Rev A: [Phase10 review](../docs/phase10-summary.md). [Placement](../validation/phase10/placement-overview.svg), [testpoints](../docs/rev-a-testpoints.csv), [bring-up](../docs/rev-a-bringup.md), [cost](../docs/rev-a-cost.md). Gerbers/drills/pick-place remain withheld.';text=text if text.startswith(prefix) else prefix+'\n\n'+text;p.write_text(text,encoding='utf8')
req=['phase8-baseline','footprint-qualification','keypad-construction','phase8-component-review','phase8-summary','phase10-release-gates','phase10-architecture','phase10-mechanical-review','phase10-validation','rev-a-bringup','rev-a-cost','rev-a-blockers','phase10-summary']
assert all((HW/'docs'/f'{x}.md').exists() for x in req)
assert len(rows)==13 and len(gpio)==88
audit={'reports':req,'testpoints':13,'GPIO_pads':88,'BOM_rows':len(list(csv.DictReader((HW/'docs/prototype-bom.csv').open()))),'native_files':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in HW.rglob('*') if 'validation' not in p.parts and p.suffix in ['.kicad_sch','.kicad_pcb','.kicad_pro','.kicad_mod','.kicad_dru']},'status':'Delivered conditional independent scope; full Phase8 electrical completion and manufacture remain BLOCKED'}
(V/'delivery-audit.json').write_text(json.dumps(audit,indent=2)+'\n');print('Delivery audit:',len(req),'hardware reports,13 testpoints,88 GPIO pads,194 BOM rows')
