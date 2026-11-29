"""Update the existing central register; no new overlapping component tracker."""
from pathlib import Path
import csv
H=Path(__file__).resolve().parents[1];p=H/'rev1/component-decisions.csv'
with p.open(encoding='utf8',newline='') as f:r=csv.DictReader(f);fields=r.fieldnames;rows=list(r)
for row in rows:
    n=row['priority']
    if n=='1':row['verified']='Phase20:9 supply/card states checked. Current R46-R50 can inject into reset/off1.8V IO bank even with card absent; complete19D review circuit retained, not adopted.'
    if n=='2':row['verified']='TI lands retained; Phase20 DC models:3.3067V nominal,3.5055V conservative PFM/divider/FB-bias corner; EN startup sensitivity up to3.855V. Values and local rules unchanged.'
    if n=='4':row['verified']='CE remains hardware-disabled; charge setting0.443-0.553A; schematic generic10k-NTC sufficiency statement corrected; pack-specific guaranteed temperature permission still required.'
    if n=='5':row['verified']='12 existing module pin reservations mapped in Phase20 camera contract; selected head contacts UNKNOWN. Pi30-contact reference remains explicitly non-approved.'
    if n=='9':row['verified']='16MB proposal revalidated with IDF6.1; separate512KiB session area. Host journal reference passes power-cut/torn-record tests, including two32KiB records; not a production SessionStore backend.'
    if n=='10':row['verified']='20 panel reference contacts mapped to existing host reservations where documented; exact delivered revision/mate/rails/backlight/init gates retained. No live connector wiring.'
    if n=='12':row['verified']='All10 unassigned parts now have source-pin-derived selection requirements in proposals/phase20/unassigned-part-requirements.csv; no arbitrary footprints assigned.'
    if n=='14':row['verified']='Phase20 preserves PCB/rules/GPIO plans; six power/SD/service annotation blocks corrected, not electrical net changes. Source-derived interface contracts and host storage reference added.'
with p.open('w',newline='',encoding='utf8') as f:w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
lines=['# Hardware completion tracker — Phase 20','',
 'Updated21 October2026. **DESIGN IN PROGRESS.** The lead hardware designer retains component/architecture choices. No pending Phase19D proposal was adopted by implication. Charging is disabled; no physical qualification occurred.','',
 'This is the existing central decision register; [CSV with all fields](../rev1/component-decisions.csv). '
 'New implementation/evidence and exact closure conditions: [Phase20 handover](../../docs/phase20-handover.md). '
 'Part-choice requirements and interface tables are under `hardware/rev1/proposals/phase20/`. Earlier register preserved in the Phase20 checkpoint.','',
 '| Priority / area | Current part and verified findings | Outstanding | Alternatives / recommendation and reason | Cost | Approval / integration gate | Physical qualification |',
 '|---|---|---|---|---|---|---|']
for d in rows:
    cells=[d['priority']+' — '+d['area'],d['current_part']+'; '+d['verified'],d['outstanding'],
      d['alternatives']+'. **Recommend:** '+d['recommendation']+'. '+d['reason'],d['approximate_cost'],
      d['designer_approval_required']+'; blocked: '+d['schematic_integration_blocked'],d['physical_qualification']]
    lines.append('| '+' | '.join(c.replace('|','/') for c in cells)+' |')
lines+=['','Validation: live default ERC0errors/150warnings; expanded diagnostic0/156. '
 'All554 pin/net assignments,200 references and190 assigned footprints retained;10 unassigned. '
 'Only four power-note blocks, one storage-note block and one service-note block changed in live CAD. No net, value, footprint, GPIO or PCB/rule edit. '
 'Full evidence: `hardware/validation/phase20/audit.json`.','']
(H/'docs/component-selection.md').write_text('\n'.join(lines),encoding='utf8')
print('Updated the existing14-row central register for Phase20.')
