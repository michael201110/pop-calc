"""Bounded R43-R45 exact-part update using the existing metadata delta engine."""
from pathlib import Path
import argparse
import phase27_resistor_parts as core

OUT = Path('D:/popcalc-offload/phase27-discharge-parts')
MPN = 'CRCW0603100RFKEAHP'
SOURCE = 'https://www.vishay.com/docs/20043/crcwhpe3.pdf'


def configure():
    # Process-local configuration only; the prior23-part checkpoint is retained.
    core.OUT = OUT
    core.BEFORE = OUT / 'before'
    core.BASELINE_DIR = Path('D:/popcalc-offload/phase27-resistor-parts/electrical-audit')
    core.MANUFACTURER = 'Vishay'
    core.EXPECTED_SHEETS = 3
    core.REF_VALUES = {'R43': 100, 'R44': 100, 'R45': 100}
    core.PARTS_BY_OHMS = {100: MPN}
    core.url = lambda ref: SOURCE
    core.STATUS = 'ROUTINE PASSIVE SELECTION:100R1%0603HP; source/normal-load screen verified; land/thermal/timing/physical qualification pending'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    configure()
    core.apply() if args.apply else core.verify()
