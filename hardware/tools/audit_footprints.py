"""Run with KiCad's Python. Native pad coverage is not a manufacturer approval."""
from pathlib import Path
import csv,json,os,sys
import pcbnew as p
HW=Path(__file__).resolve().parents[1]
data=json.loads((Path(sys.argv[1]) if len(sys.argv)>1 else HW/'validation/phase7/connectivity.json').read_text())
lib=Path(os.environ.get('KICAD10_FOOTPRINT_DIR',r'C:\Users\michael\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints'))
rows=[]
for ref,c in sorted(data.items()):
    fp=None;error=''
    if c['footprint']:
        a,b=c['footprint'].split(':',1)
        path=HW/'libraries/footprints/popcalc.pretty' if a=='popcalc' else lib/(a+'.pretty')
        try:fp=p.FootprintLoad(str(path),b)
        except Exception as e:error=str(e)
    nums={pad.GetNumber() for pad in fp.Pads()} if fp else set()
    missing=set(c['pins'])-nums
    rows.append([ref,c['footprint'],len(c['pins']),';'.join(sorted(nums)), ';'.join(sorted(missing)),
        'LOADED / PIN COVERAGE ONLY' if fp and not missing else 'UNASSIGNED' if not c['footprint'] else 'BLOCKED: missing pad or library',
        'Manufacturer land geometry checked; lot/mounting conditional' if ref=='U1' else 'Copper test feature' if ref.startswith('TP') else 'Exact package/MPN/height approval still required',error])
with (Path(sys.argv[2]) if len(sys.argv)>2 else HW/'validation/phase6/footprint-pad-audit.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['reference','footprint','symbol_pin_count','native_pad_numbers','missing_symbol_pins','load_status','qualification','load_error']);w.writerows(rows)
print(json.dumps({'references':len(rows),'unassigned':sum(not r[1] for r in rows),'loaded_pin_coverage':sum(r[5].startswith('LOADED') for r in rows),'blocked':sum(r[5].startswith('BLOCKED') for r in rows)}))
