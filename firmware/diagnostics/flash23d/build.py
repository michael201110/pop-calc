"""Build the isolated flash23D app only. Never flash or open a device."""
from pathlib import Path
import os,subprocess,sys,json,hashlib,time
A=Path(__file__).resolve().parent;R=A.parents[2];profile=sys.argv[1] if len(sys.argv)>1 else 'rev3'
if profile not in ('legacy','rev3'):raise SystemExit('Choose legacy or rev3 after physical identification')
V=R/'hardware/validation/phase23d';V.mkdir(parents=True,exist_ok=True);build=A/f'build-{profile}'
env=os.environ.copy();env.update(IDF_PATH=str(R/'.tools/idf'),IDF_TOOLS_PATH=str(R/'.tools/idf-tools'),PYTHONIOENCODING='utf-8',IDF_COMPONENT_MANAGER='0',GIT_CEILING_DIRECTORIES=str(R))
py=R/'.tools/idf-tools/python_env/idf6.1_py3.13_env/Scripts/python.exe'
x=subprocess.run([str(py),str(R/'.tools/idf/tools/idf_tools.py'),'export','--format','key-value'],env=env,text=True,capture_output=True)
if x.returncode:raise SystemExit(x.stderr)
for line in x.stdout.splitlines():
 if '=' in line:
  k,v=line.split('=',1)
  if k.isidentifier():env[k]=v.replace('%PATH%',env.get('PATH',''))
env['VIRTUAL_ENV']=env['IDF_PYTHON_ENV_PATH']
cmd=[str(py),str(R/'.tools/idf/tools/idf.py'),'-B',str(build),'-D','IDF_TARGET=esp32p4','-D',f'SDKCONFIG={build/"sdkconfig"}','-D',f'SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.{profile}','build']
t=time.monotonic()
with (V/f'build-{profile}.log').open('w',encoding='utf8') as f:p=subprocess.run(cmd,cwd=A,env=env,stdout=f,stderr=subprocess.STDOUT)
out=dict(profile=profile,returncode=p.returncode,seconds=round(time.monotonic()-t,2),flashed=False,physical_tests=False,command=cmd)
binary=build/'popcalc_flash23d.bin'
if p.returncode==0:out.update(binary_bytes=binary.stat().st_size,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
out['app_source_sha256']={p.relative_to(A).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (A/'main').glob('*') if p.is_file()}
(V/f'build-{profile}.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out));print((V/f'build-{profile}.log').read_text(encoding='utf8')[-3500:]);raise SystemExit(p.returncode)
