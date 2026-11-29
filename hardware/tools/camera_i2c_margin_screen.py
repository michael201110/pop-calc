"""Screen the production I2C pullups; measurements remain necessary.

Reads an actual KiCad S-expression netlist. The capacitance limit is the
first-order lumped-RC 30%-to-70% rise-time limit, not an SI simulation.
It is not proof of GPIO sink voltage, camera compatibility or hardware safety.
"""
import argparse
import json
import re
from pathlib import Path

from phase27_complete_endpoints import netlist_semantics


def screen(ohms, tolerance, max_rail_v, rise_limit_ns):
    if ohms <= 0 or not 0 <= tolerance < 1 or max_rail_v <= 0 or rise_limit_ns <= 0:
        raise ValueError('invalid input')
    low_r=ohms*(1-tolerance)
    high_r=ohms*(1+tolerance)
    return {
        'r_min_ohm':low_r,
        'r_max_ohm':high_r,
        'zero_volt_sink_current_mA':max_rail_v/low_r*1000,
        'max_total_capacitance_pF_for_rise_limit':rise_limit_ns*1000/(0.8473*high_r),
        'max_capacitance_pF_after_400pF_bus_limit':min(400.0,rise_limit_ns*1000/(0.8473*high_r)),
    }


def run(netlist):
    components,nets=netlist_semantics(netlist)
    assert components['U8'][0].startswith('TCA9517ADGKR')
    roles={'R88':'/Retractable camera/CAM_I2C_SCL','R89':'/Retractable camera/CAM_I2C_SDA',
           'R90':'/CTRL_SCL','R91':'/CTRL_SDA'}
    results={}
    for ref,net in roles.items():
        value,_=components[ref]
        m=re.fullmatch(r'\s*([0-9.]+)k\s+([0-9.]+)%\s*',value)
        assert m,(ref,value)
        assert (ref,'2') in nets[net],(ref,net)
        ohms=float(m[1])*1000;tol=float(m[2])/100
        results[ref]={'net':net,'value':value,
          'standard_100kHz':screen(ohms,tol,3.5055,1000),
          'fast_400kHz':screen(ohms,tol,3.5055,300)}
    return {'source_netlist':str(netlist),'results':results,
      'assumptions':['3.5055 V is the project planning upper rail screen, not a measured value',
        'single 2.2k pullup per segment; no parallel panel pulls or extra current sinks',
        'lumped RC and 30%-to-70% thresholds; ignores nonlinear buffer, cable and controller behavior',
        '400 pF generic I2C segment ceiling included separately; particular devices can impose lower limits'],
      'limitations':['Actual total capacitance and rise times unknown',
        'TCA9517A B-side contention requires external low below 0.45 V; GPIO loaded VOL not proven',
        'Touchscreen branch, camera sequencing and physical operation not validated'],
      'physical_validation':False,'qualified_for_operation':False}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('netlist',type=Path);p.add_argument('--output',type=Path)
    a=p.parse_args();report=run(a.netlist);data=json.dumps(report,indent=2)+'\n'
    if a.output:a.output.write_text(data,encoding='utf8')
    print(data)
