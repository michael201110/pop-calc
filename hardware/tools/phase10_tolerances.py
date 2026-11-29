"""Explicit fit sensitivities, not fabricated supplier process tolerances."""
from pathlib import Path
import json
HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase10'
checks=[
 dict(fit='module to cartridge pan',nominal_mm=.6,assumed_losses_mm=[.16,.15,.15],source='Phase5 allocated max height; assumed PCB thickness/placement/pan location errors, do not double-count module0.2 allowance'),
 dict(fit='recessed display carrier to main front',nominal_mm=.3,assumed_losses_mm=[.15,.15],source='0.3 nominal Z gap; assumed carrier and PCB location variation'),
 dict(fit='key stem to maximum switch+solder',nominal_mm=.1,assumed_losses_mm=[.1,.05],source='switch0.75 max from general manufacturer tolerance;0.1 nominal solder allowance already included; extra stem/solder errors are assumptions'),
 dict(fit='camera guide to recessed display frame',nominal_mm=.2,assumed_losses_mm=[.1,.1],source='0.2 nominal Z clearance; assumed guide/frame location errors'),
 dict(fit='keycap radial hole alignment',nominal_mm=.2,assumed_losses_mm=[.05,.025,.15],source='assumed cap diameter+0.1,hole diameter-0.05,centre misalignment0.15'),
 dict(fit='battery swollen insulated rear gap',nominal_mm=.5,assumed_losses_mm=[.15,.1],source='existing0.7 swelling assumption; assumed pack location and rear-wall error; unknown real swelling not qualified'),
 dict(fit='cartridge side corridor per side',nominal_mm=.5,assumed_losses_mm=[.05,.05,.1],source='assumed sleeve/cartridge width errors and lateral misalignment')]
for c in checks:
    c['remaining_mm']=round(c['nominal_mm']-sum(c['assumed_losses_mm']),6)
    c['result']='CONDITIONAL positive under assumptions' if c['remaining_mm']>0 else 'BLOCKED: no positive tolerance margin'
report={'status':'CONDITIONAL / critical tolerance gates remain','checks':checks,'flexes':{
 'display':{'pocket_mm':[77,28.5,4.95,15,15.5,5.25],'bend_radius_mm':1,'status':'assumed radius only; vendor tail thickness/contact/bend and folding fatigue approval required'},
 'keyboard':{'loop_mm':[78,57,6.4,12,11.5,3.6],'seating_travel_mm':1.2,'status':'connector orientation/cable length/strain and entire mated installation path unqualified'},
 'camera':{'allocation_mm':[50,3,6.5,5.5,27,6.2],'travel_mm':12,'status':'sensor/tail/latch unselected; dynamic bend/strain/cycle life unknown'}},
 'thermal_length_sensitivity_mm':180*(23-16)*1e-6*80,'thermal_note':'Aluminium23ppm/K versus illustrative FR416ppm/K over180mm and80K, not a specified operating range or actual cartridge material'}
(V/'tolerance-flex-review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(checks,indent=2))
