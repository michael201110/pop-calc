# B3U-3000P side-button candidate

Isolated source comparison for **Omron B3U-3000P**, the side-actuated, no-ground-terminal, no-boss version. Nothing here is connected to the production schematic, PCB or Fusion model.

## Manufacturer drawing review

Source: [Omron B3U datasheet, PDF pages 1 and 3](https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3u.pdf).

- Page 1 identifies the `B3U-3000` series as side-actuated; `B3U-3000P` is without ground terminal and without boss.
- Page 1 ratings table gives 1–50 mA, 3–12 VDC and minimum applicable load (reference) 10 µA at 1 VDC. The values span both the top- and side-actuated columns. Side-actuated life is 100,000 operations minimum; contact resistance 100 mΩ max initial, bounce 5 ms max, and IP40/unsealed.
- Page 3's **Terminal Arrangement / Internal Connections (Top View)** shows pin **2 on the left**, pin **1 on the right**. These two pins are the only electrical terminals; the ground terminal/pad 3 belongs to B3U-3100 variants and is absent from B3U-3000P.
- Page 3's **PCB Pad (Top View)** gives a 4.2 ± 0.1 mm outside span, 2.6 ± 0.1 mm inner gap, and 1.7 ± 0.1 mm pad length. At nominal values, the inferred pad width is (4.2 − 2.6) / 2 = 0.8 mm, and pad centres are ±1.7 mm. The isolated candidate uses these nominal inferred dimensions; no board-edge notch is specified.
- The family envelope is 1.2 × 3.0 × 2.5 mm (H × W × D); the side-actuated model drawing additionally shows a 3.2 mm actuator-side dimension and the 1.95 mm profile datum. Confirm the housing's actuator fit with a sample before changing mechanical geometry.

## Pin-number comparison with stock KiCad

The [official KiCad stock footprint source](https://raw.githubusercontent.com/KiCad/Buttons_Switches_SMD.pretty/master/SW_SPST_B3U-3000P.kicad_mod) uses two 0.9 × 1.7 mm lands at x = −1.7 and +1.7 mm, but numbers the left land 1 and right land 2. The 0.9 mm width reaches the drawing's tolerance limits (4.3 mm outside, 2.5 mm inside), while 0.8 mm is the nominal width derived from the stated nominal dimensions. Omron's top-view diagram numbers the left land 2 and right land 1. Because this is a two-pin non-polarized SPST, the stock footprint is electrically equivalent at the circuit level; this local candidate keeps the manufacturer's pin numbering for an unambiguous drawing-to-footprint cross-check.

The isolated [`SW_SPST_B3U-3000P.kicad_mod`](libraries/Omron_B3U.pretty/SW_SPST_B3U-3000P.kicad_mod) therefore assigns pad 2 at x = −1.7 mm and pad 1 at x = +1.7 mm, each 0.8 × 1.7 mm. The file was loaded and reserialized by KiCad 10.0.5 and its pad numbers and geometry were checked against the datasheet-derived nominal. It is a proposal artifact and has not been adopted in any shared or production library.

## Mechanical delta

The current prototype's EVPAT-based button/actuator datum cannot be carried over. B3U has a 1.2 mm body height and a different 1.95 mm actuator-side reference. The two-pad top-mount pattern needs no PCB-edge notch. The enclosure opening and actuator reach need a fresh check against this exact package before any future PCB/Fusion edit. Omron's cited datasheet does not give a hand-solder profile; the small package calls for fine-tip or hot-air work with magnification. This task makes no geometry edits.
