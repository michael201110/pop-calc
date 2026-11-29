"""Generate Phase 4 display-reset studies; no changes to native KiCad files.

All geometry is mm. Requires PyMuPDF only for PDF/PNG exports.
"""
from pathlib import Path
from html import escape
import csv
import hashlib
import itertools
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'mechanical'
CASES = [
    dict(id='hothmi', name='HOTHMI 8N20 / 3.5 inch / no touch', w=95., h=180.,
         pw=86.61, ph=51.32, tol=.2, aw=75.60, ah=45.36, ax=3.03, ay=2.98,
         res='800 x 480 / two-lane DSI', status='Documented fallback; timing / stock to confirm'),
    dict(id='spelist', name='Spelist T40N02 / 4.0 inch / no touch', w=100., h=184.,
         pw=95.70, ph=56.34, tol=0., aw=86.40, ah=51.84, ax=None, ay=None,
         res='800 x 480 / MIPI lanes UNVERIFIED', status='Catalogue-only lead; tolerance / flex / pinout missing'),
    dict(id='focus', name='Focus E35RD-MW420-C / 3.5 inch', w=101., h=188.,
         pw=96.30, ph=60.16, tol=.2, aw=75.60, ah=45.36, ax=None, ay=None,
         res='800 x 480 / two-lane DSI / bonded touch', status='Stocked alternative; exact timing to confirm'),
]


class SVG:
    def __init__(self, w, h, title):
        self.items = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">',
                      f'<title>{escape(title)}</title>', '<rect width="100%" height="100%" fill="white"/>']

    def rect(self, x, y, w, h, fill='none', stroke='#294251', radius=0, dashed=False, **attrs):
        extra = ' '.join(f'{k.replace("_", "-")}="{escape(str(v))}"' for k, v in attrs.items())
        self.items.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
                          f'fill="{fill}" stroke="{stroke}" stroke-width="0.25" '
                          + ('stroke-dasharray="1.4 0.8" ' if dashed else '') + extra + '/>')

    def text(self, x, y, value, size=2.8, color='#263c48', anchor='start'):
        self.items.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" '
                          f'fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>')

    def line(self, x, y, xx, yy, color='#647c89'):
        self.items.append(f'<path d="M{x},{y} L{xx},{yy}" stroke="{color}" stroke-width="0.25" fill="none"/>')

    def save(self, path):
        path.write_text('\n'.join(self.items + ['</svg>']), encoding='utf-8')
        ET.parse(path)


def keys_for(c):
    # Reuse existing map/labels, not a newly invented keyboard assignment.
    with (ROOT/'validation/phase4-baseline/key-coordinates.csv').open(newline='', encoding='utf-8-sig') as f:
        old = list(csv.DictReader(f))
    top = 10 + c['ph'] + c['tol'] + 2 + 3
    keys = []
    sx = 14 + (c['w']-95)*.1
    nx = 17 + (c['w']-95)*.2
    # Casio fx-991CW spatial topology, checked against the official front image.
    # User approved the additional 49th pop!calc key in the spare top-row slot.
    control_slots = [(0,0),(1,0),(2,0),(0,1),(1,1),(5,0),(5,1),
                     (0,2),(1,2),(2,2),(4,2),(5,2)]
    nav_slots = [(2,1),(3,0),(3,1),(3,2),(4,1)]  # L,U,OK,D,R
    for i, k in enumerate(old):
        if i < 12:
            col,row=control_slots[i]
            cx,y,w,h=c['w']/2+(col-2.5)*sx,top+row*10.5,9.,9.
        elif i < 24:
            row, col = divmod(i-12, 6)
            cx,y,w,h=c['w']/2+(col-2.5)*sx,top+(3+row)*10.5,9.,9.
        elif i < 29:
            col,row=nav_slots[i-24]
            cx,y,w,h=c['w']/2+(col-2.5)*sx,top+row*10.5,9.,9.
        else:
            row, col = divmod(i-29, 5)
            cx,y,w,h=c['w']/2+(col-2)*nx,top+54+row*12,11.,11.
        keys.append(dict(k, x=round(cx-w/2, 4), y=round(y, 4), width=w, height=h))
    return keys


