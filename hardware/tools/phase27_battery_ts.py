"""Source-bound BQ24074/direct-NTC screen; never authorizes charging.

Temperatures use an explicitly assumed R25/Beta model, NOT a supplied VARTA
R/T curve. Resistance trip limits come from TI SLUS810N Section8.5.
"""
import hashlib
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASELINE = Path('D:/popcalc-offload/phase27-discharge-parts/electrical-audit')
OUT = Path('D:/popcalc-offload/phase27-battery-ts')
TI_URL = 'https://www.ti.com/lit/ds/symlink/bq24074.pdf'
VARTA_URL = 'https://www.varta-ag.com/fileadmin/varta_storage/downloads/products/power/cellpac-lite/design-library/VARTA_Design_Library_56427_201_022.zip'
TI_SHA256 = '4fe4e4f9855501f83b400c6932e3098439e51c50539e40dc45b44a8d509e8db1'


def positive(value):
    if not math.isfinite(value) or value <= 0:
        raise ValueError('Expected a positive finite value')
    return value


def resistance(temp_c, r25=10000, beta=3380):
    positive(r25)
    positive(beta)
    positive(temp_c + 273.15)
    return r25 * math.exp(beta * (1/(temp_c+273.15)-1/298.15))


def temperature(r_ohm, r25=10000, beta=3380):
    positive(r_ohm)
    positive(r25)
    positive(beta)
    reciprocal = 1/298.15 + math.log(r_ohm/r25)/beta
    positive(reciprocal)
    return 1/reciprocal - 273.15


def decision(v_ts, hot_v=.3, cold_v=2.1):
    if not all(math.isfinite(x) for x in [v_ts,hot_v,cold_v]) or not 0 < hot_v < cold_v:
        raise ValueError('Invalid TS voltage/threshold')
    # Equality has no operating margin and is deliberately not called allowed.
    return 'HOT_OR_BOUNDARY' if v_ts <= hot_v else 'COLD_OR_BOUNDARY' if v_ts >= cold_v else 'INSIDE_WINDOW'


