"""Build/verify the evidence-backed development package; never generate Gerbers.

Copies explicit sources and real outputs only. The manifest remains DESIGN IN
PROGRESS regardless of software test counts while essential design gates are open.
"""
from pathlib import Path, PurePosixPath
import argparse
import datetime
import hashlib
import json
import shutil
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT/'releases/popcalc-rev1-prototype'
MECH = ROOT/'hardware/mechanical/fusion360/Phase27Prototype'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def within(root, name):
    relative=PurePosixPath(name)
    if relative.is_absolute() or '..' in relative.parts or '\\' in name or ':' in name:
        raise ValueError('Unsafe package path: '+name)
    path=root.joinpath(*relative.parts).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Path escapes package: '+name)
    return path


def verify(root, check_sources=True):
    manifest=json.loads((root/'manifest.json').read_text(encoding='utf8'))
    assert manifest['classification']=='DESIGN IN PROGRESS'
    assert not manifest['fabrication_released'] and not manifest['physical_tested']
    assert len({a['file'] for a in manifest['artifacts']})==len(manifest['artifacts'])
    expected={a['file'] for a in manifest['artifacts']} | {'manifest.json','README.md'}
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    assert actual==expected,('Unmanifested or missing package files',sorted(actual-expected),sorted(expected-actual))
    for item in manifest['artifacts']:
        p=within(root,item['file'])
        assert p.is_file() and p.stat().st_size==item['bytes'] and sha(p)==item['sha256'],item['file']
        if check_sources:
            source=within(ROOT,item['source'])
            assert source.is_file() and sha(source)==item['sha256'],('Changed source; rebuild package',item['source'])
    return len(manifest['artifacts'])


def validate_mechanical_reports(native, meshes, repair, motion, fastener):
    """Keep the earlier camera repairs and latest shell fit study distinct.

    Parameter counts alone cannot bind a passed study to a particular archive.
    The final fit report therefore names and hashes the same native document
    subsequently saved, reopened and hashed by the Fusion export validation.
    """
    assert native['result'] == meshes['result'] == 'PASS'
    assert len(motion['positions']) == 49 and not motion['errors']
    assert all(not p['positive_volume_interferences'] for p in motion['positions'])
    assert repair['other_physical_parts_preserved'] and not repair['errors']
    assert repair['parameters'] == 191 and repair['timeline'] == 1517
    assert len(meshes['meshes']) == 31
    native_path = 'hardware/mechanical/fusion360/Phase27Prototype/native/popcalc_phase27_review.f3d'
    calculator = [item for item in native['native']
                  if item['native'].replace('\\', '/') == native_path]
    assert len(calculator) == 1, 'Missing or duplicate current calculator archive validation'
    calculator = calculator[0]
    assert calculator['reopened_in_Fusion'] is True and not calculator['errors']
    assert calculator['parameters'] == fastener['parameters'] == 195
    assert calculator['timeline'] == fastener['timeline'] == 1526
    assert motion['parameters'] == 195 and motion['timeline'] == 1526
    assert all(abs(p['lift_mm'] - i * .25) < 1e-8 for i, p in enumerate(motion['positions']))
    assert fastener['status'] == 'CANDIDATE FIT GEOMETRY; NOT FASTENER/STRENGTH APPROVAL'
    assert fastener['other_89_physical_parts_preserved'] is True
    assert len(fastener['changed_physical_components']) == 2
    assert set(fastener['changed_physical_components']) == {'Front_Shell', 'Rear_Shell'}
    assert len(fastener['after_physical']) == 91
    assert len({item['path'] for item in fastener['after_physical']}) == 91
    assert not fastener['physical_interferences']
    assert not fastener['screw_head_and_shaft_interferences_excluding_intentional_front_pilot']
    assert fastener['native'].replace('\\', '/') == native_path
    assert fastener['native_sha256'] == calculator['sha256'], 'Fit study and reopened archive differ'


