"""Exact-solid keeper locks, rear opening and service paths in native Fusion.

Copies assembly-context BReps into a disposable direct-design document. Never
drives source joints or changes source occurrences. State/geometry restored by
closing only the disposable document. No fatigue/process/overtravel approval.
"""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-guide-keepers')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def run(_context: str):
    m=Power();app=m.app;product=app.activeDocument
    construction=json.loads((OUT/'construction.json').read_text(encoding='utf8'))
    assert product.dataFile.name=='pop!calc'
    assert m.d.userParameters.count==construction['parameters']
    assert m.d.timeline.count==construction['timeline']
    # After publication, bind a rerun to the immutable saved cloud version and
    # parameter contract, rather than reporting an old candidate hash for an
    # unrelated or subsequently edited calculator.
    if (OUT/'exports.json').exists():
        exported=json.loads((OUT/'exports.json').read_text(encoding='utf8'))
        assert product.dataFile.id==exported['lineage']
        assert product.dataFile.versionNumber==exported['version'] and not product.isModified
        assert {p.name:p.expression for p in m.d.userParameters}==exported['parameter_expressions']
    assert not m.errors(),m.errors()
    assert hashlib.sha256(Path(construction['candidate_native']).read_bytes()).hexdigest()==construction['candidate_sha256']
    assert not m.hits(m.physical())
    was_modified=product.isModified
    tmp=adsk.fusion.TemporaryBRepManager.get()
    copies=[]
    for o in m.physical():
        if o.component.name.startswith('Editable_Legends'):continue
        side=(o.nativeObject or o).attributes.itemByName('Phase27','guide_keeper_side')
        for b in o.component.bRepBodies:
            proxy=b.createForAssemblyContext(o)
            copy=tmp.copy(proxy)
            assert copy
            assert max(abs(a-b) for a,b in zip(m.bbox(proxy),m.bbox(copy)))<1e-5
            copies.append({'path':o.fullPathName,'name':o.component.name,'body':copy,'side':side.value if side else None})
    doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    d=adsk.fusion.Design.cast(app.activeProduct)
    d.designType=adsk.fusion.DesignTypes.DirectDesignType
    records=[]
    for i,item in enumerate(copies):
        oc=d.rootComponent.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        oc.component.name=item['name']+'__service_'+str(i)
        body=oc.component.bRepBodies.add(item['body'])
        assert body
        # Interference results can return native bodies without an assembly
        # context; unique body names retain an unambiguous source identity.
        body.name=oc.component.name
        records.append({k:v for k,v in {**item,'occurrence':oc,'body':body}.items()})
    def move(items,x=0,z=0):
        for r in items:
            mt=adsk.core.Matrix3D.create();mt.translation=adsk.core.Vector3D.create(x/10,0,z/10)
            r['occurrence'].transform2=mt
        adsk.doEvents()
    def bbox(r):return m.bbox(r['occurrence'])
    def overlaps(a,b):return all(min(a[i+3],b[i+3])-max(a[i],b[i])>1e-6 for i in range(3))
    def hits(moving,scope):
        # Include only fixed bodies whose boxes can overlap a moved body. Kernel
        # interference then uses the exact solids, including slots and bores.
        candidates=[r for r in scope if r not in moving and any(overlaps(bbox(r),bbox(a)) for a in moving)]
        selected=moving+candidates
        if len(selected)<2:
            # No fixed body even has positive bounding-box overlap. Fusion
            # correctly rejects a one-body interference collection; disjoint
            # containing boxes already prove no positive-volume collision.
            return []
        col=adsk.core.ObjectCollection.create()
        for r in selected:col.add(r['body'].createForAssemblyContext(r['occurrence']))
        inp=d.createInterferenceInput(col);inp.areCoincidentFacesIncluded=False
        out=[]
        for h in d.analyzeInterference(inp):
            if h.interferenceBody.volume<1e-8:continue
            def label(b):return b.assemblyContext.component.name if b.assemblyContext else b.name
            a,b=label(h.entityOne),label(h.entityTwo)
            if any((x in a and y in b) or (x in b and y in a) for x,y in [('15_dynamic','16_dynamic'),('17_camera_tail_exit_PLACEHOLDER','18_camera_tail_exit_CLEARANCE')]):continue
            out.append({'a':a,'b':b,'overlap_mm3':h.interferenceBody.volume*1000})
        return out
    keepers=[r for r in records if r['side']]
    guide=next(r for r in records if r['name'].startswith('P26_KEYED_GUIDE'))
    rear=next(r for r in records if r['name']=='Rear_Shell')
    front=next(r for r in records if r['name']=='Front_Shell')
    assert len(keepers)==6
    result={'method':'Exact world-context Fusion BRep copies; temporary direct-design document',
            'source_native_sha256':construction['candidate_sha256'],
            'copy_count':len(records),'expected_locks':[],'service':[],
            'physical_tested':False,'manufacturing_release':False}
    def checkpoint(stage):
        (OUT/'service-progress.json').write_text(json.dumps({'stage':stage,**result},indent=2),encoding='utf8')
    checkpoint('copied source solids')
    for i,r in enumerate(keepers):
        sign=1 if r['side']=='LEFT' else -1
        move([r],x=sign*.15)
        hh=hits([r],[r,rear,front,guide])
        assert any('Rear_Shell' in h['a']+h['b'] for h in hh),(r['path'],hh)
        result['expected_locks'].append({'test':'Closed rear pin blocks inward withdrawal','part':r['path'],'attempted_mm':.15,'interferences':hh})
        move([r])
        move([r],x=-sign*.15)
        hh=hits([r],[r,front])
        assert any('Front_Shell' in h['a']+h['b'] for h in hh),(r['path'],hh)
        result['expected_locks'].append({'test':'Channel closed end blocks outward withdrawal','part':r['path'],'attempted_mm':.15,'interferences':hh})
        move([r])
        checkpoint('verified keeper lock '+str(i+1))
    # Worst nominal freeplay includes the keeper moving to its slot ceiling.
    move(keepers,z=.02);move([guide],z=.05)
    hh=hits([guide],[guide]+keepers)
    assert any('REMOVABLE_GUIDE_KEEPER' in h['a']+h['b'] for h in hh),hh
    result['expected_locks'].append({'test':'Keeper ceiling limits guide lift after0.04mm combined nominal freeplay',
                                     'guide_attempt_mm':.05,'keeper_offset_mm':.02,'interferences':hh})
    move(keepers);move([guide])
    # Rear is unpowered and its screws/harness have already been released.
    rear_scope=[r for r in records if not r['name'].startswith(('Nominal_605090','Battery_SIDE_RETENTION'))]
    for i in range(41):
        dz=i*.5
        move([rear],z=dz);hh=hits([rear],rear_scope)
        result['service'].append({'scenario':'Rear cover lifts vertically; battery/harness removed','offset_mm':dz,'interferences':hh})
        assert not hh,(dz,hh)
        checkpoint('rear lift '+str(dz))
    move([rear])
    # PCB removal prerequisites are unchanged from the existing service study.
    pcb=[r for r in records if r['name'].startswith(('popcalc_PCB','U1_','F1_'))]
    pcb_scope=[r for r in records if r is not rear and not r['name'].startswith(('Nominal_605090','Battery_SIDE_RETENTION')) and 'Pop_Up_Camera' not in r['path']]
    for dz in [0,1,3,8,20]:
        move(pcb,z=dz);hh=hits(pcb,pcb_scope)
        result['service'].append({'scenario':'PCB lift after rear, camera and battery removed','offset_mm':dz,'interferences':hh})
        assert not hh,(dz,hh)
    move(pcb)
    # Blades slide inward before they are lifted. Do not claim a straight lift
    # through the front roof, or a removal path through an installed PCB.
    no_pcb=[r for r in records if r is not rear and r not in pcb and not r['name'].startswith(('Nominal_605090','Battery_SIDE_RETENTION'))]
    for n,r in enumerate(keepers):
        sign=1 if r['side']=='LEFT' else -1
        for i in range(17):
            dx=sign*i*.25
            move([r],x=dx);hh=hits([r],no_pcb)
            result['service'].append({'scenario':'Keeper slides inward with PCB/rear removed','part':r['path'],'x_mm':dx,'z_mm':0,'interferences':hh})
            assert not hh,(r['path'],dx,hh)
        for dz in [0,.5,1,2,4,8]:
            move([r],x=sign*4,z=dz);hh=hits([r],no_pcb)
            result['service'].append({'scenario':'Keeper lifts after4mm inward release','part':r['path'],'x_mm':sign*4,'z_mm':dz,'interferences':hh})
            assert not hh,(r['path'],dz,hh)
        move([r]);checkpoint('keeper service '+str(n+1))
    guide_scope=[r for r in no_pcb if r not in keepers]
    for i in range(25):
        dz=i*.25
        move([guide],z=dz);hh=hits([guide],guide_scope)
        result['service'].append({'scenario':'Guide lifts after six blades removed','offset_mm':dz,'interferences':hh})
        assert not hh,(dz,hh)
    move([guide])
    checkpoint('all service paths checked')
    product.activate();doc.close(False)
    assert product.isModified==was_modified
    result['source_modified_flag_preserved']=True
    result['service_poses']=len(result['service'])
    result['expected_lock_cases']=len(result['expected_locks'])
    result['limits']=['Discrete rigid poses, not strength or assembly-force measurements',
                      'Source uses a substrate and selected component envelopes, not a populated routed PCB',
                      'Actual fastener release, harness slack, print fits, blade stiffness and switch overtravel remain unqualified']
    (OUT/'service.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['expected_locks','service']}))
