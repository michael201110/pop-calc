"""Build the static calculator preview. Requires an activated Emscripten SDK."""
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from shutil import copyfile, copytree, which
from subprocess import run

os.chdir(Path(__file__).resolve().parents[1])
out = Path("build-pages")
out.mkdir(exist_ok=True)
src = Path("pages")
copytree("model3d/vendor", out / "vendor", dirs_exist_ok=True)
for name in ["model_meta.json", "keys.json", "popcalc.glb", "decoder.js", "LICENSE-meshoptimizer.txt"]:
    copyfile(src / name, out / name)
copyfile("docs/LICENSE_DEJAVU", out / "LICENSE-font.txt")
copyfile("docs/LICENSE_INTER", out / "LICENSE_INTER")
(out / ".nojekyll").touch()
html = (src / "index.html").read_text(encoding="utf8")
html = html.replace("// BROWSER_FIRMWARE_BRIDGE", Path("host/browser.js").read_text(encoding="utf8"))
(out / "index.html").write_text(html, encoding="utf8")
copyfile("host/tutor.js", out / "tutor.js")

components = sorted(p for p in Path("components").iterdir() if p.is_dir())
includes = ["-I" + str(p / "include") for p in components]
sources = [s for p in components for s in sorted(p.iterdir()) if s.suffix in {".cpp", ".c"}]
sources.append(Path("host/browser.cpp"))
cache = Path("build-pages-obj")
cache.mkdir(parents=True, exist_ok=True)


def compile_source(source):
    obj = cache / (source.parent.name + "-" + source.name + ".o")
    cpp = source.suffix == ".cpp"
    flags = ["-std=c++17", "-fwasm-exceptions"] if cpp else []
    run([which("em++" if cpp else "emcc"), "-O2", *flags, *includes,
         "-c", source, "-o", obj], check=True)
    return obj


with ThreadPoolExecutor(max_workers=4) as pool:
    objects = list(pool.map(compile_source, sources))
run([which("em++"), "-O2", "-fwasm-exceptions", *objects, "--no-entry", "-sMODULARIZE=1",
     "-sEXPORT_ES6=1", "-sALLOW_MEMORY_GROWTH=1", "-sSTACK_SIZE=4194304",
     "-sEXPORTED_RUNTIME_METHODS=cwrap,HEAPU16", "-sENVIRONMENT=web",
     "-o", out / "calculator.js"], check=True)
