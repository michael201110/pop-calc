"""Create the native SC0023 connector review with its source-derived footprint."""
from pathlib import Path
import uuid

BASE = Path(__file__).resolve().parent
KICAD = Path.home() / 'AppData/Local/Programs/KiCad/10.0/share/kicad/symbols/Connector_Generic.kicad_sym'
raw = KICAD.read_text(encoding='utf8')
start = raw.index('(symbol "Conn_01x15"')
depth = 0
quoted = escaped = False
for i in range(start, len(raw)):
    c = raw[i]
    if quoted:
        if escaped:
            escaped = False
        elif c == '\\':
            escaped = True
        elif c == '"':
            quoted = False
    elif c == '"':
        quoted = True
    elif c == '(':
        depth += 1
    elif c == ')':
        depth -= 1
        if depth == 0:
            symbol = raw[start:i+1].replace('(symbol "Conn_01x15"', '(symbol "Connector_Generic:Conn_01x15"', 1)
            break
else:
    raise ValueError('Unbalanced KiCad library symbol')

def uid():
    return str(uuid.uuid4())

root = uid()
project = 'sc0023-host-review'
pins = ['GND', 'CSI_DATAN0', 'CSI_DATAP0', 'GND', 'CSI_DATAN1', 'CSI_DATAP1', 'GND',
        'CSI_CLKN', 'CSI_CLKP', 'GND', 'CAM_MODULE_ENABLE_REVIEW', 'NC', 'CTRL_SCL', 'CTRL_SDA', 'CAM_3V3']
elements = []
for n, net in enumerate(pins, 1):
    y = round(110.49 + (n-8)*2.54, 2)
    if net == 'NC':
        elements.append(f'(no_connect (at 95.25 {y}) (uuid "{uid()}"))')
    else:
        elements.append(f'(wire (pts (xy 95.25 {y}) (xy 86.36 {y})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
        elements.append(f'(label "{net}" (at 86.36 {y} 0) (effects (font (size 1 1)) (justify left bottom)) (uuid "{uid()}"))')
pin_nodes = ''.join(f'(pin "{n}" (uuid "{uid()}"))' for n in range(1, 16))
sheet = f'''(kicad_sch (version 20250114) (generator "eeschema")
  (uuid "{root}") (paper "A3")
  (title_block (title "SC0023 camera host connector - isolated review") (rev "REVIEW ONLY"))
  (lib_symbols {symbol})
  (symbol (lib_id "Connector_Generic:Conn_01x15") (at 100.33 110.49 0) (unit 1)
    (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}")
    (property "Reference" "J1" (at 100 88 0) (effects (font (size 1.27 1.27))))
    (property "Value" "SC0023_HOST_FPC_15P" (at 100 91 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "Connector_popcalc_review:Amphenol_SFW15R_1x15_P1.00mm_Horizontal" (at 100 110.49 0) (effects (font (size 1 1)) (hide yes)))
    (property "Datasheet" "https://www.amphenol-cs.com/product/sfw15r1ste1lf.html" (at 100 110.49 0) (effects (font (size 1 1)) (hide yes)))
    {pin_nodes} (instances (project "{project}" (path "/{root}" (reference "J1") (unit 1)))))
  {''.join(elements)}
  (text "ISOLATED REVIEW ONLY: SC0023 Camera Module 2.\\n15: switched CAM_3V3; 11: module ENABLE (GPIO27 candidate only).\\n13/14: shared control I2C; 12: NC. CSI pair polarity as shown.\\nSource-derived footprint: FCI JSA 95855 Rev AE.\\nCable orientation, power sequencing, GPIO allocation and physical fit remain unverified."
    (at 50 160 0) (effects (font (size 1.15 1.15)) (justify left top)) (uuid "{uid()}"))
  (embedded_fonts no))\n'''
(BASE / f'{project}.kicad_sch').write_text(sheet, encoding='utf8')
print('Created single-root KiCad review with a source-derived footprint.')
