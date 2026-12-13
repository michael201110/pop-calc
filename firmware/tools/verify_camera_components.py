"""Verify and stage the exact camera probe packages into an ignored build tree."""
from pathlib import Path
import hashlib
import json

# Package and manifest fingerprints from the camera-csi dependency lock and
# previously cached Espressif registry packages. Do not accept a different
# package merely because a directory has the expected name.
PINS = {
    'cmake_utilities': ('0.5.3', '351350613ceafba240b761b4ea991e0f231ac7a9f59a9ee901f751bddc0bb18f', '8a8857db28aa1ed552b027319b6c4434c98dc01a6d92cb3004ad4d5a70a4003e'),
    'esp_cam_sensor': ('2.7.0', '80d07d12ac94b5bd02c0feb81a9d6500f8c2bcae1f2cbb6ad882e20c39a84d35', '6892c6428abd7e2c7a810ee01f6ae6eb4c1861ea9d04c24c3e22f108c97b2464'),
    'esp_sccb_intf': ('1.0.0', 'fcf118cd29a1caaf3b09bacd99975bc035c996b470474dfb950202c16e06d7b5', '48f00e3d6c45cd7f888b1e6c5ec0a9ef39cd49df4caea04caa4526bc2d83ae55'),
}

def stage(source, build):
    source = Path(source).resolve()
    stage_root = Path(build) / 'verified-camera-components'
    report = {}
    dirs = []
    for name, (version, component_hash, manifest_hash) in PINS.items():
        src = source / ('espressif__' + name)
        if (src / '.component_hash').read_text().strip() != component_hash:
            raise ValueError(f'{name}: component lock mismatch')
        raw = (src / 'CHECKSUMS.json').read_bytes()
        if hashlib.sha256(raw).hexdigest() != manifest_hash:
            raise ValueError(f'{name}: checksum manifest mismatch')
        manifest = json.loads(raw)
        if manifest['algorithm'] != 'sha256':
            raise ValueError(f'{name}: unrecognized checksum algorithm')
        dest = stage_root / name
        paths = {entry['path'] for entry in manifest['files']}
        if len(paths) != len(manifest['files']):
            raise ValueError(f'{name}: duplicate file records')
        if dest.exists():
            extra = {p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()} - paths
            if extra:
                raise ValueError(f'{name}: unexpected files in staged source: {sorted(extra)}')
        for entry in manifest['files']:
            rel = Path(entry['path'])
            if rel.is_absolute() or '..' in rel.parts:
                raise ValueError(f'{name}: invalid relative path')
            file = (src / rel).resolve()
            if not file.is_relative_to(src.resolve()):
                raise ValueError(f'{name}: source path escaped package')
            data = file.read_bytes()
            if len(data) != entry['size'] or hashlib.sha256(data).hexdigest() != entry['hash']:
                raise ValueError(f'{name}: corrupt source file {rel}')
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.is_file() or target.read_bytes() != data:
                target.write_bytes(data)
        dirs.append(dest.resolve().as_posix())
        report[name] = dict(version=version, component_hash=component_hash, manifest_sha256=manifest_hash, files=len(paths))
    return dirs, report
