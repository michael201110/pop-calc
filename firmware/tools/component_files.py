"""Create ESP-IDF component registration and physical/software map export."""
from pathlib import Path
import json,re
F=Path(__file__).resolve().parents[1]
deps={'board':'esp_driver_gpio esp_rom','calculator':'','input':'','display':'board heap','power':'board','storage':'board','connectivity':'board','camera':'board','media':'board','ui':'board calculator input display power storage camera media pthread'}
for name,d in deps.items():
    files=' '.join('"'+p.name+'"' for p in sorted((F/f'components/{name}').glob('*.cpp')))
    (F/f'components/{name}/CMakeLists.txt').write_text(f'idf_component_register(SRCS {files} INCLUDE_DIRS "include"'+(f' REQUIRES {d}' if d else '')+')\ntarget_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)\n')
    if name in ['calculator','ui','display','storage']:
        with (F/f'components/{name}/CMakeLists.txt').open('a') as out:out.write('target_compile_options(${COMPONENT_LIB} PRIVATE -fstack-usage)\n')
keys=json.loads((F/'keymap.json').read_text())
# keymap.json is the authoritative physical/software map. The legacy electrical
# CSV retains the pre-expanded mechanical row pitch; importing it here silently
# reverted the approved Fusion key spacing. Registration must not rewrite it.
assert len(keys)==49 and [k['switch'] for k in keys]==[f'SW{i}' for i in range(1,50)]
import subprocess,sys
subprocess.run([sys.executable,str(F/'tools/keymap.py')],check=True)
print('10 IDF components and 49-key independent software map written')
