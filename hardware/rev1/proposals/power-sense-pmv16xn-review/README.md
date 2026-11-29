# Battery-sense MOSFET candidate review — PMV16XN

**Review only. Not approved or adopted into the production design.** This directory contains an isolated copy of the KiCad project hierarchy. Only Q2 and Q3 in `schematics/power.kicad_sch` have different component fields; the production schematic, BOM, PCB, and Fusion artifacts are untouched. Its project symbol and footprint tables resolve the canonical hardware libraries by a relative path outside this proposal.

## Proposed exact orderable device

| Ref | Manufacturer | Orderable part number | 12NC | Package / pin map | Review status |
|---|---|---|---|---|---|
| Q2, Q3 | Nexperia | PMV16XNR | 934068844215 | SOT23 (TO-236AB), pin 1 G, 2 S, 3 D | Candidate only |

Nexperia lists PMV16XN as **Production**. Its chemical-content/product data identifies PMV16XNR / 934068844215 in SOT23. Datasheet pinout is G1/S2/D3, matching the present generic 2N7002 symbol and footprint.

## What the datasheet supports

The PMV16XN datasheet specifies maximum RDS(on) at Tj=25°C of 33mΩ at VGS=1.8V, ID=2.1A, and 24mΩ at VGS=2.5V, ID=6.0A. It also gives a 29mΩ maximum at VGS=4.5V, ID=6.8A, Tj=150°C. These are documented conditions, not guarantees at every actual drive, current, or temperature.

The production topology drives Q2 from +3V3 with source at GND. With Q2 off, R39 pulls MON_GATE/Q3 gate toward PACK_P; the current assumed pack range 2.85–4.2V therefore gives Q3 nominal VGS≈2.85–4.2V. In steady state, these nominal drives lie below the PMV16XN’s ±12V absolute VGS limit: Q2 +3.3V; Q3 +2.85…+4.2V. The static margins are 8.7V for Q2 at nominal 3.3V and at least 7.8V for Q3 at the assumed 4.2V maximum.

This is enough to support a prototype review candidate, not a guarantee of low resistance at hot temperature or a specified transition time. The datasheet’s temperature-normalized RDS curve is typical. Ciss is 1240pF typical; gate charge is 20.2nC maximum only at its specified 4.5V/7.3A/10V test conditions. Datasheet switching delays are typical at 4.5V/7.3A, not maximum bounds for this 100kΩ pull-up and low-current clamp.

The original 2N7002 table gives Ciss up to 50pF at VDS=10V and has no total gate-charge specification; PMV16XN gives 1240pF typical and 20.2nC maximum, each under its own stated conditions. Their tabulated switching times also use different, high-current test circuits and drives (2N7002 at VGS=10V/VDS=50V; PMV16XN at VGS=4.5V/ID=7.3A/VDS=10V). The replacement therefore changes gate loading and may change Q2/Q3 edge timing materially, especially for Q3’s gate, which is pulled up through R39. Datasheet timing values do not bound this power-off clamp sequence; no hard power-off performance guarantee is made.

## KiCad validation

KiCad CLI 10.0.5 loaded the isolated project root and exported both the production root and review root netlists. The comparison covers all 48 components on the Power sheet and all 31 of its nets: the pin-to-net partition is identical. The only changed exported fields are Q2/Q3 value, MPN and datasheet URL. Q2 remains pin 1→+3V3, pin 2→GND, pin 3→MON_GATE; Q3 remains pin 1→MON_GATE, pin 2→GND, pin 3→MON_CLAMP. The netlist uses the N-channel G/S/D symbol (pin 1 gate, 2 source, 3 drain); the loaded SOT-23 footprint has pads 1, 2 and 3, matching Nexperia’s G1/S2/D3 pin map.

The corrected expanded ERC was run on an isolated copy of this candidate project using KiCad CLI 10.0.5. Its project copy explicitly changes `footprint_filter`, `single_global_label`, `four_way_junction`, and `simulation_model_issue` from `ignore` to `warning`, following `hardware/tools/verify_schematic_layout_inputs.py`; the normal ERC report includes `error` and `warning`, with no ignored checks. It reports 133 warnings and zero errors: all are `isolated_pin_label` (“Label connected to only one pin”) warnings in the root sheet. None of the four newly enabled categories produced a violation. The full expanded report and project copy are at `D:\popcalc-offload\pmv16xn-expanded-review\candidate-erc-expanded.json` and `D:\popcalc-offload\pmv16xn-expanded-review\power-sense-pmv16xn-review.kicad_pro`. This count is not a physical or functional power-off validation.

Machine-readable connectivity evidence: `netlist-comparison.json`, `baseline-production.xml`, and `candidate-review.xml`. The fresh native candidate export from the expanded project is `D:\popcalc-offload\pmv16xn-expanded-review\candidate-native.xml`; its full root pin-to-net membership matches the production export exactly. The default candidate ERC report is `candidate-erc-default.json` in this directory. The corrected expanded ERC report is on D: at the path above.

## Required before closure

- Check rail startup/shutdown and pack insertion/removal waveforms, including Q2/Q3 VGS transients against ±12V with measured or bounded overshoot.
- Measure clamp current and ADC-node decay across pack voltage and temperature, starting from the approximately 2.1V / 100nF / 100Ω condition (about 21mA initially); include Q3 turn-on delay through R39 and actual gate/drain capacitance.
- Verify hot/off-state leakage and ADC injection against the MCU’s permissible unpowered-pin voltage. R5 remains the passive discharge path and does not by itself establish safe rail collapse.
- Confirm the intended PMV16XNR procurement channel and approval before any production BOM update.

## Manufacturer sources

- [PMV16XN product page](https://www.nexperia.com/product/PMV16XN) — current status: Production.
- [PMV16XN datasheet](https://assets.nexperia.com/documents/data-sheet/PMV16XN.pdf) — Rev. 1, 11 November 2014.
- [PMV16XN chemical-content page](https://www.nexperia.com/chemical-content/PMV16XN.html) — identifies OPN PMV16XNR, 12NC 934068844215, SOT23.