def build(destination=DEST):
    sys.path.insert(0,str(ROOT/'firmware/tools'))
    from source_fingerprint import project_inputs
    destination=destination.resolve()
    releases=destination.parent
    releases.mkdir(exist_ok=True)
    stage=releases/('.phase27-stage-'+uuid.uuid4().hex[:12])
    assert stage.resolve().is_relative_to(releases.resolve())
    assert destination.is_relative_to(releases.resolve())
    stage.mkdir()
    electrical_folder=ROOT/'hardware/validation/phase27-current'
    electrical=json.loads((electrical_folder/'audit.json').read_text())
    native=json.loads((MECH/'reports/reopen-validation.json').read_text())
    meshes=json.loads((MECH/'reports/mesh-validation.json').read_text())
    repair=json.loads((MECH/'reports/print-geometry-repair.json').read_text())
    motion=json.loads((MECH/'reports/repaired-motion.json').read_text())
    fastener=json.loads((MECH/'reports/case-fastener-fit.json').read_text())
    assert electrical['protected_files_unchanged']
    assert electrical['flash_integrated'] and electrical['connectivity_identical_to_reference']
    for rel,digest in json.loads((electrical_folder/'source-after.json').read_text()).items():
        assert sha(ROOT/rel)==digest,('Electrical source changed after current audit',rel)
    review_folder=ROOT/'hardware/rev1/proposals/phase27-display-logic/evidence'
    logic_review=json.loads((review_folder/'audit.json').read_text())
    assert logic_review['ERC_errors']==logic_review['ERC_warnings']==0 and logic_review['production_unchanged']
    assert logic_review['unassigned_passive_footprints']==['C801','C802']
    assert all(x['returncode']==0 for x in json.loads((review_folder/'commands.json').read_text()))
    for rel,digest in logic_review['review_source_sha256'].items():
        assert sha(ROOT/rel)==digest,('Isolated display-logic review is stale',rel)
    motor_folder=ROOT/'hardware/rev1/proposals/phase27-motor-logic/evidence'
    motor_review=json.loads((motor_folder/'audit.json').read_text())
    assert motor_review['ERC_errors']==motor_review['ERC_warnings']==0 and motor_review['production_unchanged']
    assert motor_review['static_netlist_truth_cases']==128
    assert motor_review['fault_injection']['rejected_wiring_mutations']==12
    assert not motor_review['GPIO_assignments_changed'] and not motor_review['physical_tested']
    assert all(x['returncode']==0 for x in json.loads((motor_folder/'commands.json').read_text()))
    for rel,digest in motor_review['review_source_sha256'].items():
        assert sha(ROOT/rel)==digest,('Isolated motor-logic review is stale',rel)
    permit_folder=ROOT/'hardware/rev1/proposals/phase27-motor-permit/evidence'
    permit_review=json.loads((permit_folder/'audit.json').read_text())
    assert permit_review['ERC_errors']==permit_review['ERC_warnings']==0
    assert permit_review['production_unchanged'] and not permit_review['physical_tested']
    assert permit_review['model_tests']==13 and permit_review['wiring_mutations_rejected']==8
    assert 'Open RSET' in permit_review['known_counterexample']
    assert all(x['returncode']==0 for x in json.loads((permit_folder/'commands.json').read_text()))
    for rel,digest in permit_review['review_source_sha256'].items():
        assert sha(ROOT/rel)==digest,('Isolated motor-permit review is stale',rel)
    validate_mechanical_reports(native,meshes,repair,motion,fastener)
    for item in meshes['meshes']:
        assert sha(ROOT/item['stl'])==item['sha256'],('Changed mesh after validation',item['stl'])
    for item in native['STEP']+native['native']:
        rel=item.get('step',item.get('native'))
        assert sha(ROOT/rel)==item['sha256'],('Changed CAD export after reopen validation',rel)
    expected_native={'firmware/'+rel:digest for rel,digest in project_inputs(ROOT/'firmware').items()}
    for mode in ['native','acceptance','live']:
        folder=ROOT/'firmware/validation/phase27'/mode
        assert json.loads((folder/'source-sha256.json').read_text())==expected_native,('Stale test input set',mode)
        results=json.loads((folder/'results.json').read_text())
        assert results and all(r['returncode']==0 for r in results),('Test mode failed',mode)
    artifacts={}
    def add(source, target, status):
        source=source.resolve()
        assert source.is_file(),source
        relative=source.relative_to(ROOT).as_posix()
        dest=within(stage,target)
        if target in artifacts:
            assert artifacts[target]['source']==relative
            return
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,dest)
        artifacts[target]={'file':target,'source':relative,'bytes':dest.stat().st_size,
                           'sha256':sha(dest),'verification':status}
    # Preserve original relative library/sheet paths under a self-contained source directory.
    for name in ['popcalc.kicad_pro','popcalc.kicad_sch','popcalc.kicad_pcb','popcalc.kicad_dru','sym-lib-table','fp-lib-table']:
        add(ROOT/'hardware'/name,'hardware/source/'+name,'UNRELEASED ELECTRICAL SOURCE; CURRENT ERC/DRC EVIDENCE INCLUDED')
    for folder in ['schematics','libraries']:
        for source in sorted((ROOT/'hardware'/folder).rglob('*')):
            if source.is_file() and source.suffix in ['.kicad_sch','.kicad_sym','.kicad_mod']:
                add(source,'hardware/source/'+source.relative_to(ROOT/'hardware').as_posix(),'UNRELEASED ELECTRICAL SOURCE')
    for phase in ['phase23b','phase23d','phase27-stepper','phase27-usb','phase27-display-logic','phase27-motor-logic','phase27-motor-permit']:
        for source in sorted((ROOT/'hardware/rev1/proposals'/phase).rglob('*')):
            if source.is_file() and (source.suffix in ['.kicad_sch','.kicad_pro','.kicad_sym','.kicad_mod','.csv','.md'] or source.name in ['sym-lib-table','fp-lib-table']):
                add(source,'hardware/review-only/'+phase+'/'+source.relative_to(ROOT/'hardware/rev1/proposals'/phase).as_posix(),
                    'UNAPPROVED ISOLATED REVIEW; DO NOT MERGE OR ORDER')
    for source in sorted((ROOT/'firmware').rglob('*')):
        rel=source.relative_to(ROOT/'firmware')
        if not source.is_file() or any(p.startswith(('build','validation','preview-session','__pycache__','.')) for p in rel.parts):
            continue
        if source.suffix in ['.cpp','.hpp','.h','.c','.inc','.py','.json','.txt','.md','.csv','.html','.js','.css','.cmake','.lock','.yml','.yaml'] or source.name.startswith(('sdkconfig','Kconfig')):
            add(source,'firmware/source/'+rel.as_posix(),'HOST TESTED / CROSS-COMPILED CORE; PHYSICAL PERIPHERALS UNAVAILABLE')
    for profile in ['rev3','legacy','rev3-diagnostics']:
        evidence=ROOT/'firmware/validation/phase27/target'/('diagnostics-build.json' if profile=='rev3-diagnostics' else profile+'-build.json')
        metadata=json.loads(evidence.read_text())
        assert metadata['returncode']==0 and not metadata['flashed'],profile
        assert metadata['source_sha256']==project_inputs(ROOT/'firmware',
             'rev3' if profile=='rev3-diagnostics' else profile,profile=='rev3-diagnostics'),('Stale build input set',profile)
        for rel,digest in metadata['source_sha256'].items():
            assert sha(ROOT/'firmware'/rel)==digest,('Changed source since target build',profile,rel)
        folder=ROOT/'firmware'/('build-'+profile)
        assert sha(folder/'popcalc.bin')==metadata['binary_sha256'],profile
        for rel in ['popcalc.bin','popcalc.elf','popcalc.map','bootloader/bootloader.bin',
                    'partition_table/partition-table.bin','flasher_args.json']:
            add(folder/rel,'firmware/binaries/'+profile+'/'+rel,'CROSS-COMPILED DEVELOPMENT BUILD; NOT FLASHED; IDENTIFY DEVICE FIRST')
    for name in ['popcalc_host.exe','popcalc_photo_tool.exe']:
        add(ROOT/'firmware/build-host-phase13'/name,'firmware/host-tools/'+name,'WINDOWS HOST TOOL; NOT ESP32 FIRMWARE OR PHYSICAL PERIPHERAL DRIVER')
    for source in sorted((MECH/'native').glob('*.f3d')):
        add(source,'mechanical/native/'+source.name,'NATIVE FUSION SAVED AND REOPENED; CAD ONLY')
    for sub in ['step','print-fit']:
        for source in sorted((MECH/'exports'/sub).glob('*')):
            if source.is_file():
                add(source,'mechanical/'+sub+'/'+source.name,'FUSION STEP REOPEN / STL TOPOLOGY CHECK; FIT STUDY ONLY')
    for source in sorted((MECH/'scripts').glob('*.py')):
        add(source,'mechanical/reproducibility/'+source.name,'EXECUTED IN FUSION; SEE ONE-SHOT SCRIPT AND BASELINE REQUIREMENTS')
    for source in sorted((MECH/'views').glob('*.png')):
        add(source,'mechanical/views/'+source.name,'ACTUAL FUSION VIEW; NOT PHYSICAL TESTING')
    add(electrical_folder/'prototype-parts-review.csv','bom/production-parts-REVIEW-ONLY.csv',
        'SOURCE-DERIVED REFERENCES; MISSING SELECTIONS / UNKNOWN PRICES; NOT AN ORDER BOM')
    for name in ['pcb-stackup.md','four-layer-conversion.md']:
        add(ROOT/'hardware/docs'/name,'manufacturing/constraints/'+name,
            'APPROVED LAYER COUNT; PROVISIONAL FACTORY STACK/ROUTING CONSTRAINTS; NOT FABRICATION DATA')
    add(ROOT/'hardware/validation/phase27/keyboard-move-proposal.csv','hardware/manual-key-placement-PROPOSAL.csv',
        'REVIEW ONLY; NO PCB MOVES APPLIED')
    add(ROOT/'hardware/validation/phase27/keyboard-preview-browser-full.png','testing/keyboard/keyboard-preview-browser-full.png',
        'ACTUAL BROWSER VIEW / HOST SIMULATION')
    for name in ['phase27_electrical_audit.py','phase27_parts_review.py','phase27_keyboard_alignment.py',
                 'phase27_keyboard_alignment_test.py','phase27_validate_meshes.py','run_phase27_fusion.py','fusion_mcp_client.py','phase27_stepper_review.py','phase27_usb_review.py','phase27_integrate_flash.py','phase27_display_logic_review.py','phase27_motor_logic_review.py','phase27_motor_logic_review_test.py','phase27_motor_permit_review.py','phase27_motor_permit_test.py']:
        add(ROOT/'hardware/tools'/name,'testing/tools/hardware/'+name,'REPOSITORY-ROOT REPRODUCTION TOOL; ORIGINAL SOURCE PATH IN MANIFEST')
    for rel in ['hardware/docs/keyboard-mapping.csv','hardware/mechanical/keypad-spacing-review/key-coordinates-proposed.csv']:
        add(ROOT/rel,'testing/inputs/'+Path(rel).name,'SOURCE GEOMETRY/IDENTITY INPUT; KEEP ORIGINAL REPOSITORY PATH FOR TOOLS')
    for name in ['phase27-prototype-completion.md','phase27-home-build.md','phase27-firmware.md',
                 'phase27-electrical.md','phase27-keyboard-alignment.md','phase27-mechanical.md','phase27-exam-threat-model.md',
                 'phase27-photo-storage.md','phase27-stepper-driver.md','phase27-usb-connector.md','phase27-case-fastener.md']:
        add(ROOT/'docs'/name,'documentation/'+name,'ENGINEERING HANDOVER; OPEN GATES APPLY')
    add(ROOT/'docs/phase27-home-build.md','assembly/staged-home-build.md','PREPARED STAGED PROCEDURE; NOT EXECUTED; RELEASE GATES APPLY')
    for folder,prefix in [(ROOT/'firmware/validation/phase27','testing/firmware'),
                          (ROOT/'hardware/validation/phase27-electrical','testing/electrical'),
                          (electrical_folder,'testing/electrical-current'),
                          (ROOT/'hardware/validation/phase27-integration','testing/electrical-integration'),
                          (ROOT/'hardware/validation/phase27','testing/keyboard'),
                          (ROOT/'firmware/validation/phase27-continuation','testing/media'),
                          (ROOT/'hardware/rev1/proposals/phase27-stepper/evidence','testing/stepper-review'),
                          (ROOT/'hardware/rev1/proposals/phase27-usb/evidence','testing/usb-review'),
                          (ROOT/'hardware/rev1/proposals/phase27-case-fastener','testing/case-fastener-review'),
                          (ROOT/'hardware/rev1/proposals/phase27-display-logic/evidence','testing/display-logic-review'),
                          (ROOT/'hardware/rev1/proposals/phase27-motor-logic/evidence','testing/motor-logic-review'),
                          (ROOT/'hardware/rev1/proposals/phase27-motor-permit/evidence','testing/motor-permit-review'),
                          (MECH/'reports','testing/mechanical')]:
        for source in sorted(folder.rglob('*')):
            if source.is_file() and source.suffix in ['.json','.log','.csv','.txt','.png','.svg','.pdf','.net','.md']:
                status = ('UNAPPROVED ISOLATED REVIEW EVIDENCE; NOT A PRODUCTION ASSIGNMENT OR PHYSICAL TEST'
                          if prefix in ['testing/usb-review','testing/case-fastener-review','testing/display-logic-review','testing/motor-logic-review','testing/motor-permit-review'] else
                          'ACTUAL LOG/EVIDENCE; READ RESULT AND LIMITATIONS')
                if source.suffix=='.md':status='ENGINEERING NOTES / PROPOSAL; NOT ADOPTION OR PHYSICAL VERIFICATION'
                add(source,prefix+'/'+source.relative_to(folder).as_posix(),status)
    for source in sorted((ROOT/'hardware/validation/phase27-continuation/battery').glob('*')):
        if source.is_file():
            add(source,'hardware/review-only/battery/'+source.name,'UNAPPROVED PACK COMPARISON; CURRENT LIMIT FAILS PRESENT PEAK ASSUMPTIONS')
    for source in sorted((ROOT/'hardware/validation/phase27-continuation').glob('*.json')):
        add(source,'testing/continuation/'+source.name,'CONTINUATION SOURCE / STORAGE OFFLOAD / REVIEW EVIDENCE; SEE SCOPE')
    for name in ['phase27_package.py','phase27_package_test.py','phase27_refresh_inventory.py','phase27_resource_snapshot.py']:
        add(ROOT/'tools'/name,'testing/tools/'+name,'CHECKED PACKAGE BUILDER/VERIFIER')
    gates=[
        {'id':'electrical','state':'BLOCKED','evidence':{'unassigned_footprints':len(electrical['native']['unassigned']),
         'unconnected_items':electrical['PCB_DRC']['unconnected_items'],'parity_findings':electrical['PCB_DRC']['schematic_parity']},
         'closure':'Approve and integrate exact parts/interfaces, complete owner-controlled layout and validate schematic/PCB parity.'},
        {'id':'battery','state':'BLOCKED','closure':'Supplier-controlled finished protected pack/NTC/expansion drawing; native fit. 6.5mm study remains 0.3mm interference.'},
        {'id':'keyboard','state':'BLOCKED','closure':'Owner reviews/applies 44 exact XY moves; resolve 0.045mm seating datum, stroke stack and physical coupons.'},
        {'id':'camera','state':'BLOCKED','closure':'Exact raw-head pinout/carrier/driver, approved motor/end-sensing/current protection and dynamically qualified cable.'},
        {'id':'display','state':'BLOCKED','closure':'Approve mating connector, exact rails/reset/backlight/sequence and perform identified-panel bring-up.'},
        {'id':'manufacturing','state':'NOT_RELEASED','closure':'Owner placement/routing plus DFM, approved material/process/fasteners, tolerances, and required release review.'},
        {'id':'physical','state':'NOT_EXECUTED','closure':'Follow staged bench and assembly procedures; no flashing/power/charging was performed.'},
    ]
    manifest={'schema':1,'generated_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'classification':'DESIGN IN PROGRESS','fabrication_released':False,'physical_tested':False,
              'description':'Evidence-backed development handoff, not a complete order/build package.',
              'gates':gates,'artifacts':list(artifacts.values())}
    (stage/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
    (stage/'README.md').write_text(
        '# pop!calc Rev1 development package\n\n**DESIGN IN PROGRESS — NOT FOR FABRICATION.**\n\n'
        'Start with [the completion plan](documentation/phase27-prototype-completion.md) and the gates in [the manifest](manifest.json). '
        'The package contains real source, native Fusion archives, fit-study geometry, tested calculator/motor-control '
        'software, tested host photo-file storage/export, cross-compiled development images and actual evidence. It does not contain a qualified complete '
        'camera/display/pack system, finished PCB layout, Gerbers or an order-ready BOM.\n\n'
        '- [Staged assembly and bench guide](assembly/staged-home-build.md)\n'
        '- [Native Fusion calculator](mechanical/native/popcalc_phase27_review.f3d)\n'
        '- [Native process coupons](mechanical/native/popcalc_phase27_fit_coupons.f3d)\n'
        '- [Unreleased source-derived parts review](bom/production-parts-REVIEW-ONLY.csv)\n\n'
        'Preserve the original relative paths when using the hardware source. The documentation links refer to the '
        'full repository; each artifact is traceable through its manifest source path. Use the repository for builds. '
        'Do not flash until the exact module/silicon/profile and interfaces are identified. Keep JP1 open and charging disabled.\n\n'
        'From the repository: `python tools/phase27_package.py --verify`. For a copied standalone package: '
        '`python <path-to-repository>/tools/phase27_package.py --verify --package <this-directory> --standalone`.\n',encoding='utf8')
    count=verify(stage)
    if destination.exists():
        # Never silently absorb or delete user-added/stale files. Preserve a
        # complete previous, verified package through an in-directory rename.
        verify(destination,check_sources=False)
        previous=releases/('.popcalc-rev1-prototype-previous-'+uuid.uuid4().hex[:12])
        assert previous.resolve().is_relative_to(releases.resolve())
        destination.rename(previous)
    stage.rename(destination)
    return count


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify',action='store_true')
    parser.add_argument('--standalone',action='store_true')
    parser.add_argument('--package',type=Path,default=DEST)
    args=parser.parse_args()
    count=verify(args.package,not args.standalone) if args.verify else build(args.package)
    print(json.dumps({'artifacts_verified':count,'classification':'DESIGN IN PROGRESS','fabrication_released':False}))
