# pop!calc firmware

[Home build and USB bring-up](docs/home-bring-up.md) · [Calculator UI guide](docs/calculator-ui-guide.md) · [Mathematical capabilities](docs/mathematical-capabilities.md)

The preview uses the same ESP-IDF/C++ calculator core as the target, with a host display and keypad. The target diagnostic build provides USB serial calculation and status before the physical panel is qualified. [Display integration status](docs/display-driver-status.md) · [Architecture](docs/architecture.md)

From repository root, after local tools are installed:

```powershell
python firmware/tools/build_host.py
python firmware/tools/preview.py --port 8765 --resolution 854x480
```

Open [the local preview](http://127.0.0.1:8765). Stop it before rebuilding its executable on Windows. The browser shows the native C++ RGB565 framebuffer in the Focus display's 854 × 480 landscape geometry.

![Desktop preview with physical keypad layout](docs/preview-854x480.png)

Native math, input and UI checks, preview integration tests and ESP32-P4 cross-build logs are generated under `validation/`. For the historical implementation, see [Phase 27](../docs/phase27-firmware.md) and the [Phase 14 handover](../docs/phase14-handover.md).
