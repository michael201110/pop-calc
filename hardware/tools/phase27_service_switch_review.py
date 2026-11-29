"""Read-only service-contact load review; no new switches/resistors integrated."""
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
BASE=Path('D:/popcalc-offload/phase27-flash-pullups/electrical-audit')
OUT=Path('D:/popcalc-offload/phase27-service-switches')


def discharge(v,c,rpull,rseries,target):
    assert v>target>0 and c>0 and rpull>0 and rseries>0
    final=v*rseries/(rpull+rseries)
    tau=c*rpull*rseries/(rpull+rseries)
    return dict(initial_current_A=v/rseries,steady_current_A=v/(rpull+rseries),
                final_voltage_V=final,tau_s=tau,
                time_to_target_s=tau*math.log((v-final)/(target-final)) if target>final else None)


def main():
    protected=json.loads((BASE/'source-after.json').read_text())
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    conn=json.loads((BASE/'connectivity.json').read_text())
    expected={'SW50':{'1':'/P4_EN','2':'GND'},'SW51':{'1':'/P4_BOOT_N','2':'GND'},
              'SW52':{'1':'/C6_BOOT_N','2':'GND'},'C8':{'1':'/P4_EN','2':'GND'},
              'R8':{'1':'+3V3','2':'/P4_EN'},'R9':{'1':'+3V3','2':'/P4_BOOT_N'},
              'R10':{'1':'+3V3','2':'/C6_BOOT_EN'}}
    assert all(conn[r]['pins']==p for r,p in expected.items())
    assert conn['C8']['value']=='1uF' and conn['R8']['value']==conn['R9']['value']=='10k'
    assert all(not conn[r]['footprint'] for r in ['SW50','SW51','SW52'])
    members=lambda net:[dict(reference=r,pin=p) for r,v in conn.items() for p,n in v['pins'].items() if n==net]
    #3.6V is a labelled study input, not a verified maximum rail or contact transient.
    study=[]
    for nominal in [180,200,330,1000]:
        low=discharge(3.6,1e-6,10000*.99,nominal*.99,.25)
        high=discharge(3.6,1e-6,10000*.99,nominal*1.01,.25)
        study.append(dict(proposed_resistance_ohm=nominal,
                          low_resistance_case=low,high_resistance_case=high,
                          initial_current_below_20mA=low['initial_current_A']<.020))
    report=dict(status='RESET CAPACITOR INRUSH AND C6 BOOT LOAD REQUIRE REVIEW; NO PART ADOPTED',
        candidate='Panasonic EVP0AFB65',manufacturer_url='https://industry.panasonic.com/global/en/products/control/switch/light-touch/number/evp0afb65',
        manufacturer_resistive_load_rating=dict(minimum_current_A=10e-6,minimum_voltage_V=2,
                                                maximum_current_A=.020,maximum_voltage_V=15),
        source_pins=expected,reset_members=members('/P4_EN'),c6_boot_members=members('/C6_BOOT_N'),
        existing_sw50=dict(capacitance_nominal_F=1e-6,nominal_3p3V_energy_J=.5e-6*3.3**2,
            assumed_3p6V_energy_J=.5e-6*3.6**2,initial_current_bound_A=None,
            cause='C8 is directly across SW50. R8 supplies steady current but does not series-limit the stored-charge discharge.',
            peak_current_required_evidence='C8 ESR/ESL, loop impedance, switch capacitive/pulse rating and bounce waveform; no peak inferred from DC contact resistance.'),
        sw51=dict(external_pullup_ohm=10000,steady_current_at_nominal3p3V_A=.00033,
            remaining='Module capacitance/pull-ups, power states, strap timing, bounce and physical service access.'),
        sw52=dict(external_pullup_on_C6_BOOT_N=False,
            cause='R10 terminates on C6_BOOT_EN, not C6_BOOT_N; do not credit it as the switch load.',
            remaining='Exact module C6_IO9 circuit/internal pull configuration in every intended boot/power state.'),
        series_resistor_studies=study,
        assumed_target_voltage_V=.25,target_is_not_verified_EN_threshold=True,
        studies_are_not_circuit_changes=True,capacitance_tolerance_bias_and_module_RC_not_bounded=True,
        contacts_qualified_for_capacitive_load=False,schematic_changed=False,PCB_changed=False,
        charging_enabled=False,physical_tested=False,protected_sources=protected)
    assert study[0]['initial_current_below_20mA'] is False
    assert study[1]['initial_current_below_20mA'] is True
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'contact-load-review.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k!='protected_sources'},indent=2))


if __name__=='__main__':main()
