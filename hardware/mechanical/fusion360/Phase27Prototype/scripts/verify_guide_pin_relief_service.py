"""Run the existing exact-solid service/lock tests on the pin-relief increment."""
import sys
from pathlib import Path

SCRIPTS=Path(r'C:/Users/michael/Documents/GitHub/popcalc/hardware/mechanical/fusion360/Phase27Prototype/scripts')
sys.path.insert(0,str(SCRIPTS))
import verify_guide_keeper_service as service


def run(_context: str):
    service.OUT=Path(r'D:/popcalc-offload/phase27-guide-pin-relief')
    service.run(_context)
