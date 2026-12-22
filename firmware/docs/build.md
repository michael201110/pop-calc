# Build the firmware

For desktop only, use the [firmware quick start](../README.md). For an ESP32-P4 build, install the workspace-local SDK and pinned environment below. The checkout uses ESP-IDF 6.1 and Python 3.13 for target tooling. For firmware build options, run `python firmware/tools/build_idf.py --help`. These build commands do not connect to or flash devices.

```powershell
python firmware/tools/bootstrap_tools.py zig
python firmware/tools/bootstrap_tools.py idf
$env:IDF_TOOLS_PATH = Join-Path (Get-Location) '.tools/idf-tools'
$env:IDF_PATH = Join-Path (Get-Location) '.tools/idf'
py -3.13 .tools/idf/tools/idf_tools.py install --targets esp32p4
py -3.13 .tools/idf/tools/idf_tools.py install-python-env
# Restore the recorded package set in the workspace-local IDF environment:
& .tools/idf-tools/python_env/idf6.1_py3.13_env/Scripts/python.exe -m pip install -r firmware/tools/idf-python-requirements.txt -c firmware/tools/idf-python-constraints.txt
python firmware/tools/build_host.py
python firmware/tools/model_preview.py

```

Select the profile only after reading the actual chip revision. Use [the current prototype bring-up gates](../../BOM.md#before-ordering-and-powering) before connecting hardware.
