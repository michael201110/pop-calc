"""One-time authorised microSD removal. Never touches a PCB or adds data flash.

Requires the immutable storage-revision/before snapshot and native before.net.
Run the read-only audit_storage_revision.py afterwards; do not replay migrations.
"""
from pathlib import Path
import csv, hashlib, json, uuid
import sexpdata as sx

R = Path(__file__).resolve().parents[2]
H = R / 'hardware'
V = H / 'validation/storage-revision'
REMOVED = {'J5', 'C22', 'C23', 'U7', 'U8', 'U9', *('R'+str(i) for i in range(46, 52))}
NETS = {'SD_D0', 'SD_D1', 'SD_D2', 'SD_D3', 'SD_CLK', 'SD_CMD', 'EXP_GPIO'}
PADS = {'67', '68', '69', '70', '71', '72', '81'}
tag = lambda x: str(x[0]) if isinstance(x, list) and x else ''
one = lambda x, k: next(z for z in x if tag(z) == k)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def write_csv(path, fields, rows):
    with path.open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

def strip_net_objects(d):
    # Walk explicit wire endpoints from the retired net labels/ports. All actual
    # shared nets are independently checked in the exported before/after audit.
    points = {tuple(one(x, 'at')[1:3]) for x in d
              if tag(x) in ('label', 'global_label', 'hierarchical_label') and x[1] in NETS}
    changed = True
    while changed:
        old = len(points)
        for x in d:
            if tag(x) == 'wire':
                ends = [tuple(y[1:3]) for y in one(x, 'pts')[1:]]
                if any(p in points for p in ends): points.update(ends)
        changed = len(points) != old
    out = []
    for x in d:
        k = tag(x)
        if k in ('label', 'global_label', 'hierarchical_label') and x[1] in NETS: continue
        if k == 'wire' and any(tuple(y[1:3]) in points for y in one(x, 'pts')[1:]): continue
        if k == 'junction' and tuple(one(x, 'at')[1:3]) in points: continue
        if k == 'sheet':
            x[:] = [z for z in x if not (tag(z) == 'pin' and z[1] in NETS)]
        out.append(x)
    return out

