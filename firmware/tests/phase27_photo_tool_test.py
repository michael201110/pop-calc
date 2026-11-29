"""Execute the actual host CLI with original JPEG fixtures; no camera/USB test."""
from pathlib import Path
import argparse
import datetime
import hashlib
import io
import json
import os
import subprocess
import tempfile
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--binary", type=Path, default=Path(os.environ.get(
    "POPCALC_PHOTO_TOOL", str(ROOT / "firmware/build-host-phase13/popcalc_photo_tool.exe"))))
parser.add_argument("--output", type=Path, default=ROOT / "firmware/validation/phase27-continuation/photo-tool")
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
assert args.binary.is_file(), f"Build the actual photo tool first: {args.binary}"
results = []


def run(*values, expected=0):
    command = [str(args.binary.resolve()), *map(str, values)]
    process = subprocess.run(command, capture_output=True, text=True, timeout=20)
    record = {"command": command, "returncode": process.returncode,
              "stdout": process.stdout, "stderr": process.stderr, "expected_exit": expected}
    results.append(record)
    assert process.returncode == expected, record
    return json.loads(process.stdout)


def snapshot(directory):
    return {str(p.relative_to(directory)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in directory.rglob("*") if p.is_file() and p.name != ".photo-repository.lock"}


with tempfile.TemporaryDirectory(prefix="photo-cli-", dir=args.output.resolve()) as temporary:
    work = Path(temporary).resolve()
    assert work.parent == args.output.resolve()  # Only this owned fixture tree is cleaned up.
    repository = work / "repository"
    baseline, progressive = work / "baseline.jpg", work / "progressive.jpg"
    pixels = Image.new("RGB", (3, 2), (31, 62, 193))
    pixels.putpixel((1, 1), (244, 127, 13))
    pixels.save(baseline, format="JPEG", quality=85)
    pixels.save(progressive, format="JPEG", quality=85, progressive=True)
    fixture_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (baseline, progressive)}
    fixture_data = {p.name: p.read_bytes() for p in (baseline, progressive)}
    for data in fixture_data.values():
        image = Image.open(io.BytesIO(data));image.load()
        assert image.size == (3, 2) and image.mode == "RGB"

    untouched = work / "must-not-be-created"
    run("--root", untouched, "--restricted", "list", expected=3)
    assert not untouched.exists()
    run("--root", untouched, "verify", "../outside", expected=2)
    run("--root", untouched, "delete", "1", expected=2)
    run("--root", untouched, "list", "extra", expected=2)
    run("list", expected=2)
    assert not untouched.exists()

    assert run("--root", repository, "list")["count"] == 0
    first = run("--root", repository, "import", baseline)["imported"]
    second = run("--root", repository, "import", progressive)["imported"]
    assert first["id"] != second["id"] and first["width"] == 3 and first["height"] == 2
    listing = run("--root", repository, "list")
    assert listing["count"] == 2 and listing["used_bytes"] == sum(len(b) for b in fixture_data.values())
    assert listing["physical_testing"] is False
    run("--root", repository, "verify", first["id"])
    run("--root", repository, "verify", second["id"])
    for invalid in ("0", "-1", "+1", "01", "0x1", "4294967296", "1junk", "object-00.jpg"):
        run("--root", repository, "verify", invalid, expected=2)
    run("--root", repository, "verify", "99999", expected=3)

    exported = work / "roundtrip.jpg"
    run("--root", repository, "export", first["id"], exported)
    assert exported.read_bytes() == fixture_data[baseline.name]
    image = Image.open(exported);image.load();assert image.size == (3, 2)
    run("--root", repository, "export", second["id"], exported, expected=3)
    assert exported.read_bytes() == fixture_data[baseline.name]
    forbidden = repository / "must-not-be-exported.jpg"
    run("--root", repository, "export", first["id"], forbidden, expected=3)
    assert not forbidden.exists()
    run("--root", repository, "export", "99999", work / "unknown.jpg", expected=3)
    assert not (work / "unknown.jpg").exists()
    assert not list(work.rglob("*.pending"))

    bad = work / "not-jpeg.jpg";bad.write_bytes(b"this is not a JPEG")
    run("--root", repository, "import", bad, expected=3)
    bad.write_bytes(fixture_data[baseline.name][:-10])
    run("--root", repository, "import", bad, expected=3)
    bad.write_bytes(b"x" * (2 * 1024 * 1024 + 1))
    run("--root", repository, "import", bad, expected=3)
    assert run("--root", repository, "list")["count"] == 2
    run("--root", repository, "delete", str(first["id"]), expected=2)
    run("--root", repository, "delete", "confirm", "99999", expected=3)
    assert run("--root", repository, "list")["count"] == 2
    run("--root", repository, "delete", "confirm", first["id"])
    remaining = run("--root", repository, "list")
    assert remaining["count"] == 1 and remaining["photos"][0]["id"] == second["id"]
    assert remaining["used_bytes"] == len(fixture_data[progressive.name])
    run("--root", repository, "verify", first["id"], expected=3)
    run("--root", repository, "verify", second["id"])

    damaged = work / "damaged"
    created = run("--root", damaged, "import", baseline)["imported"]
    objects = list(damaged.glob("object-*.jpg"));assert len(objects) == 1
    payload = bytearray(objects[0].read_bytes());payload[-3] ^= 1;objects[0].write_bytes(payload)
    before = snapshot(damaged)
    run("--root", damaged, "verify", created["id"], expected=3)
    run("--root", damaged, "export", created["id"], work / "damaged-export.jpg", expected=3)
    assert not (work / "damaged-export.jpg").exists() and snapshot(damaged) == before
    for catalog in damaged.glob("catalog-*.bin"):
        catalog.write_bytes(b"damaged catalog, preserve all data")
    before = snapshot(damaged)
    run("--root", damaged, "list", expected=3)
    assert snapshot(damaged) == before

    degraded=work/'degraded'
    old=run('--root',degraded,'import',baseline)['imported']
    run('--root',degraded,'import',progressive)
    newest=max(degraded.glob('catalog-*.bin'),key=lambda p:int.from_bytes(p.read_bytes()[8:16],'little'))
    newest.write_bytes(newest.read_bytes()[:11])
    before=snapshot(degraded)
    recovered=run('--root',degraded,'list')
    assert recovered['count']==1 and recovered['recovery_required']
    run('--root',degraded,'import',baseline,expected=3)
    run('--root',degraded,'delete','confirm',old['id'],expected=3)
    run('--root',degraded,'export',old['id'],work/'recovered.jpg')
    assert (work/'recovered.jpg').read_bytes()==fixture_data[baseline.name] and snapshot(degraded)==before

report = {"recorded_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "result": "PASS", "commands_executed": len(results),
          "binary": str(args.binary.resolve()), "binary_sha256": hashlib.sha256(args.binary.read_bytes()).hexdigest(),
          "source_sha256": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in (
              "firmware/host/photo_tool.cpp", "firmware/components/media/photos.cpp",
              "firmware/components/media/photo_files.cpp", "firmware/components/media/include/pc/photos.hpp",
              "firmware/tests/phase27_photo_tool_test.py")},
          "fixtures": {"producer": "Pillow RGB3x2 baseline/progressive JPEG; decoded before use",
                       "sha256": fixture_hashes, "physical_camera_input": False},
          "cases": results, "physical_testing": False,
          "scope": "Actual host CLI process, JPEG import/read verification/no-overwrite export/deletion/recovery tests; no camera, ESP32, USB or flash hardware execution"}
(args.output / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(f"PASS {len(results)} actual photo-tool CLI commands; host fixtures only")
