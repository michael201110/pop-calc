# pop!calc firmware

The desktop preview runs the same C++ calculator core as the ESP32-P4 target. It shows the rendered display and a clickable keypad without needing a board.

![Desktop preview with physical keypad layout](docs/preview-854x480.png)

## Run the preview on Windows

Install Python 3.11 or newer. From the repository root:

```powershell
python firmware/tools/bootstrap_tools.py zig
python firmware/tools/build_host.py
python firmware/tools/preview.py --resolution 854x480
```

Open [the preview](http://127.0.0.1:8765). Stop it with Ctrl+C before rebuilding on Windows. You do not need ESP-IDF to run the preview.

## Run the preview on Linux

Use Python 3.11+, a C++17 compiler and CMake 3.20+. From the repository root:

```sh
cmake -S firmware -B firmware/build-host -DPOPCALC_HOST_BUILD=ON
cmake --build firmware/build-host --parallel 2
ctest --test-dir firmware/build-host --output-on-failure
python3 firmware/tools/preview.py --resolution 854x480
```

## Where next?

- [Calculator controls](docs/calculator-ui-guide.md) and [supported math](docs/mathematical-capabilities.md)
- [Build and test details](docs/build.md) and [firmware architecture](docs/architecture.md)
- [USB and target setup](docs/home-bring-up.md) and [display validation status](docs/display-driver-status.md)

Host results don't verify the physical display, keypad or power system. Use the [first-article checklist](../docs/first-article-release.md) for those checks.
