"""Refresh explicit Phase27 hashes against the preserved prior SD manifest.

This is an artifact inventory, not a claim of authorship or a Git reset/diff.
The live agent handoff remains outside the immutable release package.
"""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import datetime

ROOT=Path(__file__).resolve().parents[1]
BASE=Path(r'D:/popcalc-offload/phase27-image-viewer-baseline')
OUTPUT=ROOT/'hardware/validation/phase27/files-created-or-modified.json'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__=='__main__':
    sys.path.insert(0,str(ROOT/'firmware/tools'))
    from source_fingerprint import project_inputs
    firmware=ROOT/'firmware';verification={}
    expected={'firmware/'+k:v for k,v in project_inputs(firmware).items()}
    for mode in ('native','acceptance','live'):
        folder=firmware/'validation/phase27'/mode
        assert json.loads((folder/'source-sha256.json').read_text())==expected,('Stale source fingerprint',mode)
        assert all(x['returncode']==0 for x in json.loads((folder/'results.json').read_text())),mode
        verification[mode]={'passed':True,'project_input_files':len(expected)}
    for name,profile,diagnostics in [('rev3','rev3',False),('legacy','legacy',False),('diagnostics','rev3',True)]:
        metadata=json.loads((firmware/'validation/phase27/target'/(name+'-build.json')).read_text())
        assert metadata['returncode']==0 and metadata['source_sha256']==project_inputs(firmware,profile,diagnostics),name
        build=firmware/('build-'+('rev3-diagnostics' if diagnostics else profile))
        assert sha(build/'popcalc.bin')==metadata['binary_sha256'],name
        verification[name]={'passed':True,'project_input_files':len(metadata['source_sha256']),
                            'binary_bytes':metadata['binary_bytes'],'flashed':False}
    (firmware/'validation/phase27/fingerprint-verification.json').write_text(json.dumps(
        {'result':'PASS','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
         'fingerprint_scope_version':3,'checks':verification,'physical_tested':False},indent=2)+'\n')
    prior_manifest=BASE/'manifest-before.json'
    prior=json.loads(prior_manifest.read_text())
    known={item['source']:item['sha256'] for item in prior['artifacts']}
    old=json.loads(OUTPUT.read_text())
    backup=BASE/'files-inventory-before-current.json'
    if not backup.exists():shutil.copy2(OUTPUT,backup)
    paths=set(known)
    for group in ('modified_existing','new_source_or_artifacts'):
        paths.update(item['path'] for item in old[group])
    for folder in ['firmware/components/media','firmware/tests','firmware/host','firmware/tools',
                   'hardware/mechanical/fusion360/Phase27Prototype',
                   'hardware/validation/phase27-current','hardware/validation/phase27-integration',
                   'hardware/validation/phase27-continuation',
                   'hardware/rev1/proposals/phase27-usb','hardware/rev1/proposals/phase27-case-fastener',
                   'hardware/rev1/proposals/phase27-display-logic','hardware/rev1/proposals/phase27-motor-logic',
                   'hardware/rev1/proposals/phase27-motor-permit']:
        for path in (ROOT/folder).rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts and 'baseline' not in path.relative_to(ROOT/folder).parts:
                if path.suffix.lower() in {'.cpp','.hpp','.c','.h','.py','.json','.md','.txt','.csv','.png','.log',
                                          '.pdf','.svg','.net','.f3d','.step','.stl','.html','.js','.css','.kicad_sch','.kicad_pro','.kicad_sym','.kicad_mod'} or path.name in {'sym-lib-table','fp-lib-table'}:
                    paths.add(path.relative_to(ROOT).as_posix())
    for folder,pattern in [('docs','phase27*.md'),('hardware/tools','phase27*.py'),('tools','phase27*.py')]:
        paths.update(p.relative_to(ROOT).as_posix() for p in (ROOT/folder).glob(pattern) if p.is_file())
    paths.add('hardware/validation/phase27-research/sourcing-verification.md')
    paths.discard(OUTPUT.relative_to(ROOT).as_posix());paths.discard('docs/AI_HANDOFF.md')
    entries=[]
    for relative in sorted(paths):
        path=ROOT/relative
        if path.is_file():entries.append({'path':relative,'bytes':path.stat().st_size,'sha256':sha(path)})
    changed=[{**item,'prior_package_sha256':known[item['path']]} for item in entries
             if item['path'] in known and item['sha256']!=known[item['path']]]
    unlisted=[item for item in entries if item['path'] not in known]
    audit=json.loads((ROOT/'hardware/validation/phase27-current/audit.json').read_text())
    for relative,digest in json.loads((ROOT/'hardware/validation/phase27-current/source-after.json').read_text()).items():
        assert sha(ROOT/relative)==digest,relative
    result={'scope':'Current Phase27 artifact hashes and comparison with a preserved prior SD package; not authorship or a complete repository diff.',
            'prior_manifest':str(prior_manifest),'prior_manifest_sha256':sha(prior_manifest),
            'observed_git_HEAD':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
            'modified_existing':changed,'new_source_or_artifacts':unlisted,
            'all_listed_current_files':entries,
            'live_agent_handoff':{'path':'docs/AI_HANDOFF.md','qualification':'Mutable coordination log; intentionally outside the hash-bound release artifacts'},
            'release_package':r'D:\popcalc-offload\releases\popcalc-rev1-prototype\manifest.json',
            'current_read_only_audit_preserved_production_files':audit['protected_files_unchanged'],
            'PCB_sha256':audit['pcb_sha256_after'],'physical_tested':False,'fabrication_released':False}
    OUTPUT.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'listed_files':len(entries),'changed_since_prior_package':len(changed),
                      'not_in_prior_package':len(unlisted),'PCB_unchanged':True}))
