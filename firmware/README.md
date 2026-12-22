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
- [Hardware status and bench order](../BOM.md#before-ordering-and-powering)
- [First-unit peripheral commissioning, real motor/Hall, ADC and CSI bench profiles](docs/home-bring-up.md)

Do not flash a target until its exact silicon revision and safe power setup are known. Native tests do not qualify the physical hardware.


## GitHub Pages preview

With Python 3, Node.js 22.12+ and Emscripten 4.0.23 activated, run these commands from the repository root.

```sh
python firmware/tools/build_pages.py
node firmware/tools/test_tutor.mjs
```

The static site is written to `firmware/build-pages/`. Publish the contents together, including the WebAssembly binary, `tutor.js`, and the model. The Pages shell and assets in `firmware/pages/` are based on the archived Pages revision `335a14d`. Its model has corrected triangle geometry for nine broken SHIFT and ALPHA letters. The desktop preview uses an older model with a different enclosure and key legends.

### AI Tutor

Open **AI Tutor** on the third Home page or select **Open tutor** in the preview sidebar. Choose an activity, enter a question and use left/right to choose Hint, Steps or Answer. Enter sends, AC cancels and Back returns to the menu. Select OK after a reply to ask a follow-up about that exchange. Explain uses the last completed calculation. Scan accepts a PNG, JPEG or WebP file up to 5 MiB.

Select **Enable Puter** and sign in before sending. The preview loads the [Puter SDK](https://docs.puter.com/AI/chat/) on demand. Your Puter account covers usage and charges may apply. The browser sends the question, angle mode, chosen activity and response style, plus any selected image or previous exchange used for a follow-up. No shared API key or local inference service is required. Disconnect disables requests for this preview and leaves the Puter login intact.

The calculator keeps up to six exchanges in memory. Reloading or entering exam mode clears them. This does not erase anything already sent to the provider. Exam mode also blocks tutor entry and cancels pending requests. The LCD supports plain ASCII replies and basic math expressions. For supported numeric input the calculator shows its own result alongside the reply, except in Hint mode.
