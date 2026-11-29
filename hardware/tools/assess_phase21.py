"""Read-only source assessment and preservation check. Writes Phase21 evidence only."""
from pathlib import Path
import collections,csv,hashlib,json
import sexpdata as s

R=Path(__file__).resolve().parents[2]; V=R/'hardware/validation/phase21'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(z for z in x if tag(z)==k)

before=read(V/'source-before.json')
changed=[name for name,h in before.items() if not (R/name).is_file() or sha(R/name)!=h]
assert not changed,changed
new=[]
for base in ['hardware','docs','firmware']:
    for p in (R/base).rglob('*'):
        if not p.is_file() or V in p.parents:continue
        rel=p.relative_to(R)
        if any(x.startswith('build') or x in ['.venv','__pycache__','node_modules'] for x in rel.parts):continue
        if rel.as_posix() not in before:new.append(rel.as_posix())
assert set(new)<={'hardware/tools/inspect_phase21_native.py','hardware/tools/assess_phase21.py','docs/phase21-handover.md'},new

def net(path):
    d=s.loads(path.read_text(encoding='utf8')); ns=one(d,'nets')[1:]
    membership={(one(z,'ref')[1],str(one(z,'pin')[1])):one(n,'name')[1]
                for n in ns for z in n if tag(z)=='node'}
    return {one(c,'ref')[1]:c for c in one(d,'components')[1:]},ns,membership
c,n,pins=net(V/'current.net'); old,oldn,oldpins=net(R/'hardware/validation/phase20/final.net')
assert c==old and pins==oldpins and len(n)==len(oldn)==164
missing=sorted(ref for ref,v in c.items() if not any(tag(x)=='footprint' and x[1] for x in v))
assert set(missing)=={'J1','J2','J3','J4','JP1','SW50','SW51','SW52','SW53','D50'}
erc=read(V/'erc.json');violations=[x for sh in erc['sheets'] for x in sh['violations']]
drc=read(V/'drc.json');native=read(V/'native-inspection.json')
assert len(violations)==150 and all(v['severity']=='warning' for v in violations)
assert [len(drc[x]) for x in ['violations','unconnected_items','schematic_parity']]==[0,341,52]
assert native['copper_layers']==2 and native['tracks_and_vias']==native['zones']==0
assert not native['u4_on_pcb']
for gap in native['rnm_library_gaps']:assert abs(gap['minimum_copper_gap_mm']-.15)<1e-8

# Arithmetic sensitivity only: old shell assumptions, no new enclosure geometry.
inside=14-1-.8
remaining=inside-6-.7-.4-1.6
height=dict(scope='Illustrative overlap sections; not a Fusion fit or supplier maximum',
    assumptions_mm=dict(body=14,front_wall=1,rear_wall=.8,pack_nominal_only=6,
                        swelling_unqualified=.7,total_insulation_unqualified=.4,pcb_nominal=1.6),
    internal_depth_mm=round(inside,4),remaining_before_components_carrier_travel_mm=round(remaining,4),
    remaining_if_module_overlaps_pack_mm=round(remaining-3.3-.1,4),
    remaining_if_lcd_max_overlaps_pack_mm=round(remaining-3.8,4),
    old_pack_allocation_mm=5.3,nominal_increase_mm=.7,
    shared_device_z=None,qualified_pack_maximum_mm=None)
(V/'height-sensitivity.json').write_text(json.dumps(height,indent=2)+'\n')
gates=[
 ('G1','module revision','Identify actual module, silicon and VO4 reset/sleep behavior','Supplier schematic and actual module identification','Before electrical closure'),
 ('G2','battery and shared Z','Approve exact protected pack, maximum swollen envelope, harness/NTC and Fusion sections','Supplier drawing plus unified-board Z/assembly study','Before connector locations/stack thickness'),
 ('G3','camera and motor','Approve selected-head pinout/support circuitry, motor/control/limits and dynamic flex','Head and actuator data; cable impedance and bend/cycle specifications','Before camera connector or routing corridors'),
 ('G4','display','Confirm exact non-touch revision, mate/contact side, rail/reset/backlight requirements and DSI mode','Delivered-part drawing and approved power circuit','Before display connector/DSI layout'),
 ('G5','SD domain','Choose complete bank/power/isolation strategy including EN1/2 and LCD enable','Reset/brownout/off-state truth table plus approved parts','Before SD or shared-bank layout'),
 ('G6','ten missing footprints','Select J1-J4 JP1 SW50-SW53 D50 from existing contracts','MPN, native pad mapping, height and access','Before mechanically fixed placement'),
 ('G7','fabrication','Confirm RNM copper/mask/stencil, stack material and impedance capability','Written fabricator and assembler DFM acceptance','Before layout rules and layer decision'),
 ('G8','layer count','Choose conditional two-layer investigation or recommended four-layer risk reduction','Approved stack and complete reference-path/corridor review','Before production layout'),
 ('G9','power and protection','Approve current/source/thermal budget including camera motor and backlight; charging remains disabled','Worst-case supply, NTC, protection and thermal calculations','Before power copper/charge permission'),
 ('G10','RF and service','Resolve antenna window/keepout and service power-off behavior','Antenna documentation and full insertion/service access study','Before placement freeze')]
with (V/'decision-gates.csv').open('w',newline='',encoding='utf8') as f:
    w=csv.writer(f);w.writerow(['id','decision','required_resolution','evidence','deadline']);w.writerows(gates)
result=dict(date='2026-10-21',scope='Read-only engineering assessment; design unchanged',
    existing_files_hash_verified=len(before),existing_files_changed=changed,new_non_evidence_files=sorted(new),
    references=len(c),nets=len(n),pin_net_memberships=len(pins),unassigned=missing,
    ERC=dict(errors=0,warnings=len(violations),types=dict(collections.Counter(x['type'] for x in violations))),
    DRC={x:len(drc[x]) for x in ['violations','unconnected_items','schematic_parity']},
    PCB_sha256=sha(R/'hardware/popcalc.kicad_pcb'),native_inspection=native,
    two_layer_feasibility='CONDITIONAL; not demonstrated',
    engineering_recommendation='Four layers for complete feature set; user decision, not adopted',
    electrical_closure='BLOCKED',manufacturing_release='BLOCKED',physical_validation=False)
(V/'assessment.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
