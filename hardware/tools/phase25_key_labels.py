from pathlib import Path
import json
R=Path(__file__).resolve().parents[2]
for k in json.loads((R/'firmware/keymap.json').read_text()):print(k['switch'],repr(k['action']))
