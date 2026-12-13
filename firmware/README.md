# pop!calc firmware

Run the desktop calculator from the repository root on Windows:

```powershell
python firmware/tools/bootstrap_tools.py zig
python firmware/tools/build_host.py
python firmware/tools/preview.py --port 8765 --resolution 854x480
```

Open [the local preview](http://127.0.0.1:8765). The same C++ calculator core runs on desktop and target. The host build runs native correctness tests and writes generated results under an ignored validation directory.

- [Build and flash toolchain notes](docs/build.md)
- [Calculator UI](docs/calculator-ui-guide.md)
- [Math capabilities](docs/mathematical-capabilities.md)
- [Hardware status and bench order](../docs/prototype.md)
- [First-unit peripheral commissioning, real motor/Hall, ADC and CSI bench profiles](docs/home-bring-up.md)

Do not flash a target until its exact silicon revision and safe power setup are known. Native tests do not qualify the physical hardware.

