"""Native temporary-solid packaging trials; never reposition the saved PCB.

The 6.5 mm box is an uncertainty study, not a qualified protected battery pack.
No source parameters, bodies, occurrences, visibility or documents are changed.
"""
import hashlib
import json
import math
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT = Path(r'D:/popcalc-offload/phase27-battery-packaging')
sys.path.insert(0, str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def box_gap(a, b):
    return math.sqrt(sum(max(0, a[i]-b[i+3], b[i]-a[i+3])**2 for i in range(3)))


def run(_context: str):
    m = Power()
    doc = m.app.activeDocument
    assert doc.dataFile.versionNumber == 12 and not doc.isModified
    assert m.d.userParameters.count == 217 and m.d.timeline.count == 1706
    assert m.n('lift_position') == 0
    params = {p.name:p.expression for p in m.d.userParameters}
    protected = [ROOT/'hardware/popcalc.kicad_pcb',
                 ROOT/'hardware/mechanical/fusion360/Phase26Prototype/native/popcalc_phase26_prototype.f3d',
                 ROOT/'hardware/mechanical/fusion360/Phase27Prototype/native/popcalc_phase27_review.f3d']
    hashes = {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    tmp = adsk.fusion.TemporaryBRepManager.get()
    rows = []
    signature = []
    for oc in m.physical():
        if oc.component.name.startswith('Editable_Legends'):
            continue
        for b in oc.component.bRepBodies:
            source = b.createForAssemblyContext(oc)
            signature.append((oc.fullPathName,b.name,m.bbox(source),source.volume*1000))
            body = tmp.copy(source)
            rows.append({'name':oc.component.name, 'path':oc.fullPathName,
                         'body_name':b.name, 'body':body, 'bounds':m.bbox(body),
                         'volume_mm3':body.volume*1000,
                         'board_attached':oc.fullPathName.startswith('Unified_PCB_REFERENCE_'),
                         'nominal_cell':oc.component.name.startswith('Nominal_605090_')})
    assert len(rows) == 103, len(rows)

    def box(bounds):
        return tmp.createBox(adsk.core.OrientedBoundingBox3D.create(
            adsk.core.Point3D.create(*[(bounds[i]+bounds[i+3])/20 for i in range(3)]),
            adsk.core.Vector3D.create(1,0,0), adsk.core.Vector3D.create(0,1,0),
            *[(bounds[i+3]-bounds[i])/10 for i in range(3)]))

    def shifted(body, dz):
        result = tmp.copy(body)
        mat = adsk.core.Matrix3D.create()
        mat.translation = adsk.core.Vector3D.create(0,0,dz/10)
        assert tmp.transform(result, mat)
        return result

    def compare(body, other):
        lower = box_gap(m.bbox(body), m.bbox(other))
        volume = 0
        if lower == 0:
            intersection = tmp.copy(body)
            assert tmp.booleanOperation(intersection, other,
                                       adsk.fusion.BooleanTypes.IntersectionBooleanType)
            if intersection.faces.count:
                volume = intersection.volume*1000
        distance = m.app.measureManager.measureMinimumDistance(body, other).value*10
        return {'overlap_mm3':volume, 'distance_mm':distance}

    # Full nominal board reservation, deliberately conservative and separate
    # from actual imported substrate-only geometry. No holes/cutouts invented.
    pcb = next(r for r in rows if r['name'] == 'popcalc_PCB')
    lcd = next(r for r in rows if r['name'].startswith('HOTHMI_MAX_RIGID_'))
    assert max(abs(a-b) for a,b in zip(pcb['bounds'],[5,14,5.045,90,177.5,6.555])) < 1e-6
    assert abs(m.n('pcb_front_z')-5) < 1e-9 and abs(m.n('pcb_nominal_thickness')-1.6) < 1e-9
    board_slab = box([5,14,5,90,177.5,6.6])
    trials = [
        ('CURRENT_6p5_STUDY',[17,80,7,67,170,13.5],0),
        ('BALANCED_FIXED_BOARD',[17,80,6.65,67,170,13.15],0),
        ('PCB_GAP_0p2_FIXED_BOARD',[17,80,6.8,67,170,13.3],0),
        ('INERT_6p2_PROCUREMENT_BUDGET',[17,80,6.8,67,170,13],0),
        ('ROTATED_BALANCED_FIXED_BOARD',[2.5,110,6.65,92.5,160,13.15],0),
        ('UNAPPROVED_BOARD_FORWARD_0p3',[17,80,6.5,67,170,13],-.3)]
    results = []
    for label,bounds,dz in trials:
        cell = box(bounds)
        collisions = []
        nearest = None
        checks = []
        for row in rows:
            if row['nominal_cell']:
                continue
            other = shifted(row['body'],dz) if row['board_attached'] else row['body']
            finding = compare(cell,other)
            checks.append({'path':row['path'],'body':row['body_name'],**finding})
            if finding['overlap_mm3'] > 1e-7:
                collisions.append(checks[-1])
            elif nearest is None or finding['distance_mm'] < nearest['distance_mm']:
                nearest = checks[-1]
        nominal = shifted(board_slab,dz)
        item = {'trial':label,'battery_bounds_mm':bounds,'counterfactual_board_z_shift_mm':dz,
                'collisions':collisions,'nearest_nonintersecting_body':nearest,
                'full_nominal_board_reservation':compare(cell,nominal),
                'all_pair_results':checks}
        if dz:
            board_conflicts = []
            for moving in [r for r in rows if r['board_attached']]:
                translated = shifted(moving['body'],dz)
                for fixed in rows:
                    if fixed['board_attached'] or fixed['nominal_cell']:
                        continue
                    if box_gap(m.bbox(translated),fixed['bounds']) > 0:
                        continue
                    hit = compare(translated,fixed['body'])
                    if hit['overlap_mm3'] > 1e-7:
                        board_conflicts.append({'moving':moving['path'],'fixed':fixed['path'],**hit})
            item['translated_group_conflicts'] = board_conflicts
            item['full_nominal_board_vs_display'] = compare(nominal,lcd['body'])
        results.append(item)
    baseline_lcd = compare(board_slab,lcd['body'])
    actual_lcd = compare(pcb['body'],lcd['body'])
    assert abs(actual_lcd['distance_mm']-.095) < 1e-6
    assert abs(baseline_lcd['distance_mm']-.05) < 1e-6
    current_rear = [h for h in results[0]['collisions'] if '+Rear_Shell:' in h['path']]
    assert len(current_rear) == 1 and abs(current_rear[0]['overlap_mm3']-1350) < 1e-5
    assert results[-1]['full_nominal_board_vs_display']['overlap_mm3'] > 0
    sizing = next(t for t in results if t['trial']=='INERT_6p2_PROCUREMENT_BUDGET')
    assert not sizing['collisions']
    assert abs(sizing['full_nominal_board_reservation']['distance_mm']-.2) < 1e-6
    assert abs(sizing['nearest_nonintersecting_body']['distance_mm']-.2) < 1e-6
    assert not doc.isModified and params == {p.name:p.expression for p in m.d.userParameters}
    after = []
    for oc in m.physical():
        if oc.component.name.startswith('Editable_Legends'):
            continue
        for b in oc.component.bRepBodies:
            body = b.createForAssemblyContext(oc)
            after.append((oc.fullPathName,b.name,m.bbox(body),body.volume*1000))
    assert after == signature, 'Persistent source geometry changed'
    assert hashes == {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    report = {'document':doc.name,'version':12,'parameters':217,'timeline':1706,
              'scope_bodies':len(rows),'source_hashes':hashes,
              'source_parameter_expressions':params,
              'source_body_inventory':[ {k:v for k,v in r.items() if k!='body'} for r in rows],
              'current_substrate_vs_lcd':actual_lcd,'full_nominal_board_vs_lcd':baseline_lcd,
              'trials':results,'source_geometry_and_parameters_unchanged':True,
              'dimensional_budget_mm':{'rear_inside_z':13.2,'full_nominal_board_back_z':6.6,
                                       'gross_available':6.6,'illustrative_gap_each_side':.2,
                                       'maximum_study_pack_depth':6.2,
                                       'uniform_board_shift_limit_before_zero_display_gap':.05},
              'physical_validation':False,'selected_battery':False,
              'limits':['6.5mm study is not a manufacturer finished-pack envelope',
                        '0.2mm target gaps are illustrative, not qualified allowances',
                        'Nominal full board reservation is not actual copper/component geometry',
                        'Physical scope contains only currently modeled parts; missing component heights remain unresolved',
                        'Counterfactual board move is not implemented or approved',
                        'No cable, battery expansion, manufacturing, thermal or dynamic fit qualification']}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'native-report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({'report':str(OUT/'native-report.json'),
                      'trials':[{k:v for k,v in t.items() if k!='all_pair_results'} for t in results],
                      'current_substrate_vs_lcd':actual_lcd,'full_nominal_board_vs_lcd':baseline_lcd,
                      'source_unchanged':True}))
