"""Reproducible planning estimates. Load currents/efficiencies are assumptions, not measurements."""
import json,math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
loads=[('P4 / flash / PSRAM / on-module conversion',.350,.650),('C6 wireless average / burst allowance',.060,.400),('LCD and capacitive touch logic allowance',.030,.060),('HOTHMI backlight equivalent: 30% / 100%, 90% LED-driver efficiency',12*.080*.30/.90/3.3,12*.080/.90/3.3),('Unselected camera allowance',0,.200),('microSD allowance',.005,.100),('Keys / indicator / miscellaneous',.005,.020)]
states=[('Reading/light use',.200,.90),('Active planning case',sum(x[1] for x in loads),.90),('Sustained heavy work',1.200,.85),('Standby sensitivity only',.005,.75)]
capacities=[1000,1500,2000,2500]
result={'status':'PLANNING ASSUMPTIONS ONLY','rail_v':3.3,'nominal_cell_v':3.7,'usable_energy_fraction':.80,'load_assumptions':[{'item':n,'active_a':a,'peak_a':b} for n,a,b in loads],'active_total_a':sum(x[1] for x in loads),'simultaneous_peak_a':sum(x[2] for x in loads),'runtime_hours':{n:{str(c):3.7*c/1000*.80*eta/(3.3*amps) for c in capacities} for n,amps,eta in states}}
for a in [.547,1.,1.753,1.8]:
 loss=3.3*a*(1/.9-1)
 result.setdefault('regulator_90pct_estimates',[]).append({'output_a':a,'loss_w':loss,'delta_t_63k_per_w':63*loss,'input_a_at_3v':3.3*a/(.9*3)})
factor_min=1+1e6*.99/(300e3*1.01);factor_max=1+1e6*1.01/(300e3*.99)
result['uvlo_sys_raw_v']={'fall_typ':.7*(1+1e6/300e3),'rise_typ':.8*(1+1e6/300e3),'fall_worst_bounds':[.67*factor_min,.73*factor_max],'rise_worst_bounds':[.77*factor_min,.83*factor_max]}
result['worst_boost_planning']={'vin_v':2.85,'iout_a':1.8,'eta_assumed':.9,'L_h':1.5e-6,'fsw_hz':2.4e6}
w=result['worst_boost_planning'];D=(3.3-w['vin_v'])/3.3
w['inductor_peak_a']=w['iout_a']/(w['eta_assumed']*(1-D))+w['vin_v']*D/(2*w['fsw_hz']*w['L_h'])
w['rhp_zero_hz']=(1-D)**2*3.3/(2*math.pi*w['iout_a']*w['L_h'])
sys_i=3.3*result['active_total_a']/.9/4.4;chg=max(0,.5-sys_i)
result['usb500_active_example']={'sys_current_a':sys_i,'remaining_charge_a':chg,'charger_loss_w':(.5*(5-4.4)+chg*(4.4-3.7)),'caution':'Loss formula is a preliminary steady-state estimate; DPPM, thermal and input-current tolerances change operation.'}
(root/'validation/power-estimates.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
