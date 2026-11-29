from pathlib import Path
import json,math
R=Path(__file__).resolve().parents[2];O=R/'hardware/mechanical/fusion360/Phase25Calculator'
sites=json.loads((O/'reports/PCB-footprint-sites.json').read_text())
def intersect(a,b):return min(a[2],b[2])-max(a[0],b[0])>1e-6 and min(a[3],b[3])-max(a[1],b[1])>1e-6
def local(f):
 x,y,w,h=f['bbox_xy_mm'];return[x-50.3,y-9.33,x-50.3+w,y-9.33+h]
rows=[]
for X in [1.1,89.5]:
 for Y in [70,118,172]:rows.append({'support_X':X,'support_Y':Y,'front_footprint_XY_overlaps':[f['reference'] for f in sites if f['front'] and intersect([max(X,5),Y,min(X+4.4,90),Y+2],local(f))]})
data={'baseline_front_edge_seats':rows,'revised_right_upper_seat_Y64_overlaps':[f['reference'] for f in sites if f['front'] and intersect([89.5,64,90,66],local(f))],'back_footprints_under_camera_frame_XY':[f['reference'] for f in sites if not f['front'] and intersect([52,0,88,47],local(f))],'back_footprints_under_nominal_battery_XY':[f['reference'] for f in sites if not f['front'] and intersect([17,80,67,170],local(f))],'interpretation':'Footprint XY boxes are source-derived placement evidence, not qualified mounted heights. No PCB changes.'}
keys=json.loads((O/'reports/keyboard-coordinate-verification.json').read_text());pairs=[]
for i,a in enumerate(keys):
 for b in keys[i+1:]:
  pitch=math.hypot(a['x']-b['x'],a['y']-b['y']);pairs.append({'a':a['switch'],'b':b['switch'],'front_web_mm':pitch-(a['diameter']+b['diameter'])/2-.3,'flange_gap_mm':pitch-(a['diameter']+b['diameter'])/2-.6})
data['minimum_hole_web']=min(pairs,key=lambda p:p['front_web_mm']);data['minimum_flange_gap']=min(pairs,key=lambda p:p['flange_gap_mm'])
(O/'reports/footprint-clearance-review.json').write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2))