def main():
    hashes = json.loads((V/'before-hashes.json').read_text())
    for rel, h in hashes.items():
        assert sha(R/rel) == h, f'Baseline changed: {rel}; do not replay migration'
    c = json.loads((H/'rev1/connectivity.json').read_text())
    assert REMOVED <= c.keys()
    for ref, comp in c.items():
        for pin, net in comp['pins'].items():
            if net.lstrip('/') in NETS:
                assert ref in REMOVED or (ref == 'U1' and pin in PADS), (ref, pin, net)
    write_csv(V/'removed-components.csv', ['reference', 'value', 'footprint', 'reason'], [
        dict(reference=r, value=c[r]['value'], footprint=c[r]['footprint'],
             reason='Exclusive abandoned microSD endpoint; user authorised removal') for r in sorted(REMOVED)])
    for path in [H/'popcalc.kicad_sch', H/'schematics/processor.kicad_sch']:
        d = strip_net_objects(sx.loads(path.read_text(encoding='utf8')))
        if path.stem == 'processor':
            libs = one(d, 'lib_symbols')
            for x in list(d):
                if tag(x) != 'symbol' or not any(tag(z)=='property' and z[1]=='Reference' and z[2]=='U1' for z in x): continue
                lib = next(z for z in libs if tag(z)=='symbol' and z[1]==one(x, 'lib_id')[1])
                at = one(x, 'at'); assert at[3] == 0
                unit = one(x, 'unit')[1]
                for sub in lib:
                    if tag(sub) != 'symbol' or int(sub[1].rsplit('_', 2)[-2]) not in (0,unit): continue
                    for pin in sub:
                        if tag(pin) != 'pin' or str(one(pin,'number')[1]) not in PADS: continue
                        p = one(pin,'at'); xy = [round(at[1]+p[1],4), round(at[2]-p[2],4)]
                        d.append([sx.Symbol('no_connect'), [sx.Symbol('at'), *xy],
                                  [sx.Symbol('uuid'), str(uuid.uuid4())]])
            # Delete now-invalid prose only; all circuit instances/UUIDs survive.
            for x in d:
                if tag(x)=='text' and ('SD_' in x[1] or 'SDMMC' in x[1]):
                    x[1] += '\nSTORAGE REVISION 2026-10-21: carrier microSD removed; GPIO39-44/53 now NC. On-module C6 SDIO remains required.'
        path.write_text(sx.dumps(d)+'\n', encoding='utf8')
    path = H/'schematics/storage.kicad_sch'
    d = sx.loads(path.read_text(encoding='utf8'))
    # Every physical component on this sheet belongs exclusively to microSD.
    refs = {z[2] for x in d if tag(x)=='symbol' for z in x
            if tag(z)=='property' and z[1]=='Reference' and not z[2].startswith('#')}
    assert refs == REMOVED, refs
    d = [x for x in d if tag(x) not in ('symbol','wire','junction','label','hierarchical_label','global_label','text','no_connect')]
    # Retain the existing shared I2C hierarchical ports and their original wires.
    before = sx.loads(path.read_text(encoding='utf8'))
    retained = strip_net_objects(before)
    # No I2C device is present; these two existing ports are preserved as before.
    for x in retained:
        if tag(x) in ('label','hierarchical_label') and x[1] in ('CTRL_SDA','CTRL_SCL'): d.append(x)
        if tag(x)=='wire':
            ends=[tuple(z[1:3]) for z in one(x,'pts')[1:]]
            if any(p in [(25.4,152.4),(55.88,152.4),(25.4,160.02),(55.88,160.02)] for p in ends):d.append(x)
    one(d,'lib_symbols')[:] = [sx.Symbol('lib_symbols')]
    for z in one(d,'title_block'):
        if tag(z)=='title':z[1]='Storage and expansion | external data flash awaiting approval'
    d.append([sx.Symbol('text'), 'MICROSD REMOVED 2026-10-21\nJ5, R46-R51, C22-C23 and U7-U9 retired. Phase22 five-IC SD proposal retired.\nNo external data-flash device or footprint is integrated. Await exact part/pin approval.\nExisting 16MB module boot flash remains for firmware, OTA and essential assets.\nShared CTRL_SDA/CTRL_SCL preserved. GPIO39-44 and GPIO53 are now unused carrier NCs.\nSee docs/storage-architecture-revision.md and rev1/proposals/spi-nor/.\nDESIGN IN PROGRESS. PCB deliberately unchanged; do not synchronise automatically.',
              [sx.Symbol('at'),25.4,35.56,0],
              [sx.Symbol('effects'),[sx.Symbol('font'),[sx.Symbol('size'),1.27,1.27]],[sx.Symbol('justify'),sx.Symbol('left'),sx.Symbol('top')]],
              [sx.Symbol('uuid'),str(uuid.uuid4())]])
    path.write_text(sx.dumps(d)+'\n',encoding='utf8')
    # Current indexes, not frozen historical audits.
    for r in REMOVED:del c[r]
    # Actual new NC net names are populated by the post-export index step.
    (H/'rev1/connectivity.json').write_text(json.dumps(c,indent=2)+'\n')
    for name in ['rev1/bom.csv','docs/prototype-bom.csv','rev1/reference-reconciliation.csv']:
        path=H/name
        with path.open(encoding='utf8',newline='') as f:
            reader=csv.DictReader(f); fields=reader.fieldnames; rows=list(reader)
        write_csv(path,fields,[x for x in rows if x['reference'] not in REMOVED])
    path=H/'docs/gpio-plan.json';g=json.loads(path.read_text())
    for key in [*('GPIO'+str(i) for i in range(39,45)),'GPIO53']:g.pop(key)
    path.write_text(json.dumps(g,indent=2)+'\n')
    for name in ['module-pin-map.csv','gpio-allocation-phase8.csv']:
        path=H/'docs'/name
        with path.open(encoding='utf8',newline='') as f:
            reader=csv.DictReader(f);fields=reader.fieldnames;rows=list(reader)
        for row in rows:
            if row['module_pad'] in PADS:
                row['net_or_external_NC']='NC - microSD retired; available for reviewed reassignment'
                for k in fields:
                    if k not in ['module_pad','manufacturer_name','unit','net_or_external_NC'] and ('SD' in row[k] or 'Reserved' in row[k] or 'allocation' in row[k]):
                        row[k]='Unused carrier pin after microSD removal; new assignment requires review'
        write_csv(path,fields,rows)
    assert sha(H/'popcalc.kicad_pcb') == hashes['hardware\\popcalc.kicad_pcb']
    print('Removed 12 exclusive microSD parts; preserved shared circuits and PCB bytes. Export and audit next.')

if __name__ == '__main__':main()
