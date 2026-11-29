from __future__ import annotations
import csv
from pathlib import Path

p = Path(__file__).with_name('sc0023-host-pin-contract.csv')
with p.open(newline='', encoding='utf-8-sig') as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 15, f'expected 15 pins, got {len(rows)}'
assert [int(r['pin']) for r in rows] == list(range(1, 16)), 'pin numbering must be unique and sequential'
by_pin = {int(r['pin']): r for r in rows}
assert len(by_pin) == 15
expected = {
    1: ('GND', 'GND'), 2: ('CON_CSI_D0N', 'CSI_DATAN0'),
    3: ('CON_CSI_D0P', 'CSI_DATAP0'), 4: ('GND', 'GND'),
    5: ('CON_CSI_D1N', 'CSI_DATAN1'), 6: ('CON_CSI_D1P', 'CSI_DATAP1'),
    7: ('GND', 'GND'), 8: ('CON_CSI_CLKN', 'CSI_CLKN'),
    9: ('CON_CSI_CLKP', 'CSI_CLKP'), 10: ('GND', 'GND'),
    11: ('ENABLE', 'CAM_MODULE_ENABLE_REVIEW'), 12: ('NC', 'NC'),
    13: ('SCL', 'CTRL_SCL'), 14: ('SDA', 'CTRL_SDA'),
    15: ('3V3', 'CAM_3V3 (switched via existing U5 and GPIO31 CAM_PWR_EN)'),
}
for pin, pair in expected.items():
    actual = (by_pin[pin]['module_net'], by_pin[pin]['host_net_or_connection'])
    assert actual == pair, f'pin {pin}: expected {pair}, got {actual}'
print('PASS: 15/15 pin map, CSI polarities, I2C, ENABLE, switched 3V3, grounds, NC')