def validate(c, keys):
    assert len(keys) == 49 and len({k['switch'] for k in keys}) == 49
    assert len({(k['matrix_row'], k['matrix_column']) for k in keys}) == 49
    for k in keys:
        assert k['x'] >= 2 and k['x']+k['width'] <= c['w']-2
        assert k['y']+k['height'] <= c['h']-9
    for a, b in itertools.combinations(keys, 2):
        assert (a['x']+a['width'] <= b['x'] or b['x']+b['width'] <= a['x'] or
                a['y']+a['height'] <= b['y'] or b['y']+b['height'] <= a['y'])
    return dict(key_count=49, bank_height=101.,
                vertical_spare=round(c['h']-24-c['ph']-c['tol']-101., 3),
                side_budget_spare=round(c['w']-c['pw']-c['tol']-3.6, 3),
                topology='fx-991CW; user-approved extra S03 in spare top row slot',
                caveat='Front geometry only; comfort, depth and insertion unverified')


def front(s, c, keys, x, y):
    w, h = c['w'], c['h']
    s.rect(x, y, w, h, '#f3f5f6', radius=0)
    s.rect(x+.8, y+.8, w-1.6, h-1.6, stroke='#a6b3bb', radius=0, dashed=True)
    s.text(x+w/2, y+6, 'pop!calc', 3.3, anchor='middle')
    px, py = x+(w-c['pw'])/2, y+10
    s.rect(px, py, c['pw'], c['ph'], '#d9e1e5', data_kind='panel-assembly')
    ax = c['ax'] if c['ax'] is not None else (c['pw']-c['aw'])/2
    ay = c['ay'] if c['ay'] is not None else (c['ph']-c['ah'])/2
    s.rect(px+ax, py+ay, c['aw'], c['ah'], '#203c4b', '#31778f',
           dashed=c['ax'] is None, data_kind='active-area')
    s.text(px+ax+3, py+ay+8, 'LANDSCAPE', 3, '#e9f3f6')
    s.text(px+ax+3, py+ay+14, 'y = sin(x)', 3.2, '#e9f3f6')
    # A physical-size example, not a claim of hardware or firmware rendering.
    s.line(px+ax+3, py+ay+c['ah']-8, px+ax+c['aw']-3, py+ay+c['ah']-8, '#a4cedf')
    s.text(px+ax+3, py+ay+c['ah']-3, '3.5+ inch / all 49 keys retained', 2.3, '#e9f3f6')
    # Flex and camera remain separate unresolved Z/insertion constraints.
    for k in keys:
        s.rect(x+k['x'], y+k['y'], k['width'], k['height'], '#fff4df' if k['switch']=='SW3' else '#ffffff', radius=k['width']/2,
               data_switch=k['switch'], data_matrix=f"{k['matrix_row']},{k['matrix_column']}")
        s.text(x+k['x']+k['width']/2, y+k['y']+k['height']/2+1, k['label'], 2.7, anchor='middle')
    s.line(x+2, y+h-4, x+w-2, y+h-4)
    s.rect(x+w/2-4.5, y+h-3.5, 9, 2.5, stroke='#ba7b22', radius=.6)
    s.text(x+w/2, y+h+5, f'{w:g} W x {h:g} H x 14 D target mm', 3, anchor='middle')