def screen():
    # TI min/max bias72..78uA, hot270..330mV, cold2.0..2.2V.
    # Independent-corner envelope does not assume statistical correlation.
    trips = []
    for bias,hot,cold,r25 in itertools.product([72e-6,78e-6],[.270,.330],[2,2.2],[9900,10100]):
        trips.append({'bias_A':bias,'hot_V':hot,'cold_V':cold,'assumed_R25_ohm':r25,
                      'hot_R_ohm':hot/bias,'cold_R_ohm':cold/bias,
                      'model_hot_C':temperature(hot/bias,r25),
                      'model_cold_C':temperature(cold/bias,r25)})
    nominal = {'hot_R_ohm':.3/75e-6,'cold_R_ohm':2.1/75e-6,
               'model_hot_C':temperature(.3/75e-6),'model_cold_C':temperature(2.1/75e-6)}
    points = [{'temperature_C':t,'assumed_beta_R_ohm':resistance(t),
               'nominal_TS_V':75e-6*resistance(t),
               'nominal_charger_window':decision(75e-6*resistance(t)),
               'within_pack_stated_charge_temperature':0 <= t <= 45}
              for t in [-5,0,25,45,50,55,60]]
    return {'status':'NOT_QUALIFIED:direct TS connection does not establish pack charge limits',
            'nominal':nominal,'independent_corners':trips,'temperature_points':points,
            'hot_resistance_interval_ohm':[min(x['hot_R_ohm'] for x in trips),max(x['hot_R_ohm'] for x in trips)],
            'cold_resistance_interval_ohm':[min(x['cold_R_ohm'] for x in trips),max(x['cold_R_ohm'] for x in trips)],
            'model_hot_interval_C':[min(x['model_hot_C'] for x in trips),max(x['model_hot_C'] for x in trips)],
            'model_cold_interval_C':[min(x['model_cold_C'] for x in trips),max(x['model_cold_C'] for x in trips)],
            'temperature_curve_manufacturer_verified':False,
            'model_assumptions':['R25 is assumed10kohm; manufacturer reference temperature not established',
                                 'B3380 treated constant; B tolerance/reference pair/full R-T curve absent',
                                 'No thermal lag/self-heating/harness leakage/temperature gradient model',
                                 'TI trip rows apply under specified bias/charging conditions and0..125C junction range; hysteresis/deglitch excluded'],
            'charging_enabled':False,'physical_tested':False,'manufacturing_release':False}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(flash_pullups=False,flash_series=False):
    from pypdf import PdfReader
    ti_file = OUT/'bq24074-SLUS810N.pdf'
    assert sha(ti_file)==TI_SHA256, 'Restore/review exact official TI source before use'
    table = ' '.join(PdfReader(ti_file).pages[12].extract_text().split())
    assert '72 75 78' in table and '270 300 330' in table and '2000 2100 2200' in table
    assert 'SLUS810N' in table and 'NTC bias current' in table
    baseline = Path('D:/popcalc-offload/phase27-flash-pullups/electrical-audit') if flash_pullups else BASELINE
    if flash_series: baseline = Path('D:/popcalc-offload/phase27-flash-series/electrical-audit')
    protected = json.loads((baseline/'source-after.json').read_text())
    assert all(sha(ROOT/p)==h for p,h in protected.items()), 'Production changed; inspect new source'
    conn = json.loads((baseline/'connectivity.json').read_text())
    ts_net = conn['U2']['pins']['1']
    assert conn['U2']['value']=='BQ24074RGTR' and conn['J2']['pins']['3']==ts_net
    members = sorted((ref,pin) for ref,row in conn.items() for pin,net in row['pins'].items() if net==ts_net)
    assert members == [('J2','3'),('U2','1')], members
    assert conn['U2']['pins']['4']==conn['R3']['pins']['2']==conn['JP1']['pins']['1']
    assert conn['R3']['pins']['1']==conn['U2']['pins']['10']
    assert conn['JP1']['pins']['2']=='GND' and conn['JP1']['pins']['1']!='GND'
    proposal = ROOT/'hardware/validation/phase27-continuation/battery/proposal.json'
    pack = json.loads(proposal.read_text())
    sheet = next(proposal.parent.glob('*.pdf'))
    evidence = next(x for x in pack['sources'] if x.get('file')==sheet.name)
    assert sha(sheet)==evidence['sha256']
    assert pack['mpn']=='56427201022' and pack['NTC']['R_ohm']==10000 and pack['NTC']['B_K']==3380
    assert pack['continuous_discharge_max_A']==2 and pack['pack_maximum_dimensions_mm']['thickness_including_label']==5.4
    result = screen()
    result.update(source_hashes=protected,tool_sha256=sha(Path(__file__)),
                  charger_datasheet_sha256=TI_SHA256,charger_table='SLUS810N8.5,physical page13,0..125C junction',
                  pack_proposal_sha256=sha(proposal),pack_datasheet_sha256=sha(sheet),
                  manufacturer_sources={'charger':TI_URL,'pack':VARTA_URL},
                  direct_production_TS_members=members,
                  charge_inhibit='CE pulled to SYS_RAW viaR3; JP1 open/unfitted required; no physical shunt check',
                  exact_part='56427201022; UNAPPROVED alternative',
                  charge_temperature_limit_C=[0,45],
                  decision='Do not adopt as direct replacement. Resolve load rating, TS window, expansion and native retention/harness before approval; no resistor bypass.')
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'report.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    # Hand-operated resistance substitution planning only. Not an instruction
    # to energize a battery or fit JP1. No production fixed resistor is added.
    rows = ['resistance_ohm,expected_steady_state_at_all_TI_corners,scope',
            '3000,HOT,battery absent and isolated charger fixture only',
            '10000,INSIDE_WINDOW,battery absent and isolated charger fixture only',
            '47000,COLD,battery absent and isolated charger fixture only']
    (OUT/'resistance-substitution-plan.csv').write_text('\n'.join(rows)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['source_hashes','independent_corners']},indent=2))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--flash-pullups',action='store_true')
    parser.add_argument('--flash-series',action='store_true')
    args=parser.parse_args()
    main(args.flash_pullups,args.flash_series)
