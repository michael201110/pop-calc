# pop!calc firmware

[Open the interactive calculator](https://michael201110.github.io/pop-calc/). The demo runs locally in a WebGL 2 browser with WebAssembly. Reloading resets the simulated session.

Run the desktop calculator from the repository root on Windows:

```powershell
python firmware/tools/bootstrap_tools.py zig
python firmware/tools/build_host.py
python firmware/tools/model_preview.py
```

Open [the local preview](http://127.0.0.1:8765). The same C++ calculator core runs on desktop and target. The host build runs native correctness tests and writes generated results under an ignored validation directory.

- [Build and flash toolchain notes](docs/build.md)
- [CG100-familiar UI overhaul](docs/cg100-ui-overhaul.md) — research-backed shell, apps and verification
- [CG100 feature-gap audit](docs/cg100-feature-gap-audit.md) — implemented status and remaining limits per app
- [Calculator UI](docs/calculator-ui-guide.md)
- [Math capabilities](docs/mathematical-capabilities.md)
- [CG100 feature inventory](../docs/cg100-research/features.md) and [UX patterns](../docs/cg100-research/ux_patterns.md)
- [Hardware status and bench order](../docs/prototype.md)
- [First-unit peripheral commissioning, real motor/Hall, ADC and CSI bench profiles](docs/home-bring-up.md)

Do not flash a target until its exact silicon revision and safe power setup are known. Native tests do not qualify the physical hardware.