def main():
    OUT.mkdir(exist_ok=True)
    previews = ROOT/'validation/previews'; previews.mkdir(exist_ok=True)
    report = {'requirements': 'minimum 3.5 inch; landscape; HD preferred; touch optional', 'cases': {}}
    pdf_inputs = []
    for c in CASES:
        keys = keys_for(c); report['cases'][c['id']] = dict(c, checks=validate(c, keys))
        with (OUT/f"key-coordinates-{c['id']}.csv").open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=keys[0].keys()); writer.writeheader(); writer.writerows(keys)
        s=SVG(210, 297, c['name'])
        s.text(12, 13, 'pop!calc / Phase 4 display reset / 1:1', 4)
        s.text(12, 20, c['name'], 3.3)
        s.text(12, 26, c['res'], 3)
        s.text(12, 32, c['status'], 2.7, '#a26218')
        front(s, c, keys, (210-c['w'])/2, 40)
        notes=[
            f"Assembly {c['pw']:.2f} x {c['ph']:.2f} mm; active {c['aw']:.2f} x {c['ah']:.2f} mm.",
            'Solid grey = complete LCD / bonded glass; blue = active pixels.',
            'Dashed active outline: size known, location centred for this study only.' if c['ax'] is None else
            'Active offset from exact V3-0 drawing; portrait panel rotated 90 degrees.',
            'Free flex not in body rectangle; fold / connector / insertion need supplier data.',
            'Rear camera / battery / RF / depth not proven by this front drawing.',
            'CW topology: top D-pad; two science rows; four numeric rows. Square body.',
            'S03 (gold): approved extra 49th position. Original map / matrix retained.',
            'Sources and decision status: hardware/docs/display-finalists.md',
        ]
        for i, note in enumerate(notes): s.text(12, 240+i*4.1, note, 2.6)
        s.line(12, 279, 112, 279);s.line(12, 277, 12, 281);s.line(112, 277, 112, 281)
        s.text(12, 286, '100 mm scale check / print 100%, disable fit-to-page', 2.8)
        path=OUT/f"front-{c['id']}-1to1.svg";s.save(path);pdf_inputs.append(path)
    # Active default is the recommended documented fallback.
    (OUT/'front-panel-1to1.svg').write_bytes(pdf_inputs[0].read_bytes())
    (OUT/'key-coordinates.csv').write_bytes((OUT/'key-coordinates-hothmi.csv').read_bytes())
    s=SVG(420, 297, 'Three display-reset front layouts, true size')
    s.text(12, 13, 'pop!calc / landscape display and 49-key comparison / 1:1', 4.5)
    x=24
    for c in CASES:
        s.text(x, 24, c['id'].upper()+' / '+c['res'].split(' / ')[0], 3)
        front(s, c, keys_for(c), x, 32)
        x+=c['w']+27
    for i,n in enumerate([
        'HOTHMI: 95 x 180; documented no-touch fallback. Focus: 101 x 188; bonded touch, stocked alternative.',
        'Spelist: 100 x 184; larger 4-inch catalogue lead, DSI lane count / pinout / tolerances unverified.',
        'APTUS HD lead would have a similar 87.01 x 51.3 body, but no complete drawing / AA / pinout: not drawn as verified.',
        'Blue = active area; grey = whole assembly. Dashed active position is a study assumption for Focus / Spelist.',
        'Square body; CW key arrangement. Gold S03 = approved extra 49th key; comfort / 14mm stack unverified.',
    ]):s.text(12, 230+6*i,n,3)
    s.line(12, 275, 112, 275);s.text(12, 283, '100 mm / print actual size',3)
    path=OUT/'layout-comparison-1to1.svg';s.save(path);pdf_inputs.append(path)
    (OUT/'display-reset-study.json').write_text(json.dumps(report, indent=2)+'\n')
    # Preserve sheet mm size while converting vector artwork to printable PDF.
    import pymupdf
    pdf=pymupdf.open()
    for i,path in enumerate(pdf_inputs):
        source=pymupdf.open(path); pagepdf=pymupdf.open('pdf',source.convert_to_pdf())
        pdf.insert_pdf(pagepdf)
        pagepdf[0].get_pixmap(matrix=pymupdf.Matrix(1.25,1.25)).save(previews/f'display-reset-{i+1}.png')
    dest=ROOT.parent/'output/pdf';dest.mkdir(parents=True,exist_ok=True)
    pdf.save(dest/'popcalc-display-reset-layouts.pdf',deflate=True)
    pdf.close()
    baseline=json.loads((ROOT/'validation/phase4-baseline/native-sha256.json').read_text())
    native={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in baseline}
    assert native==baseline, 'Native KiCad files changed unexpectedly'
    report['native_files_unchanged']=len(native)
    (ROOT/'validation/display-reset-checks.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v['checks'] for k,v in report['cases'].items()},indent=2))
    print(f'Native KiCad unchanged: {len(native)} files; PDF: {dest}')


if __name__=='__main__': main()
