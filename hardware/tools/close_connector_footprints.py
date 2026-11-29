"""Select low-profile, documented service/battery connector packages.

Preserves every existing symbol terminal/net assignment. Battery mating harness
is a project-specific assembly, never an assumed commercial battery polarity.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sexpdata as sx
import close_service_footprints as core

OUT = Path('D:/popcalc-offload/schematic-footprint-closure-20261026/connectors')
ADH = 'https://www.jst-mfg.com/product/pdf/eng/eADH.pdf'
ACH = 'https://www.jst-mfg.com/product/pdf/eng/eACH.pdf'
PARTS = {
 'J2': dict(sheet='power', value='BM03B-ADHSS-GAN-ETB(HF)',
            footprint='popcalc:JST_ADH_BM03B_ADHSS_GAN_ETB', MPN='BM03B-ADHSS-GAN-ETB(HF)',
            Manufacturer='JST', Datasheet=ADH,
            status='DESIGN SELECTION:3A withAWG26;1.9mm mated nominal; custom harness1PACK+,2GND,3NTC; battery/NTC/load/fit remain unqualified'),
 'J3': dict(sheet='power', value='BM02B-ACHSS-GAN-ETF',
            footprint='popcalc:JST_ACH_BM02B_2P_MechanicalPads', MPN='BM02B-ACHSS-GAN-ETF',
            Manufacturer='JST', Datasheet=ACH,
            status='DESIGN SELECTION:2A withAWG28;1.4mm mated nominal;1REGULATED3.3V,2GND; never5V; selector/source/backfeed/fit validation pending'),
 'J4': dict(sheet='debug', value='BM03B-ACHSS-GAN-ETF',
            footprint='popcalc:JST_ACH_BM03B_3P_MechanicalPads', MPN='BM03B-ACHSS-GAN-ETF',
            Manufacturer='JST', Datasheet=ACH,
            status='DESIGN SELECTION:1targetRX,2targetTX,3GND; no supply pin;3.3V UART only; adapter off-state/backfeed/fit validation pending'),
}


def prepare_lands():
    lib = core.ROOT / 'hardware/libraries/footprints/popcalc.pretty'
    evidence = []
    for count in (2,3):
        stem = f'JST_ACH_BM0{count}B-ACHSS-GAN-ETF_1x0{count}-1MP_P1.20mm_Vertical'
        src = core.K.parent / 'share/kicad/footprints/Connector_JST.pretty' / (stem + '.kicad_mod')
        name = f'JST_ACH_BM0{count}B_{count}P_MechanicalPads'
        dest = lib / (name + '.kicad_mod')
        raw = src.read_text(encoding='utf8')
        assert raw.count('(pad "MP"') == 2
        text = raw.replace(f'(footprint "{stem}"', f'(footprint "{name}"',1).replace('(pad "MP"', '(pad ""')
        a,b = sx.loads(raw),sx.loads(text)
        normalized = sx.loads(raw); normalized[1] = name
        for n in normalized:
            if core.tag(n) == 'pad' and n[1] == 'MP': n[1] = ''
        assert normalized == b, 'Unexpected stock land alteration'
        if dest.exists(): assert dest.read_text(encoding='utf8') == text
        else: dest.write_text(text, encoding='utf8')
        evidence.append(dict(source=str(src), source_sha256=core.sha(src), target=str(dest),
                             target_sha256=core.sha(dest), change='Only unnamed mechanical tabs; no pad dimensions/coordinates/layers/model change'))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'land-provenance.json').write_text(json.dumps(evidence,indent=2)+'\n')


if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');a=p.parse_args()
    prepare_lands()
    core.OUT=OUT;core.PARTS=PARTS
    core.main(a.apply)
