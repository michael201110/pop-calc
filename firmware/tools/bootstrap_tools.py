"""Optional workspace-local official tool downloads; no PATH/global SDK changes."""
from pathlib import Path
import hashlib,json,sys,time,urllib.request,zipfile
ROOT=Path(__file__).resolve().parents[2];DEST=ROOT/'.tools';DEST.mkdir(exist_ok=True)
if sys.version_info < (3, 11):
    raise SystemExit('The tool bootstrap requires Python 3.11 or newer.')
if len(sys.argv) != 2:
    raise SystemExit('usage: bootstrap_tools.py zig|idf')
kind=sys.argv[1]
if kind=='zig':
    name='zig-x86_64-windows-0.15.2.zip';url='https://ziglang.org/download/0.15.2/'+name;expected='3a0ed1e8799a2f8ce2a6e6290a9ff22e6906f8227865911fb7ddedc3cc14cb0c';folder=DEST/'zig'
elif kind=='idf':
    name='esp-idf-v6.1.zip';url='https://dl.espressif.com/github_assets/espressif/esp-idf/releases/download/v6.1/'+name;expected='cdeea7db47b90064ef185b2a1f1b33d17bcb13469a9f8cc20e06c4c4cdb4cc16';folder=DEST/'idf'
else:raise SystemExit('usage: bootstrap_tools.py zig|idf')
receipt = DEST / f'{kind}-source.json'
required = (folder / 'zig.exe', folder / 'lib/std/std.zig') if kind == 'zig' else (
    folder / 'tools/idf.py', folder / 'tools/tools.json', folder / 'components/esp_system/CMakeLists.txt',
)
if receipt.is_file() and all(path.is_file() for path in required):
    try:
        installed = json.loads(receipt.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        installed = None
    if isinstance(installed, dict) and installed.get('sha256') == expected and installed.get('url') == url:
        print(kind, 'ready', folder, flush=True)
        raise SystemExit(0)
archive=DEST/name
if not archive.exists():
    partial=archive.with_suffix('.partial');last=time.monotonic()
    with urllib.request.urlopen(url,timeout=60) as r,partial.open('wb') as f:
        total=0
        while chunk:=r.read(1024*1024):
            f.write(chunk);total+=len(chunk)
            if time.monotonic()-last>15:print(f'{kind}: {total//1048576} MiB downloaded',flush=True);last=time.monotonic()
    partial.rename(archive)
with archive.open('rb') as source:
    h=hashlib.file_digest(source,'sha256').hexdigest()
if h != expected:
    raise SystemExit(f'Pinned archive checksum mismatch for {archive.name}. Remove it and retry.')
folder.mkdir(exist_ok=True)
with zipfile.ZipFile(archive) as z:
    for info in z.infolist():
        parts=Path(info.filename).parts
        if '.git' in parts or not parts:continue
        relative=Path(*parts[1:]);target=(folder/relative).resolve()
        if not target.is_relative_to(folder.resolve()):
            raise SystemExit(f'Unexpected path in archive: {info.filename}')
        if info.is_dir():target.mkdir(parents=True,exist_ok=True)
        else:
            target.parent.mkdir(parents=True,exist_ok=True)
            with z.open(info) as src,target.open('wb') as dst:
                while b:=src.read(1024*1024):dst.write(b)
receipt.write_text(json.dumps({'url':url,'sha256':h,'vendor_checksum_verified':kind=='zig','pinned_checksum_verified':bool(expected),'folder':str(folder)},indent=2)+'\n', encoding='utf-8')
print(kind,'ready',folder,flush=True)
