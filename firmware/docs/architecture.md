# Firmware foundation

Historical Phase9 architecture follows. Current extensions and limitations are documented in the Phases11–12 handover (archive reference `../../docs/phases11-12-handover.md`), [capabilities](mathematical-capabilities.md) and [UI guide](calculator-ui-guide.md). The older “no exact/CAS” and single-curve descriptions below describe that checkpoint, not the current bounded implementation.

Portable C++17 implements calculator, input events, RGB565 raster UI and graph sampling. The host executable and ESP-IDF main link the same component sources; Python transports host preview commands and converts RGB PPM to PNG. Browser JavaScript does not evaluate expressions or draw substitute curves. ESP32-P4 remains the application processor. No C6 math offload or complete CAS is implemented.

| Component | Implemented | Hardware qualification boundary |
| --- | --- | --- |
| board | Current row/column/control map, opt-in open-drain scanning, checked GPIO calls, explicit status/configuration | Default build leaves all matrix GPIOs unconfigured; no revision autodetection or LDO4 reprogramming |
| calculator | Bounded recursive-descent token recognition/parser, binary64 backend, variables/ANS, scientific functions, errors | No exact/arbitrary precision/CAS or claimed Prime performance |
| input |49 identities,20ms initial debounce,700ms long press,500/80ms repeat, modifiers, bounded event queue, configurable independent map | Timing and diode VIL/wake must be measured; no LP wake configuration guessed |
| display | RGB565 allocation guards, clipped drawing/text including pi/root glyphs, canonical landscape rendering, abstraction for present/sleep/brightness | Panel backend returns BLOCKED; no fake DSI init/rail sequence/DMA completion |
| ui | Home entry/result/history, angles/settings, key and power diagnostics, real sampled graphs with pan/zoom | Battery/charger readings unavailable, not fake percentage; host frames are simulation |
| power | Validated logical transitions, explicit simulation option, charge activation always blocked | Target non-active transitions denied pending rail shutdown/wake sequence qualification |
| storage | ModeStore interface and fail-closed restriction policy; IDF NVS load/commit/readback adapter | No SD backend, authenticated exit, anti-rollback or trusted recovery mechanism |
| connectivity | Typed radio/system/compute boundaries and permission checks | No hosted transport/server firmware installed or radio-isolation guarantee |
| camera | Mode/position guards | No sensor/rails/XCLK/connector/initialization qualified |

## Graphics decision and memory

Use a small custom renderer for this bring-up milestone. It has no UI dependency downloads, predictable primitive drawing and direct tests. LVGL offers mature widgets, input integration, partial invalidation and fonts, but requires extra integration, configuration and runtime measurements; revisit for richer mathematical typography/accessibility rather than claiming the tiny bitmap font is a final math layout system. Reference: [LVGL display buffers](https://lvgl.io/docs/open/9.5/main-modules/display/setup).

854×480×2=819,840 bytes per RGB565 frame; two independent frames require 1,639,680 bytes before application/driver memory. Current host preview uses one framebuffer and full-frame presentation. Partial rectangles are part of the display interface; hardware DMA, stride/alignment, buffer ownership/cache coherency, fences and tear-free double-buffer swapping are not implemented or tested.32MB nominal PSRAM capacity is not evidence of compatible timing or DMA access. Target RAM rendering is opt-in and handles allocation failure without assuming PSRAM. Canonical landscape is 854×480 — the Focus panel's native landscape size, and the UI logical canvas now matches it 1:1 (no non-integer scaling stretch). Glyphs are a real monospace face (DejaVu Sans Mono pre-rasterised at the UI cell sizes, 4-bit coverage blended in RGB565; see tools/gen_font_atlas.py) instead of hard-edged bitmap blocks. Native panel orientation/scan rotation must still be verified against actual hardware, not guessed from software dimensions.

## Mathematical behavior

Binary64 is deliberately used for this first correctness-oriented backend. P4 has a single-precision FPU; double operations can involve software support. Host timings cannot predict target throughput. References: [P4 TRM](https://documentation.espressif.com/esp32-p4_technical_reference_manual_en.pdf), [IDF floating point notes](https://docs.espressif.com/projects/esp-idf/en/v6.1/esp32p4/api-reference/system/freertos_idf.html). Numeric error, conditioning, overflow/underflow and libm rounding remain relevant. Decimal literals and function names are approximate numeric inputs, not exact symbolic quantities.

Operators:+,-,*,/,^ with parentheses; exponentiation is right-associative, and -2^2=-4. Functions:sin/cos/tan,asin/acos/atan,sqrt,ln,log10 through `log`,exp,abs,floor,ceil. Constants pi/e, x, ANS and26 stored variable slots. Degrees/radians affect trigonometry and inverse results. No implicit multiplication, assignments in expressions, complex values, units or factorial. Expression limit256 bytes, nesting48, history32. Exact key reports the missing backend explicitly. Scientific entry supports e-notation and explicit multiplication; expand the tokenizer contract/tests before adding syntax.

Evaluate muParser/TinyExpr-class lightweight parsers against grammar/licensing/embedded allocation needs; neither solves exact math/CAS. Boost.Multiprecision or MPFR/GMP could supply later precision backends but require code-size, allocator, licensing and target benchmarks. Giac-like CAS integration would be a separate measured project. No third-party math engine is currently vendored, licensed by inference or claimed to be integrated. Repeatable tests define this parser's actual contract.

The [primary-source library shortlist](math-library-review.md) records the alternatives reviewed and the decision to retain the tested small backend for this phase.

Graphing evaluates800 samples by default at the current viewport. Invalid/domain results and large jumps break strokes; off-screen values are not converted to dangerous integer coordinates. This is a numerical discontinuity heuristic, not symbolic limit detection. x²,sin(x),1/x are tested and rendered. Frame timing includes sampling plus raster drawing, excluding PNG conversion/browser/transfer; all recorded timings presently describe the Windows host.

## Key identity and usability

`keymap.json` joins all49 unchanged physical centres/SW/diode identities to the independent software layer. The five navigation positions retain left/up/OK/down/right actions. Home occupies the approved extra top slot. Common functions, parentheses, pi/e, x/ANS, numeric operators, Shift/Alpha, graph/settings, store-A and an explicit exact-backend placeholder are accessible. Function mapping does not change copper or physical placement. Long/repeat events are distinct; only appropriate actions repeat. Optional T9 is deferred. Contact scanning and software editing are separately testable.
