"""Use the native Boolean/reopen/fault-injection verifier on the relief exports."""
import sys
from pathlib import Path

SCRIPTS=Path(r'C:/Users/michael/Documents/GitHub/popcalc/hardware/mechanical/fusion360/Phase27Prototype/scripts')
sys.path.insert(0,str(SCRIPTS))
import reopen_guide_keeper_exports as verifier


def run(_context: str):
    verifier.OUT=Path(r'D:/popcalc-offload/phase27-guide-pin-relief')
    verifier.run(_context)
