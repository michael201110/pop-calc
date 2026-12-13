"""Build-only ESP32-P4 profiles; never flashes or opens a serial port."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,time
from source_fingerprint import project_inputs,source_scope
from check_focus_panel import inspect as inspect_focus_example
from verify_camera_components import stage as stage_camera_components
F=Path(__file__).resolve().parents[1];R=F.parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('profile',choices=('rev3','legacy'),help='select the measured ESP32-P4 silicon family')
parser.add_argument('--diagnostics',action='store_true',help='build the headless USB serial diagnostic image')
parser.add_argument('--first-unit-commissioning',action='store_true',help='build the separate Rev3 USB image for new boards with pristine NVS')
parser.add_argument('--peripheral-bench',action='store_true',help='build the separate supervised Rev2 motor/Hall, battery ADC and speaker bench image')
parser.add_argument('--stationary-csi-components',type=Path,help='add one-shot stationary CSI to the peripheral bench, using the camera-csi pinned managed_components directory')
parser.add_argument('--focus-vendor',type=Path,help='build a separate gated bench image from the pinned Focus initialization file')
parser.add_argument('--verified-matrix',action='store_true',help='enable physical keys in a separate Focus build after verifying wiring and voltages')
parser.add_argument('--qualified-focus',choices=('clockwise','counterclockwise'),help='auto-start the verified Focus assembly in a distinct no-console build')
parser.add_argument('--qualified-brightness',type=int,choices=range(5,21),metavar='5..20',help='physically verified startup PWM duty in percent')
parser.add_argument('--verified-exam-witness',action='store_true',help='enable the separately verified board exam witness in the no-console build')
args=parser.parse_args()
profile=args.profile
focus=args.focus_vendor is not None
autostart=args.qualified_focus is not None
commissioning=args.first_unit_commissioning
peripheral_bench=args.peripheral_bench
csi=args.stationary_csi_components is not None
if csi and (not peripheral_bench or profile!='rev3'):
    parser.error('Stationary CSI requires the dedicated Rev3 peripheral-bench image')
if commissioning and (profile!='rev3' or focus or args.diagnostics or peripheral_bench):
    parser.error('First-unit commissioning uses its own headless Rev3 image')
if peripheral_bench and (focus or commissioning):
    parser.error('Peripheral bench uses its own headless serial image, not an auto-start display, commissioning or exam image')
if (args.verified_matrix or autostart) and not focus:
    parser.error('Focus or matrix options require --focus-vendor')
if autostart and (not args.verified_matrix or args.qualified_brightness is None or args.diagnostics):
    parser.error('Qualified Focus requires --verified-matrix and --qualified-brightness, with no console diagnostics')
if (args.qualified_brightness is not None or args.verified_exam_witness) and not autostart:
    parser.error('Choose --qualified-focus when requesting verified startup brightness or exam witness')
diagnostics=(args.diagnostics or focus or commissioning or peripheral_bench) and not autostart
tag=profile+('-commissioning' if commissioning else '-peripheral-bench' if peripheral_bench else '-focus' if focus else '-diagnostics' if diagnostics else '')
if csi:
    tag+='-stationary-csi'
if autostart:
    tag+=f'-qualified-{args.qualified_focus}-{args.qualified_brightness}'
    if args.verified_exam_witness:
        tag+='-witness'
elif args.verified_matrix:
    tag+='-matrix'
build=F/f'build-{tag}'
extra_defaults=';sdkconfig.diagnostics' if diagnostics else ''
if commissioning:
    extra_defaults+=';sdkconfig.commissioning'
if peripheral_bench:
    extra_defaults+=';sdkconfig.peripheral-bench'
if csi:
    extra_defaults+=';sdkconfig.stationary-csi-bench'
    try:
        csi_dirs,csi_report=stage_camera_components(args.stationary_csi_components,build)
    except (OSError,ValueError) as error:
        parser.error(str(error))
focus_report=None
expected_config={'CONFIG_POPCALC_FIRST_UNIT_COMMISSIONING':'y' if commissioning else 'n',
                 'CONFIG_POPCALC_PERIPHERAL_BENCH':'y' if peripheral_bench else 'n',
                 'CONFIG_POPCALC_STATIONARY_CSI_BENCH':'y' if csi else 'n'}
if csi:
    expected_config.update(CONFIG_SPIRAM='y',CONFIG_SPIRAM_MODE_HEX='y',CONFIG_CAMERA_OV5647='y',
                           CONFIG_CAMERA_OV5647_MIPI_RAW8_800X640_50FPS='y')
if peripheral_bench:
    expected_config.update(CONFIG_POPCALC_SERIAL_DIAGNOSTICS='y',CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG='y',
                           CONFIG_POPCALC_SPEAKER_DIAGNOSTIC='y',CONFIG_POPCALC_EXAM_INDICATOR='n',
                           CONFIG_POPCALC_FOCUS_DRIVER='n')
if commissioning:
    expected_config.update(CONFIG_POPCALC_SERIAL_DIAGNOSTICS='y',CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG='y',
                           CONFIG_POPCALC_FOCUS_DRIVER='n',CONFIG_POPCALC_EXAM_INDICATOR='n')
if focus:
    try:
        focus_report=inspect_focus_example(args.focus_vendor.read_bytes(), build/'focus/popcalc_focus_init.hpp')
    except (OSError,ValueError) as error:
        parser.error(str(error))
    options=[]
    expected_config.update({
        'CONFIG_SPIRAM':'y','CONFIG_SPIRAM_SPEED_80M':'y','CONFIG_POPCALC_FOCUS_DRIVER':'y',
        'CONFIG_POPCALC_MATRIX_QUALIFIED':'y' if args.verified_matrix else 'n',
        'CONFIG_POPCALC_FOCUS_BRINGUP':'n' if autostart else 'y',
        'CONFIG_POPCALC_FOCUS_QUALIFIED':'y' if autostart else 'n',
        'CONFIG_POPCALC_EXAM_INDICATOR':'y' if args.verified_exam_witness else 'n',
        'CONFIG_POPCALC_SERIAL_DIAGNOSTICS':'n' if autostart else 'y',
    })
    if args.verified_matrix:
        options.append('CONFIG_POPCALC_MATRIX_QUALIFIED=y')
    if autostart:
        options += ['CONFIG_ESP_CONSOLE_NONE=y', 'CONFIG_ESP_CONSOLE_SECONDARY_NONE=y', 'CONFIG_POPCALC_FOCUS_QUALIFIED=y',
                    f'CONFIG_POPCALC_FOCUS_START_DUTY={args.qualified_brightness}']
        expected_config.update(CONFIG_ESP_CONSOLE_NONE='y',CONFIG_ESP_CONSOLE_SECONDARY_USB_SERIAL_JTAG='n',
                                     CONFIG_POPCALC_FOCUS_START_DUTY=str(args.qualified_brightness),
                                     CONFIG_POPCALC_FOCUS_COUNTERCLOCKWISE='y' if args.qualified_focus=='counterclockwise' else 'n')
        if args.qualified_focus=='counterclockwise':
            options.append('CONFIG_POPCALC_FOCUS_COUNTERCLOCKWISE=y')
        if args.verified_exam_witness:
            extra_defaults+=';sdkconfig.exam-indicator'
    else:
        options.append('CONFIG_POPCALC_FOCUS_BRINGUP=y')
    overlay=build/'focus/profile.defaults'
    configuration='\n'.join(options)+'\n'
    if not overlay.is_file() or overlay.read_text(encoding='ascii')!=configuration:
        overlay.write_text(configuration,encoding='ascii')
    extra_defaults+=f';sdkconfig.focus;{overlay.as_posix()}'
env=os.environ.copy();env['IDF_PATH']=str(R/'.tools/idf');env['IDF_TOOLS_PATH']=str(R/'.tools/idf-tools');env['PYTHONIOENCODING']='utf-8';env['IDF_COMPONENT_MANAGER']='0'
env['POPCALC_CSI_ENABLED']='1' if csi else '0' # available during IDF's separate dependency-expansion CMake process
env['GIT_CEILING_DIRECTORIES']=str(R) # archived SDK must not inherit this project's unborn Git HEAD
python=R/'.tools/idf-tools/python_env/idf6.1_py3.13_env/Scripts/python.exe'
if not python.is_file() or not (R/'.tools/idf/tools/idf.py').is_file():
    raise SystemExit('ESP-IDF 6.1 workspace tools are missing. See firmware/docs/build.md for setup.')
export=subprocess.run([str(python),str(R/'.tools/idf/tools/idf_tools.py'),'export','--format','key-value'],env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
if export.returncode:print(export.stderr);raise SystemExit(export.returncode)
for line in export.stdout.splitlines():
    if '=' in line:
        k,v=line.split('=',1)
        if k.isidentifier():env[k]=v.replace('%PATH%',env.get('PATH',''))
env['VIRTUAL_ENV']=env['IDF_PYTHON_ENV_PATH']
# ESP-IDF6.1 tools.py forwards this supported setting to Ninja's -j option.
# Keep the space/memory-constrained laptop usable; this is process-local only.
env.setdefault('IDF_PY_BUILD_JOBS',os.environ.get('POPCALC_BUILD_JOBS','1'))
if not env['IDF_PY_BUILD_JOBS'].isdigit() or not 1<=int(env['IDF_PY_BUILD_JOBS'])<=16:
    raise SystemExit('IDF_PY_BUILD_JOBS must be an integer from1 to16')
cmd=[str(python),str(R/'.tools/idf/tools/idf.py'),'-B',str(build),'-D','IDF_TARGET=esp32p4','-D',f'SDKCONFIG={build/"sdkconfig"}','-D',f'SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.{profile}{extra_defaults}','build']
if csi:
    cmd[-1:-1]=['-D','POPCALC_CSI_COMPONENTS='+';'.join(csi_dirs)]
V=F/'validation';V.mkdir(exist_ok=True);start=time.monotonic()
with (V/f'idf-{tag}.log').open('w',encoding='utf8') as log:
    build_status=0
    # All images, not only Focus, are checked against the explicit gates.
    if expected_config:
        # An edited sdkconfig must not silently build a different hardware profile.
        build_status=subprocess.run(cmd[:-1]+['reconfigure'],cwd=F,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
        if build_status==0:
            resolved=dict(line.split('=',1) for line in (build/'sdkconfig').read_text().splitlines() if line.startswith('CONFIG_'))
            mismatches=[f'{key}={resolved.get(key,"n")} (expected {value})' for key,value in expected_config.items() if resolved.get(key,'n')!=value]
            if mismatches:
                log.write('\nRequested profile configuration mismatch: '+', '.join(mismatches)+'\n')
                build_status=2
    if build_status==0:
        build_status=subprocess.run(cmd,cwd=F,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
result={'profile':profile,'diagnostics':diagnostics,'IDF':'6.1','target':'esp32p4','build_jobs':int(env['IDF_PY_BUILD_JOBS']),'returncode':build_status,'status':'PASS' if build_status==0 else 'FAIL','seconds':round(time.monotonic()-start,2),'flashed':False,'hardware_tests':False}
if commissioning:
    result['first_unit_commissioning']=True
if peripheral_bench:
    result['supervised_peripheral_bench']=True
if csi:
    result['stationary_csi_components']=csi_report
if focus:
    result['focus_vendor']=focus_report
    result['focus_options']={'matrix':args.verified_matrix,'autostart_rotation':args.qualified_focus,
                            'brightness':args.qualified_brightness,'exam_witness':args.verified_exam_witness}
binary=build/'popcalc.bin'
if build_status==0:
    result.update(binary_bytes=binary.stat().st_size,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
    result['source_sha256']=project_inputs(F,profile,diagnostics,focus,target_variant=tag)
    result['flash_manifest']=str(build/'flasher_args.json')
result['source_fingerprint_scope']=source_scope(profile,diagnostics,focus)
result['build_command']=cmd
(V/f'idf-{tag}.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));print((V/f'idf-{tag}.log').read_text(encoding='utf8')[-2500:]);raise SystemExit(build_status)
