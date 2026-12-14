# Rev2 Direct prototype

J3 and J4 now take spring probes. Review the [component changes and fixture requirements](REVIEW.md) and [prior audit](production-readiness-audit-20261214.md) before ordering.

This is the sole active mainboard (Rev2 Direct, 14 December 2026). It passes local native design checks; it is not a physically qualified assembly or an automatically generated order release.

- [Main PCB and schematic](../hardware/popcalc.kicad_pro): four copper layers, 258 front footprints including three fiducials, 717 standard through vias. J60 is a stencil-free, unpopulated solder-tail footprint. MP1 and MP2 are hand-soldered motor wire lands. Their solder joints must not carry cable pull.
- Editable calculator: **pop!calc V7 - Complete Parametric Calculator**, in Autodesk Fusion's Admin Project. Cloud version 29 is the working mechanical design, not an as-built release or certified model of the final harness.
- [Firmware and native tests](../firmware/README.md): use the profile for the measured ESP32-P4 silicon. Native tests prove software behavior on a computer, not the LCD, keypad or camera wiring.
- [Portable build and fit plan](portable-build.md) and [assembly sourcing](assembly-sourcing-review.csv) and [supplier/prototype procurement](prototype-procurement.md): exact-part review, battery constraints, dynamic flex, and home-print fit checks.

## Local verification

The current PCB passed native KiCad DRC with schematic parity and native ERC: **0 violations, 0 unconnected, 0 parity mismatches, 0 ERC findings**. Previously ignored design rules are enabled. No via drill intersects a solderable pad. The [startup revision](startup-revision-20261212.md) has 5,371 routed track segments and 718 vias. It adds U17, a 2.93 V reset supervisor, moves C3 next to the charger, moves C50/C63 next to their loads, changes R33/R34 to the 100 kΩ/33 kΩ Basic pair (originally 91 kΩ/30 kΩ) and straps the charger into its 366–483 mA ILIM mode (R37/R1); MIPI, USB data and RF routing are unchanged. The R33 change lowers the regulator's falling threshold, so pack protection and battery cutoff still need physical qualification.

The [first-try audit](first-try-audit-20261212.md) records the claims checked against primary datasheets (including the non-inverting U16 reset buffer, D51 orientation, Focus timings, and the GPIO39–48/VO4 margins) and the measurement-only gates that remain. All six routed MIPI pairs are within 0.254 mm intra-pair skew, and the camera/display average lane spreads are 0.269/0.681 mm against the 0.762 mm project limit. The local motor reroute substantially reduces a nearby display reference interruption. This is geometry evidence, not impedance measurement; the actual pressed stack, transitions and reference interruptions still require CAM/first-article review. Run `python hardware/tools/check_prototype.py --help` for the reproducible native source check.

The [current Economic revision](REVIEW.md) uses 235 machine placements and one hand-fitted processor module. All 235 machine placements have JLC codes. J1 uses the stocked C3025063 variant. SW53 uses Nidec CL-SB-22B-12T (C2921665). U17 is the TLV803EA29DBZR supervisor (C1852114, SOT-23-3), R33 is 100 kΩ (C25803, paired with R34 33k), R37 is the 220 kΩ ILIM strap (C22961) and R1 is the 3.6 kΩ ILIM resistor (C22980).

The [13.92 mm sleeve and matching cap checks](depth-review-20261212.md) cover Fusion version 29. Use its sleeve and both caps together with four M1.6 × 6 mm T5 screws.

## Camera interconnect

Keep the Waveshare 20869 camera module and its original tongue on the moving carriage. Plug the separate rolling extension into the carriage coupler; solder and independently restrain its other end at the unpopulated J60 footprint. On Rev2 the 1.00 mm-pitch pad row is at KiCad Y69.40 mm: pin 1 is at X114.60 mm, pin 15 at X100.60 mm. Pin 11 must be high (power-enable active-high / reset released under either published interpretation); tie pin 12 high at the flex tail — it is a status-LED enable on compatible modules and a sensor-clock enable on some references, and high is safe under both. Do not use the old flexible-board artwork or infer the moving contact order from the fixed pads. Verify both contact faces and continuity on real mating parts.

Cloud V29 retains the moving coupler holder, fixed solder-tail bridge, native rolling envelope, raised guide bores and short direct MP1/MP2 motor leads introduced in V24. All 17 positions over 0–8 mm passed the native rigid-body sweep and the conservative rolling-flex/carrier/restraint screen. Actual printed guides, flexible cable supplier qualification, real mating and live full-stroke motion still require physical tests. See the portable build follow-up.

## Before authorizing a motherboard first article

1. Confirm the fabricator's actual case-compatible four-layer stack, 90 Ω USB and 100 Ω camera/display impedance process, and USB-C plated-slot process. Review reference-path and USB orientation geometry with CAM.
2. Confirm exact assembly availability, alternate qualifications and placement preview. Compare delivered costs including tax, shipping and minimum quantities against the £300 target. The battery and custom flex can be qualified separately from a stationary, current-limited mainboard first article.
3. Measure USB-only boot input current and the EN2 strap level on the first article. The R37/R1 strap holds the BQ24074 in its 366–483 mA ILIM mode from +3V3 rise (before reset release) instead of the 100 mA USB100 default, but that fixed ≤500 mA draw still needs hardware confirmation — keep the documented bench-power path for first flash.
4. Refresh the Fusion envelopes for C3, C50, C63 and U17, then repeat the populated insertion sweep before printing the final sleeve. Fusion v29 still shows the original layout in those areas.
5. Generate and inspect revision-matched Gerbers, drills, BOM and front placement inputs only when the pre-order gates are closed. No fabrication package is generated by the checker.

## On the first physical prototype

Start with a current-limited bench supply, JP1 physically open and no battery. Prove the display, matrix, USB and a stationary camera individually. Verify the 49 keys, the visible exam indicator, the two Hall states, motor direction/current/obstruction protection and real flex contact order. Then hand-cycle and electrically test the full 8 mm assembly, qualify the protected battery/NTC harness and charging, and verify actual enclosure fit. Bridge JP1 only after pack qualification, to enable charging for portable use (JP1 open = charge-disabled by default on the BQ24074 ~CE pin). A CAD or firmware build pass cannot substitute for these measurements.

Publish only revision-matched, verified outputs together once there is a release. Do not check loose Gerbers, previews, machine settings, validation logs or old board files into the active tree.

