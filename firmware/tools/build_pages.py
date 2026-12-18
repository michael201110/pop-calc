"""Build a self-contained GitHub Pages site with Emscripten 4 and gltfpack."""
import os
from pathlib import Path
from shutil import copyfile, copytree
from subprocess import run

root = Path(__file__).resolve().parents[1]
os.chdir(root)
out = Path("build-pages")
out.mkdir(exist_ok=True)
deps = Path("../.tools/web/node_modules")
src = Path("model3d")
copytree(src/"vendor", out/"vendor", dirs_exist_ok=True)
for name in ["keys.json","model_meta.json"]:
    copyfile(src/name,out/name)
for source, target in [
    (deps/"three/LICENSE","LICENSE-three.txt"),
    (deps/"meshoptimizer/LICENSE.md","LICENSE-meshoptimizer.txt"),
    (deps/"meshoptimizer/meshopt_decoder.mjs","decoder.js"),
    (Path("docs/LICENSE_DEJAVU"),"LICENSE-font.txt"),
    (Path("docs/LICENSE_INTER"),"LICENSE_INTER")]:
    copyfile(source,out/target)
(out/".nojekyll").touch()
run(["node",deps/"gltfpack/cli.js","-i",src/"popcalc.glb","-o",out/"popcalc.glb",
     "-cc","-kn","-km","-ke","-vpf"],check=True)

html=(src/"index.html").read_text(encoding="utf8").replace("'/model/","'./")
html=html.replace("const gltfLoader = new GLTFLoader();","""import { MeshoptDecoder } from './decoder.js';
const gltfLoader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);""")
html=html.replace("real host firmware binary","calculator firmware running in your browser")
html=html.replace("setInterval(pollState, 150);","")
a=html.index("let commandChain")
b=html.index("const PAGE_NAMES",a)
html=html[:a]+Path("host/browser.js").read_text(encoding="utf8")+"\n"+html[b:]
a=html.index("async function pollState()")
b=html.index("    lastState = s;",a)
html=html[:a]+"""function pollState(s=lastState) {
  if (!s) return;
  try {
"""+html[b:]
html=html.replace("Math.min(window.devicePixelRatio || 1, 2)","Math.min(window.devicePixelRatio || 1, innerWidth < 860 ? 1.5 : 2)")
html=html.replace("const renderer = new THREE.WebGLRenderer", """if (!canvas.getContext('webgl2',{antialias:true,alpha:true})) {
  $('loadingText').textContent = 'Enable WebGL 2 or try a newer browser to explore pop!calc.';
  throw Error('WebGL 2 unavailable');
}
const renderer = new THREE.WebGLRenderer""")
(out/"index.html").write_text(html,encoding="utf8")

components = [Path("components")/x for x in "board calculator input display power storage connectivity camera media ui".split()]
cxx=os.environ.get("EMXX","em++.bat" if os.name=="nt" else "em++")
cc=cxx.replace("em++","emcc")
includes=["-I"+str(x/"include") for x in components]
objects=[]
for folder in components:
    for source in folder.glob("*.c"):
        obj=Path("build-host-design")/(source.stem+".wasm.o")
        obj.parent.mkdir(exist_ok=True)
        run([cc,"-O2",*includes,"-c",source,"-o",obj],check=True)
        objects.append(obj)
run([cxx,"-std=c++17","-O2","-fwasm-exceptions",*includes,
     *[s for d in components for s in sorted(d.glob("*.cpp"))],"host/browser.cpp",*objects,
     "--no-entry","-sMODULARIZE=1","-sEXPORT_ES6=1","-sALLOW_MEMORY_GROWTH=1",
     "-sSTACK_SIZE=4194304","-sEXPORTED_RUNTIME_METHODS=cwrap,HEAPU16",
     "-sENVIRONMENT=web","-o",out/"calculator.js"],check=True)
