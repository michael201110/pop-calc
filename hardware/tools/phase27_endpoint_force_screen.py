"""Sensitivity to endpoint actuation load; assumptions are not measured thrust."""
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(r'D:/popcalc-offload/phase27-endpoint-space')


def main():
    source=ROOT/'hardware/mechanical/fusion360/Phase24Camera/phase24b/engineering-calculations.json'
    original=json.loads(source.read_text())
    baseline=next(x for x in original['scenarios'] if x['case']=='working_assumption' and x['lead_mm_per_rev']==.5)
    force=baseline['mass_kg_assumed']*(original['gravity_m_s2']+baseline['acceleration_m_s2_assumed'])+baseline['guide_N_assumed']+baseline['cable_N_assumed']
    assert abs(force-1.0062)<1e-12
    assert abs(force*.5/(2*math.pi*baseline['efficiency_assumed'])-baseline['torque_mNm'])<1e-12
    scenarios=[]
    for name,extra,status in [('force_free_sensor',0.,'No contact actuation force; magnet/wire forces NOT estimated'),
                               ('D2F-01F',.74,'SPDT candidate; microload/size/mounting not qualified'),
                               ('D2LS-21_legacy',.8,'Legacy documented SPST-NO, NOT an NC substitute')]:
        for lead in [.5,.35]:
            total=force+extra;torque=total*lead/(2*math.pi*baseline['efficiency_assumed'])
            scenarios.append({'candidate_or_case':name,'lead_mm':lead,'base_force_assumed_N':force,
                              'additional_operating_force_N':extra,'total_force_screen_N':total,
                              'torque_screen_mNm':torque,'three_times_screen_mNm':3*torque,'status':status})
    result={'result':'ENDPOINT FORCE SENSITIVITY ONLY; NO MOTOR/SENSOR SELECTED',
            'input_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'scenarios':scenarios,
            'assumed_efficiency':baseline['efficiency_assumed'],'physical_tested':False,
            'limits':['Mass, cable/guide drag and screw efficiency are inherited assumptions, not physical measurements',
                      'Operating force is not an upper bound on overtravel, stall or pinch force',
                      'No running thrust/speed/temperature/current curve or supplier motor/screw compatibility is qualified',
                      'Force-free sensing removes contact load only; it does not establish baseline motor margin',
                      'NC switch and Hall dimensions/contacts/field/startup require separate qualification']}
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'force-screen.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result))


if __name__=='__main__':main()
