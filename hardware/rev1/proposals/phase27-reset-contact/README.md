# P4 reset contact — isolated correction proposal

`reset-contact-review.kicad_sch` is an editable nativeKiCad proposal. It is not part of the production hierarchy. ExistingR8/C8 retain their role; proposedR9501=330Ω±1% sits **between moduleEN/C8 andSW50**, limiting the capacitor-discharge path. It is not a resistor in series with the module supply. No production part/footprint adoption or PCB change.

Reproduce with `python hardware/tools/phase27_reset_review.py`; supporting analytic tests: `python hardware/tools/phase27_service_switch_review_test.py`. ActualKiCad10.0.5 ERC0errors/0warnings; exported pin/net assertions verify C8 remains onEN, switch andC8 are no longer the same discharge node, and both return toGND. The nonphysical module-boundary connector is intentionally omitted from the PCB netlist. Project uses productionERC settings without exclusions; local footprint table resolves the existingpopcalc library without copying/modifying it.

Evidence: `D:/popcalc-offload/phase27-service-switches/reset-review/` has native netlist,ERC,SVG,visually inspected PNG,commands and source-bound result. Initial missinglocal-library warning and failed assertions were retained underfirst-attempt; fixed table resolution, nonphysical-netlist expectation and explicitlocal `/GND` name before final successful run. No violation suppressed.

## Manufacturer evidence and conditions

- [WaveshareV1.1 drawing](https://files.waveshare.com/wiki/ESP32-P4-Module/ESP32-P4-Module-datasheet.pdf), sourcePDFhash`f636c5ed01376a41c1a73712a84f1b1e127770c73327f60509fc3a7be8126b56`, was rendered and traced visually. R46=10k pullsP4GPIO35/BOOT high; it is not onESP_EN. Thus the carrierR9=10k is in parallel with that drawing'sR46, giving approximately0.66mA at nominal3.3V before other loads. C6_IO9 goes directly toU12GPIO9; no module-board pull-up shown. Drawing identity is not proof of the purchased module revision.
- [P4 datasheet](https://documentation.espressif.com/esp32-p4_datasheet_en.html) v0.7 §2.6.3/Table2-14 requires1000µs belowVIL_nRST;50µs is rail stabilization, not reset-low duration. Table5-4 definesVIL_nRST=0.25×VDD_BAT under the table's stated conditions. Locallegacy file namedrev1.3 actually containsv1.2/EOL; its corresponding timing is also1000µs. Actualsilicon/profile remains to identify.
- [C6 datasheet](https://documentation.espressif.com/esp32-c6_datasheet_en.html) documentsGPIO9 weak pull-up at reset.45kΩ is typical, not a guaranteed resistance/current bound. R10 is onC6GPIO8/BOOT_EN, notGPIO9. Do not credit it asSW52's load.
- [Panasonic switch](https://industry.panasonic.com/global/en/products/control/switch/light-touch/number/evp0afb65) rating is resistive. No manufacturer capacitive/pulse approval is inferred.

At an explicitly assumed3.6V and330Ω−1%, ideal initial current≤11.0193mA and resistor initial dissipation39.6694mW. WithR8=9.9kΩ,R9501=333.3Ω,C8nominal1µF, finalEN≈0.11725V; reaching a conservative0.625V study threshold takes≈0.62090ms, then1000µs reset-low is still required. The0.625V study corresponds to0.25×2.5V, not a standalone measured comparator threshold. These are conditional linearRC calculations, not a1.62ms guaranteed valid button press. C8 tolerance/bias, module loading, bounce, supply ramps, temperature, wiring and physical timing remain unqualified.

Before integration: establish exactR9501/C8 parts, check pulse/assembly ratings, confirm module/power-state/reset timing and service access, and validate the contact waveform on identified hardware. Keep charging inhibited. Production remains DESIGN IN PROGRESS.
