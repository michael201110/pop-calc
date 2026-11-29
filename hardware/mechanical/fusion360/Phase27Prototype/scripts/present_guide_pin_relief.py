"""Generate native inspection cutaways of the saved keeper registration relief."""
import sys
from pathlib import Path

SCRIPTS=Path(r'C:/Users/michael/Documents/GitHub/popcalc/hardware/mechanical/fusion360/Phase27Prototype/scripts')
sys.path.insert(0,str(SCRIPTS))
import present_guide_keepers as views


def run(_context: str):
    views.OUT=Path(r'D:/popcalc-offload/phase27-guide-pin-relief')
    views.run(_context)
