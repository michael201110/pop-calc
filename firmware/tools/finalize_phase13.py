"""Fingerprint the validated partial milestone; do not infer device execution."""
from pathlib import Path
import csv,datetime,hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];F=R/'firmware';V=F/'validation/phase13'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
paths='''
.gitignore
README.md
firmware/README.md
firmware/CMakeLists.txt
firmware/components/calculator/advanced.cpp
firmware/components/calculator/expression.cpp
firmware/components/calculator/graph.cpp
firmware/components/calculator/include/pc/work.hpp
firmware/components/display/display.cpp
firmware/components/display/include/pc/display.hpp
firmware/components/input/input.cpp
firmware/components/input/include/pc/keymap.inc
firmware/components/storage/CMakeLists.txt
firmware/components/storage/session.cpp
firmware/components/storage/include/pc/storage.hpp
firmware/components/ui/CMakeLists.txt
firmware/components/ui/ui.cpp
firmware/components/ui/math_layout.cpp
firmware/components/ui/interaction.cpp
firmware/components/ui/runtime.cpp
firmware/components/ui/session.cpp
firmware/components/ui/include/pc/ui.hpp
firmware/components/ui/include/pc/math_layout.hpp
firmware/components/ui/include/pc/runtime.hpp
firmware/main/main.cpp
firmware/main/Kconfig.projbuild
firmware/host/main.cpp
firmware/host/allocation.cpp
firmware/host/allocation.hpp
firmware/host/index.html
firmware/tests/tests.cpp
firmware/tests/preview_test.py
firmware/tests/phase11_preview_test.py
firmware/tests/phase12_preview_test.py
firmware/tests/host_modes_test.py
firmware/tests/phase13_tests.cpp
firmware/tests/phase13_acceptance.py
firmware/tools/build_host.py
firmware/tools/component_files.py
firmware/tools/preview.py
firmware/tools/benchmark.py
firmware/tools/phase13_validate.py
firmware/tools/phase13_benchmark.py
firmware/tools/keymap.py
firmware/tools/finalize_phase13.py
firmware/docs/mathematical-capabilities.md
firmware/docs/calculator-ui-guide.md
firmware/docs/performance-benchmarks.md
firmware/docs/phase13-baseline.md
firmware/docs/phase13-summary.md
firmware/docs/popcalc-keymap.md
firmware/docs/embedded-runtime.md
firmware/docs/persistence.md
firmware/docs/rendering-performance.md
firmware/docs/memory-profile.md
firmware/docs/phase13-test-results.md
docs/phase13-handover.md
'''.split()
previous=json.loads((F/'validation/phase12/final-validation.json').read_text())['source_sha256']
new_names={'work.hpp','keymap.inc','interaction.cpp','runtime.cpp','runtime.hpp','allocation.cpp','allocation.hpp','phase13_tests.cpp','phase13_acceptance.py','phase13_validate.py','phase13_benchmark.py','keymap.py','finalize_phase13.py','phase13-baseline.md','phase13-summary.md','popcalc-keymap.md','embedded-runtime.md','persistence.md','rendering-performance.md','memory-profile.md','phase13-test-results.md','phase13-handover.md'}
rows=[]
for name in paths:
    path=R/name;assert path.exists(),name
    created=path.name in new_names or name in ('firmware/components/storage/session.cpp','firmware/components/ui/session.cpp')
    digest=sha(path);assert name not in previous or previous[name]!=digest,(name,'unchanged file incorrectly listed')
    rows.append(dict(path=name,status='CREATED' if created else 'MODIFIED',sha256=digest,phase12_sha256=previous.get(name,'not in Phase12 source manifest')))
with (V/'file-inventory.csv').open('w',newline='',encoding='utf8') as out:
    writer=csv.DictWriter(out,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
profiles={}
for profile in ('rev3','legacy'):
    report=json.loads((V/f'target/{profile}-build.json').read_text())
    assert report['status']=='PASS' and sha(F/f'build-{profile}/popcalc.bin')==report['binary_sha256']
    for relative,digest in report['source_sha256'].items():assert sha(F/relative)==digest,relative
    profiles[profile]={k:report[k] for k in ('status','binary_bytes','binary_sha256','flashed','hardware_tests')}
for name in ('native','ubsan','cmake','ctest'):
    assert json.loads((V/f'native/{name}.json').read_text())['returncode']==0,name
assert 'PASS 845 assertions' in (V/'native/native.log').read_text()
assert 'PASS 845 assertions' in (V/'native/ubsan.log').read_text()
for name in ('preview_test','phase11_preview_test','phase12_preview_test','reference'):
    assert json.loads((V/f'live/{name}.json').read_text())['returncode']==0,name
acceptance=json.loads((V/'acceptance/results.json').read_text());assert acceptance['status']=='PASS' and acceptance['checks']==39
modes=json.loads((V/'modes/host-modes-tests.json').read_text());assert modes['status']=='PASS' and modes['checks']==15
subprocess.run([sys.executable,str(F/'tools/keymap.py'),'--check'],check=True)
report=dict(status='VALIDATED PARTIAL Phase13 milestone; hardware BLOCKED',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    native_assertions=845,UBSan_assertions=845,CTest_suites=1,HTTP_UI_checks=158,process_acceptance_checks=39,host_mode_checks=15,independent_references=65,
    ASan='Attempted; link failed: unavailable Windows Zig ASan runtime',hardware_measurements=False,profiles=profiles,
    host_binary_sha256=sha(F/'build-host-phase13/popcalc_host.exe'),source_sha256={r['path']:r['sha256'] for r in rows},
    hardware_integrity=json.loads((V/'hardware-integrity.json').read_text()),
    limitations=['Synchronous storage writes/load','Foreground graph sampling','Command-boundary host autosave','Unmeasured physical heap/stack/latency and NVS capacity','Incomplete prose/template typography and comprehensive OOM recovery'])
(V/'final-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print(f'PASS {len(rows)} exact source/doc paths fingerprinted; 845 native + UBSan; both cross-builds; full Phase13 PARTIAL')
