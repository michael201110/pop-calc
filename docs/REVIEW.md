# Rev2 Direct Economic assembly | 14 December 2026

Current [KiCad project](../hardware/popcalc.kicad_pro). Use the [sourcing list](assembly-sourcing-review.csv) and [grouped parts](parts-review.csv) for review. Physical qualification remains outstanding. Earlier quotes predate these changes.

36 original Extended types to 29 with seven provisional substitutions to 27 with two connector deletions. 30 Basic types and 235 automatic front placements. U1 remains manual. The 14 December CDFER snapshot and JLC Economic rate of $3.07 imply $82.89 gross feeder charges, $27.63 below the original and $6.14 below the 29-type version. Excludes fixture, parts, allocations, discounts and live classification.

J3 and J4 retain the original contact centres without anchor pads, paste or placement. Use a keyed spring fixture, verify contact resistance and clearance before powered use. J3 pins 1 and 2 are BENCH_3V3 and GND. Keep JP3 source selection. J4 pins 1 through 3 are C6 UART RX, TX and ground. No cable sockets at these positions. Check fixture polarity, alignment and retention. Existing socket instructions in inherited documents do not apply.

All 723 pin assignments match the 29-type netlist. Native DRC, opens, parity and ERC zero. Four layers, front only, through vias. See [verification](economic-check.json) and [substitution review](all-36.csv). No fabrication exports.

Switch screen at fixed centres, rotations 0 and 90 degrees. Other in [switch geometry review](switch-nets.csv) excludes known own-net tracks. Other pad bounding boxes are labelled by reference and can overestimate interference. C720477 flagged 21 and 32 positions, C318884 flagged 52 and 33. These are possible obstacles, not DRC errors. Even clear positions need new routing and plunger adjustments for 2.0 or 1.5 mm bodies versus 0.65 mm. No switch edits.

https://jlcpcb.com/help/article/pcb-assembly-price
https://github.com/CDFER/jlcpcb-parts-database/tree/9d85d96020e94517a9f7af5608818c00e68aa868/scraped

## Inherited qualification requirements

- D50 C2297 KT-0805G green LED. Provisional custom 0805 footprint. Moved centre 0.27 mm toward the top, moved R11 to (93.6,25.2925) and relocated EXAM silk. Retained 330 ohms. With ideal 3.3 V drive and 2.6–3.1 V forward drop the arithmetic gives 0.61–2.12 mA. Brightness is specified at 5 mA, so require actual visibility testing. Confirm LED land, polarity, pick angle and height with supplier. The saved Fusion mesh places the old emitter under the centre of a 1.75 mm wide guide. Assuming unchanged alignment, the new centre lies inside its nominal radius with 0.605 mm radial margin. That does not prove optical performance or clearance. Guide bottom Z 2.35 mm vs original LED base 1.014 mm leaves 1.336 mm nominal height budget before solder and tolerances. No Fusion change.
- C59 C29823 FH 1206B475K500NT 4.7 uF 50 V X7R replaces 1 uF 100 V. TI TPS61169 recommends 1–4.7 uF ceramics and specifies up to 39 V switch OVP threshold. 50 V is less derating than before and OVP is not a transient ceiling. Obtain DC bias and ripple data at 24.6 V, check height, open-load overshoot, startup and loop response before accepting. Retain original if unproven. Prior model used 1 uF.
- C3 to C19666 (NRND). Samsung typical 2.35 uF at 5 V. Check charger surge and input bypass. C58/C100/C101 to existing C96446, 10 uF instead of 4.7. Estimated 5.30/7.01/8.71 uF at 4.4/3/1.8 V. Check rail rise, inrush, display sequencing and discharge. Confirm actual installed heights. C96446 has 20% nominal tolerance.
- C10/C11 to existing C15850. Pair ~11.17 uF at 4.4 V. Check U4 startup, input droop, ripple and placement with C9.
- C106248 group to C15849 (12). Typical 0.816 uF at 3.3 V. Check C8 reset, C55 enable, local rail decoupling and stability. All changed MLCCs are X5R. Estimates from Samsung 25 C bias curves, not guaranteed minima. No hardware measurement or new transient simulation.
- Q1 to C15127. Check G/S/D orientation, ADC settling, idle leakage at temperature and Q3 clamp. See AO3401A data sheet.
- R94 10 ohm C22859 plus R101 2 ohm C22977. The sole changed original pin is R94.2. Both must be fitted. At 188/204/220 mV sense and 1% resistor extremes, 15.51/17.00/18.52 mA at full duty. Original nominal 18.05 mA. Verify panel brightness. One dedicated ground via removed, using nearby C50 ground via. Inspect shared return noise. C50 reference moved to F.Fab. No centres moved in the first five changes. Verify R101 enclosure clearance.
