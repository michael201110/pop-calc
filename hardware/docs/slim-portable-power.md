# Portable power gate for the 14.52 mm case

Build the first unit with the current-limited bench supply. The cell request below is for a mechanically compatible finished pack. Keep JP1 open until the exact pack, independent temperature cutoff and assembled charger have passed qualification.

## Pack specification for a manufacturer quote

- Format is protected 1S LiPo, 4.2 V charge system, sized to the enclosure's nominal 63.5 × 81.0 × 2.8 mm body. Ask for finished dimensions with wraps, protection circuit and wire protrusions. At nominal plan size the enclosure has 1.0 mm extra depth for delivered variation and expansion, plus 0.10 mm separate CAD clearance to the rear wall. Compare the supplier's documented worst-case expanded envelope with the 3.8 mm packaging budget and require its assembly clearance and insulation provisions. The enclosure must never compress the pouch.
- Require a pack rated for at least 3 A continuous discharge, with guaranteed protection and thermal limits. Ask for supported peak current and duration. Verify measured system load, path voltage drop, connector heating and the main fuse's current rating with the intended operating modes.
- Specify a supplier-terminated three-wire harness to mate with the thin PCB's 1.30 mm JST ADH J2, using the pin map and accepted 26 AWG contact in the [battery harness requirements](battery-selection.md). J2 is on the front. Route the three insulated leads over the left PCB edge through the modeled gap to the rear bay. Confirm the supplier's wire bend and strain-relief requirements on the actual harness. [CAD harness check](../validation/single-sided-20261129/fit-battery-harness.json) Request protected pack documents, an integrated thermistor and a guaranteed resistance versus temperature curve. Insist on a finished-pack drawing and an exact order code before evaluating samples.
- The standard LP286380 is a geometry reference. Its specified continuous current is 2 A. Request a manufacturer-qualified higher-discharge part or choose the final cell first and increase the case depth to fit it. [Manufacturer drawing](https://www.lipolbattery.com/LiPo-Battery-Datahseet/LiPo_Battery_LP286380_3.7V_2000mAh.pdf)

## Charge release evidence

Derive the independent charge-enable temperature thresholds from the exact pack drawing and tolerance. The BQ24074 CE input inhibits charging when high. Qualify any new supervisor for sensor disconnected, sensor short, startup, brownout and loss of its supply. The existing TS window needs independent verification against the exact cell. Log separate power-path and battery-emulator tests before a supervised cell test. Use the [existing power qualification procedure](power-qualification.md) and the [charger datasheet](https://www.ti.com/lit/ds/symlink/bq24074.pdf).
