from pathlib import Path
import re,sys
p=Path(r'C:/Users/michael/AppData/Local/Autodesk/webdeploy/production/736d2b4c5e6b95e77c11721da222cf21c6a1fc1f/Api/Python/packages/adsk/fusion.py')
s=p.read_text(encoding='utf8')
for name in sys.argv[1:]:
 m=re.search(r'^class '+re.escape(name)+r'\(',s,re.M)
 if m:
  n=re.search(r'^class ',s[m.end():],re.M);end=m.end()+n.start() if n else len(s)
  print(s[m.start():end][:16000])
