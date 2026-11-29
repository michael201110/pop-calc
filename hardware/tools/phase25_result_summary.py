from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];O=R/'hardware/mechanical/fusion360/Phase25Calculator';P=O/'reports'
summary={}
for filename in ['static-interference.json','key-travel.json','parameter-tests.json','interface-clearance.json','camera-sweep.json','service-opening.json','native-reopen-validation.json','design-summary.json']:
 p=P/filename
 if not p.exists():summary[filename]='NOT EXECUTED';continue
 v=json.loads(p.read_text())
 if filename=='camera-sweep.json':
  summary[filename]={'positions':len(v),'hit_positions':sum(bool(x['hits']) for x in v),'additional_non_F1_hits':[h for x in v for h in x['hits'] if 'F1_' not in h['a'] and 'F1_' not in h['b']]}
 elif filename=='key-travel.json':summary[filename]={'switch_envelope_compressions':len(v['49_intentional_static_switch_envelope_compressions']),'other_hits':v['other_hits_including_known_F1']}
 elif filename=='service-opening.json':summary[filename]={'positions':len(v['positions']),'hits_by_lift':[(x['rear_lift_mm'],len(x['hits'])) for x in v['positions']]}
 elif filename=='static-interference.json':summary[filename]={'hits':v['hits'],'feature_errors':v['errors'],'key_centres':v.get('native_key_centres_verified')}
 else:summary[filename]=v
(P/'result-summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
