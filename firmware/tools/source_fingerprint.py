"""Project build-input identity, excluding validation copies and CAD artifacts."""
from pathlib import Path
import hashlib

SOURCE_SUFFIXES={'.cpp','.hpp','.c','.h','.inc','.cc','.cxx','.hh'}

def project_inputs(firmware,profile=None,diagnostics=False,focus=False,target_variant=None):
    firmware=Path(firmware)
    paths=set()
    roots=('components','main') if profile else ('components','host','tests')
    for name in roots:
        for path in (firmware/name).rglob('*'):
            if path.is_file() and (path.suffix.lower() in SOURCE_SUFFIXES or path.name=='CMakeLists.txt' or path.name.startswith('Kconfig')):
                paths.add(path)
    # Both native build entry points and generated-map inputs are part of the
    # recorded project identity, not substitutes for hashing keymap.inc itself.
    for name in ('CMakeLists.txt','keymap.json','tools/keymap.py','tools/source_fingerprint.py'):
        paths.add(firmware/name)
    if profile:
        if profile not in ('rev3','legacy'):
            raise ValueError('Explicit supported target profile required')
        tag=target_variant or profile+('-focus' if focus else '-diagnostics' if diagnostics else '')
        for name in ('tools/build_idf.py','sdkconfig.defaults',f'sdkconfig.{profile}',f'build-{tag}/sdkconfig',f'build-{tag}/config/sdkconfig.h'):
            paths.add(firmware/name)
        if diagnostics:
            paths.add(firmware/'sdkconfig.diagnostics')
        if tag.endswith('-commissioning'):
            paths.add(firmware/'sdkconfig.commissioning')
        if '-peripheral-bench' in tag:
            paths.add(firmware/'sdkconfig.peripheral-bench')
        if tag.endswith('-stationary-csi'):
            for name in ('tools/verify_camera_components.py','sdkconfig.stationary-csi-bench',
                         'diagnostics/camera-csi/main/camera_csi.c','diagnostics/camera-csi/main/camera_csi_shared.h',
                         'diagnostics/camera-csi/dependencies.lock'):
                paths.add(firmware/name)
        if focus:
            for name in ('sdkconfig.focus','tools/check_focus_panel.py',f'build-{tag}/focus/popcalc_focus_init.hpp',f'build-{tag}/focus/profile.defaults'):
                paths.add(firmware/name)
            if tag.endswith('-witness'):
                paths.add(firmware/'sdkconfig.exam-indicator')
    else:
        paths.add(firmware/'tools/build_host.py')
        # Bind executed Python acceptance/live tools and browser resources too.
        # Otherwise changing their assertions could leave an apparently current
        # C++-only fingerprint beside results from an older test implementation.
        paths.update((firmware/'tests').glob('*.py'))
        paths.update((firmware/'tools').glob('*.py'))
        for name in ('tools/preview.py','tools/benchmark.py','host/index.html'):
            paths.add(firmware/name)
    missing=[str(path) for path in paths if not path.is_file()]
    if missing:
        raise FileNotFoundError('Missing required build fingerprint input: '+', '.join(missing))
    return {path.relative_to(firmware).as_posix():hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(paths)}

def source_scope(profile=None,diagnostics=False,focus=False):
    scope = {
        'version':4,
        'roots':['components','main'] if profile else ['components','host','tests'],
        'suffixes':sorted(SOURCE_SUFFIXES),
        'configuration':'Project/component CMake, Kconfig, generated keymap and generator/build tools; selected SDK profile/defaults and resolved sdkconfig/sdkconfig.h for target',
        'profile':profile,
        'diagnostics':diagnostics,
        'excludes':'Validation/baseline copies, CAD and unrelated build directories; external ESP-IDF/toolchain sources are identified separately by the documented pinned environment',
        'native_validation_inputs':'All tests/*.py, actual preview/benchmark tools and host/index.html; target scope retains only target/build inputs',
    }
    if focus:
        scope['focus_vendor_generated_table'] = True
    return scope
