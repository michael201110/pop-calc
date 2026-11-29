"""Prevent historical multi-board tools from recreating the deleted split design."""
from pathlib import Path
import json

def require_split_design():
    architecture=Path(__file__).resolve().parents[1]/'rev1/architecture.json'
    if architecture.exists() and json.loads(architecture.read_text()).get('mode')=='single-board':
        raise SystemExit('Retired split-board tool: active project is ONE PCB. Use validate_single_board.py; preserve manual routing and the unified layout.')
