"""Verify proposal wiring and calculate explicit bounds; no electrical simulation."""
from pathlib import Path
import csv,hashlib,itertools,json,math,struct
import sexpdata as s
R=Path(__file__).resolve().parents[2];V=R/'hardware/validation/phase22';P=R/'hardware/rev1/proposals/phase22'
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(z for z in x if tag(z)==k)
doc=s.loads((V/'sd-review.net').read_text(encoding='utf8'))
pins={(one(z,'ref')[1],str(one(z,'pin')[1])):one(n,'name')[1]
      for n in one(doc,'nets')[1:] for z in n if tag(z)=='node'}
refs=json.loads((P/'sd-review-reference-map.json').read_text())
checks=0
for row in csv.DictReader((P/'sd-proposed-pin-net.csv').open()):
    if row['proposed_net'].startswith('NC_'):continue
    assert pins[refs[row['reference']],row['pin']].split('/')[-1]==row['proposed_net'],row
    checks+=1
assert pins['U304','5']==pins['U305','5']==pins['R304','1']==pins['U301','15']
# Nonphysical module interface is deliberately excluded from PCB netlist export.
assert pins['U304','3'].split('/')[-1]=='P4_EN'
sheet=s.loads((P/'sd-power-review.kicad_sch').read_text(encoding='utf8'))
host=next(z for z in one(sheet,'lib_symbols')[1:] if z[1]=='Phase22_Review:IF_HOST_block')
assert any(tag(pin)=='pin' and one(pin,'number')[1]=='87'
           for z in host if tag(z)=='symbol' for pin in z[2:])
assert pins['U302','B2']==pins['U305','4']!=pins['U305','1']
assert pins['R306','1']==pins['U302','A1'] and pins['R306','2']==pins['U301','7']
assert pins['U304','1']==pins['R304','2']==pins['U305','2']
checks+=5

states=[]
for va,vb,req,reset,present,settled in itertools.product(
        [0,.2,.7,1.0,1.08,1.62,1.8,1.98,3.3],[0,.4,.79,1.2,1.62,3.3,3.5055],
        [False,True],[False,True],[False,True],[False,True]):
    valid_a=1.08<=va<=1.98;valid_b=1.62<=vb<=3.6
    if va>1.98:guarantee='OUTSIDE_NVT_HOST_RANGE'
    elif va==0 or vb==0:guarantee='DOCUMENTED_GROUNDED_RAIL_SHUTDOWN'
    elif valid_a and vb<.8:guarantee='DOCUMENTED_B_RAIL_SHUTDOWN_REGION'
    elif valid_a and valid_b:guarantee='WITHIN_NORMAL_SUPPLY_RANGES'
    else:guarantee='TRANSITION_BAND_NOT_CERTIFIED'
    # This is command permission, not a proof of transient electrical isolation.
    permit=bool(valid_a and valid_b and va>=1.456 and req and not reset and present and settled)
    if 'TRANSITION' in guarantee or 'OUTSIDE' in guarantee:assert not permit
    states.append(dict(host_V=va,card_rail_V=vb,request=req,reset_asserted=reset,
                       card_present=present,release_and_rail_wait_complete=settled,
                       firmware_clock_permission=permit,electrical_supply_class=guarantee))
with (P/'sd-state-matrix.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(states[0]));w.writeheader();w.writerows(states)

rail_min,rail_max=3.17792940594,3.50549558923
bleed=1010;cap=47e-6;injection_budget=100e-6
floor=bleed*injection_budget
discharge=bleed*cap*math.log((rail_max-floor)/(.8-floor))
area=85*163.5/25.4**2
runtime=[]
for ah in [3.8,4.0,6.0]:
    for name,power,eff in [('light',.660,.9),('active',1.805,.9),('heavy',3.96,.85)]:
        runtime.append(dict(capacity_Ah=ah,nominal_Wh=ah*3.7,scenario=name,
                            load_W=power,efficiency_assumption=eff,usable_energy_fraction=.8,
                            estimated_hours=ah*3.7*.8*eff/power))
mass=.020;friction=.3;lead=.0005;eta=.3;force=mass*9.81+friction
raw=(V/'partitions.bin').read_bytes();parts=[]
for off in range(0,len(raw),32):
    b=raw[off:off+32]
    if b[:2]!=b'\xaaP':break
    _,typ,sub,start,size,name,flags=struct.unpack('<HBBII16sI',b)
    assert start%4096==size%4096==0
    if typ==0:assert start%65536==0
    parts.append(dict(name=name.split(b'\0')[0].decode(),type=typ,subtype=sub,
                      offset=start,bytes=size,flags=flags))
for a,b in zip(parts,parts[1:]):assert a['offset']+a['bytes']<=b['offset']
assert parts[-1]['offset']+parts[-1]['bytes']==16*1024**2
assert raw[len(parts)*32:len(parts)*32+2]==b'\xeb\xeb'
assert raw[len(parts)*32+16:len(parts)*32+32]==hashlib.md5(raw[:len(parts)*32]).digest()
assert len(parts)==10
data=dict(scope='Independent arithmetic and static connectivity, not analog/device testing',
    proposal_new_pin_checks=checks,state_rows=len(states),
    uncertified_transition_rows=sum(x['electrical_supply_class']=='TRANSITION_BAND_NOT_CERTIFIED' for x in states),
    all_state_isolation_proven=False,
    supervisor_G15_falling_threshold_V=[1.4*.985,1.4*1.015],
    supervisor_conservative_release_V=1.4*1.015+1.4*.025,
    reset_release_delay_ms='20 typical; not a guaranteed shutdown deadline',
    bleed=dict(ohms_nominal=1000,maximum_ohms=bleed,capacitance_ceiling_assumption_F=cap,
               residual_injection_budget_assumption_A=injection_budget,
               VSD_below_0p8_s_if_assumptions_met=discharge,
               continuous_power_W_max=rail_max**2/990),
    required_slow_fall_V_per_s_if_using_discharge_to_avoid_undefined_host_band=(1.4*.985-1.08)/discharge,
    SD_switch_Ron_scenario=dict(ohms=.15,load_A=.5,drop_V=.075,loss_W=.0375,
                               card_rail_min_V=rail_min-.075,
                               scope='conservative scenario, not guaranteed system output capability'),
    capacitor_inrush_A_example=cap*rail_max/.001,
    host_low_pull_current_A=5*1.8/70000,
    board_area_square_inches=area,
    OSHPark_published_formula_USD_for_three=dict(two_layers=5*area,four_layers=10*area,
        scope='Area formula, not checkout/delivery quote; two-layer0.1524mm rule rejects0.150mm RNM gap'),
    battery_runtime=runtime,
    motor_example=dict(moving_mass_kg=mass,friction_N=friction,force_N=force,lead_m=lead,
                       screw_efficiency=eta,required_output_torque_Nm=force*lead/(2*math.pi*eta),
                       no_load_12mm_time_s_at90rpm=.012/(lead*90/60),
                       note='Illustrative scenario only; actual motor speed/load, travel, mass and mechanics unqualified'),
    partitions=parts,partition_validation='PASS: IDF generation and independent alignment/overlap/end/MD5',
    charging_enabled=False,production_modified=False)
(V/'calculations.json').write_text(json.dumps(data,indent=2)+'\n')
print('PASS static pin/partition/arithmetic checks;',len(states),'state rows;',data['uncertified_transition_rows'],
      'transition rows explicitly NOT certified; electrical closure remains blocked.')
