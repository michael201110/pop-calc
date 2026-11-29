"""Controlled Phase 6 edits: test access and current-status annotations only.

No peripheral endpoint, module variant or footprint is silently substituted.
"""
from pathlib import Path
import copy,uuid
import sexpdata as sx

HW=Path(__file__).resolve().parents[1]
def tag(x):return str(x[0]) if isinstance(x,list) and x else ''
def one(x,k):return next(y for y in x if tag(y)==k)
def uid():return str(uuid.uuid4())
def rewrite_ids(x):
    if isinstance(x,list):
        if tag(x)=='uuid':x[1]=uid()
        else:
            for v in x:rewrite_ids(v)


def main():
    path=HW/'schematics/power.kicad_sch';data=sx.loads(path.read_text(encoding='utf-8'))
    refs={one(s,'property')[2] for s in data if tag(s)=='symbol'}
    if 'TP9' in refs:raise SystemExit('Phase6 testpoints already present; refusing duplicate edits')
    tp=next(s for s in data if tag(s)=='symbol' and any(tag(p)=='property' and p[1:3]==['Reference','TP6'] for p in s))
    labels={s[1]:s for s in data if tag(s)=='label'}
    for i,net in enumerate(['SYS_RAW','REG_3V3','PACK_P','GND','+3V3'],9):
        new=copy.deepcopy(tp);rewrite_ids(new);x=round(469.90+(i-9)*20.32,2);y=299.72
        one(new,'at')[1:3]=[x,y]
        for prop in new:
            if tag(prop)=='property':
                a=one(prop,'at');a[1:3]=[x-3,y-8+(1.7 if prop[1]=='Value' else 0)]
                if prop[1]=='Reference':prop[2]=f'TP{i}'
                if prop[1]=='Value':prop[2]=net
        instance=one(one(one(new,'instances'),'project'),'path')
        one(instance,'reference')[1]=f'TP{i}'
        data.append(new)
        data.append(sx.loads(f'(wire (pts (xy {x} {y}) (xy {x} {round(y+10.16,2)})) (stroke (width 0) (type default)) (uuid "{uid()}"))'))
        lab=copy.deepcopy(labels[net]);rewrite_ids(lab);one(lab,'at')[1:3]=[x,round(y+10.16,2)];data.append(lab)
    data.append(sx.loads(f'(text "PHASE 6: TP9 SYS_RAW / TP10 REG_3V3 / TP11 PACK_P / TP12 GND / TP13 +3V3.\\nRead docs/power-qualification.md. JP1 remains OPEN. No pack, loop or thermal approval." (at 400 285 0) (effects (font (size 1 1)) (justify left top)) (uuid "{uid()}"))'))
    path.write_text(sx.dumps(data)+'\n',encoding='utf-8')
    # Only existing free text nodes change elsewhere.
    for path in [HW/'popcalc.kicad_sch',HW/'schematics/display.kicad_sch',HW/'schematics/processor.kicad_sch']:
        d=sx.loads(path.read_text(encoding='utf-8'))
        for s in d:
            if tag(s)!='text':continue
            text=s[1]
            if text.startswith('Mechanical target only:'):
                s[1]='Mechanical target: 180 x 95 x 14 mm square-corner sleeve/cartridge. Phase5 packaging is CONDITIONAL; no manufacturing release.'
            elif text.startswith('LANDSCAPE - prior'):
                s[1]='LANDSCAPE >=3.5 inch; touch optional. HOTHMI TFT-H035B22WVIST8N20 V3-0 development candidate.\n800x480 after physical rotation; body max86.81 x51.52 x3.80mm.\nExact two-lane reference timing/init documented; connector/FPC/rails remain provisional.\nSee docs/display-qualification.md and docs/phase6-readiness.md.'
            elif text.startswith('PROVISIONAL - panel and connector'):
                s[1]='PROVISIONAL - HOTHMI8N20 endpoint connector NOT wired.\n2-lane DSI,ST7701S,480x800 native scan,30MHz vendor reference (~60.23Hz).\nVCI/IOVCC limits,LED boost,tail contact side/bend and mate require qualification.\nLCD_3V3 is a precursor domain,NOT a qualified panel/backlight supply.\nNo touch endpoint required. Preserve shared I2C and control reservations.\nCurrent vendor module has NRW32X marker; actual purchased variant not established.'
            elif text.startswith('V1.1, base 16MB'):
                s[1]='Saved baseline: V1.1 base16MB flash /32MB PSRAM. Current vendor V1.1 PDF marks NRW32X; baseline marks NRW32.\nAll88 external pads audited; no variant swap implied. Official DXF/STEP obtained in Phase6.\nModule pin numbering,lands and height review: docs/module-qualification.md. Actual lot/revision remains conditional.'
        path.write_text(sx.dumps(d)+'\n',encoding='utf-8')
    print('Added TP9-TP13 and current-status annotations; no existing circuit connection/value changed')


if __name__=='__main__':main()
