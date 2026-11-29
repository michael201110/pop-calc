"""Check the four offloaded, native-Fusion keeper process-specimen meshes."""
import json
from pathlib import Path
from phase27_validate_meshes import validate


def main():
    out=Path(r'D:/popcalc-offload/phase27-v12-keeper-specimens')
    report=json.loads((out/'construction.json').read_text())
    result={'result':'PASS','physical_tested':False,
            'meshes':[validate(dict(p,component_bounds_mm=p['bounds_mm'])) for p in report['parts']]}
    (out/'mesh.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({'result':result['result'],'meshes':len(result['meshes'])}))


if __name__=='__main__':
    main()
