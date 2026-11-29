# HOTHMI 7C20 V3-1 backlight driver proposal

**Isolated engineering proposal; production remains untouched and the panel must not be powered from this proposal yet.** The editable native KiCad review sheet is `hothmi-7c20-backlight-review.kicad_sch`. It is built around the exact touchscreen engineering target, `TFT-H035B22WVIST7C20 V3-1`, and uses a current TI boost LED driver that operates below the project's 3.0 V logic-panel supply minimum. `circuit.svg` is a quick-view diagram, while `pin-net.csv` is checked against the native KiCad netlist.

## Panel data and set point

The HOTHMI series drawing identifies the 7C20 V3-1, touch version, as `Vf = 12.0 ± 1.0 V, If = 80 mA` at the 700 ±100 cd/m² condition. The drawing also lists 55 mA at its 500 ±100 cd/m² condition. The family LED table (PDF physical p.16) labels 80 mA as typical and does not specify a maximum current. The design therefore treats 80 mA as the documented operating condition, not as an absolute safety limit.

Use `RSET = 2.80 Ω, 1%`. TI's TPS61169 Rev B feedback reference is 188–220 mV (at T ≥25 °C), so the programmed current screen is:

| Corner | Calculation | Current |
|---|---:|---:|
| Low | 0.188 V / (2.80 Ω × 1.01) | 66.48 mA |
| Nominal | 0.204 V / 2.80 Ω | 72.86 mA |
| High | 0.220 V / (2.80 Ω × 0.99) | 79.37 mA |

These TPS61169 VREF limits are specified for TA ≥25 °C; the 79.37 mA high result is therefore bounded only under that datasheet condition, not over the whole operating temperature range. The sense resistor's maximum calculated dissipation is 17.46 mW; a 0.125 W rated 0603 part has ample dissipation margin. The high corner is below HOTHMI's published 80 mA operating condition, but HOTHMI does not state that 80 mA is a maximum. Current and brightness still require a delivered-panel confirmation and bench characterization.

## Circuit connection contract

| Part pin | Connect to | Function |
|---|---|---|
| U1 TPS61169 pin 1 SW | L1 and D1 anode (`BL_SW`) | Boost switching node |
| U1 pin 2 GND | `GND` | Power return |
| U1 pin 3 FB | J701 pin 19 (`BL_LED_K`) and RSET top | LED current sense |
| U1 pin 4 CTRL | `LCD_BL_PWM`; 100 kΩ pulldown to GND | Enable/PWM dimming; low by default |
| U1 pin 5 VIN | `SYS_RAW` and C_IN | 2.85–4.4 V planning range |
| L1 | `SYS_RAW` to `BL_SW` | 10 µH boost inductor |
| D1 cathode | `BL_LED_A` / J701 pin 20 | 60 V Schottky reverse rating exceeds the driver's 39 V maximum OVP threshold; this does not protect the IC SW pin from overshoot |
| C_IN | `SYS_RAW` to GND | Local input bypass, 4.7 µF nominal |
| C_OUT | `BL_LED_A` to GND | 1 µF, 100 V output capacitor |
| RSET | FB / LED cathode sense to GND | Sets LED string current |

The FPC mapping `J701.19 = LEDK`, `J701.20 = LEDA` is from the HOTHMI drawing (physical p.10). Keep the driver's high-current loop compact: C_IN at VIN/GND, L1 next to SW, D1 and C_OUT at the boost node, and the FB/RSET sense return routed directly to U1 GND.

The driver's recommended VIN range is 2.7–5.5 V; the project's 2.85–4.4 V planning range is inside it, with only 150 mV above the specified minimum at its low end. The range is an unverified system assumption, not a guaranteed bound at U701 after charger, fuse, wiring, and load transients. TPS61169 also provides internal compensation and PWM control. The selected 10 µH LPS4018 value is in TI's 4.7–10 µH recommendation. C_IN and C_OUT meet TI's nominal capacitance/rating recommendations; verify effective capacitance and actual control-loop behavior on the assembled layout.

With CTRL low, TI specifies that switching stops after 2.5 ms, but also documents a DC path from VIN through the inductor and Schottky to the LEDs. The panel drawing's LED string Vf is 11–13 V at its stated test condition, above the proposed 4.4 V maximum SYS_RAW, so the listed condition does not predict forward illumination while off. This is not galvanic isolation: verify off-state current and partial-power/hot-plug behavior with the delivered panel and system rails.

### Inductor/diode current screen

TI specifies TPS61169 switch-current limit as 1.2 A minimum / 1.8 A typical / 2.4 A maximum; the startup-limit table lists 0.72 A for TA ≤85 °C without a min/max qualifier. Its recommended LPS4018-103 part has 1.3 A at 30% inductance drop and 0.90 A RMS at 20 °C temperature rise (the RMS figure is guidance, not an absolute rating). For a planning screen, use VIN=2.85 V, VLED=13 V, VREF=0.22 V, RSET current=79.37 mA, 80% assumed efficiency, L=8 µH (10 µH −20%), and fSW=0.75 MHz minimum. This gives IL(avg)≈0.453 A and ΔIL(pp)≈0.373 A by TI's boost-ripple equation, hence IL(peak)≈0.640 A. This is below the listed 0.72 A startup value and the 1.3 A 30%-drop point under these assumptions; it is not a worst-case guarantee. TI's method calls for minimum VIN, maximum VOUT and maximum load, and actual efficiency/inductance behavior must be bounded. The inductor's 0.90 A RMS rating is thermal guidance at its stated condition. The circuit's normal output current is <80 mA; fault/startup pulse behavior remains to be checked.

## Candidate BOM and sourcing snapshot

Exact MPNs and one-unit distributor availability were checked 26 October 2026. Stock is volatile; links point to the product pages. See `bom.csv` for a machine-readable list.

| Ref | Candidate MPN | Notes |
|---|---|---|
| U1 | `TPS61169DCKR` | TI, active; DigiKey showed 2,019 in stock. SC-70-5, 2.7–5.5 V, 38 V LED boost, 204 mV nominal FB, PWM, internal compensation and open-LED protection. |
| L1 | `LPS4018-103MRC` | Coilcraft, 10 µH ±20%; manufacturer page offered direct purchase and showed ready-to-ship. TI's recommended 10 µH family/size. Datasheet states 1.3 A at 30% inductance drop and 0.90 A RMS at 20 °C rise; RMS figure is thermal guidance, not a hard current limit. |
| D1 | `RBR3MM60BTFTR` | ROHM Schottky, 60 V reverse rating, 3 A average rectified current, 30 A one-cycle surge; DigiKey showed 6,237 in stock and Newark 1,295. Its reverse-voltage rating exceeds the TPS61169's 39 V maximum OVP threshold, but this gives no SW-pin transient protection. The 3 A average rating is not a repetitive peak-current rating; TI requires diode average and peak ratings to exceed average output and peak inductor current. Confirm the diode's repetitive pulse/thermal capability against measured waveforms before release. |
| C_IN | `GMC10X7R475K10NT` | Cal-Chip, 4.7 µF, 10 V, X7R, 0603; DigiKey showed 421,881 in stock. Confirm effective capacitance at 4.4 V bias. |
| C_OUT | `MAASH31LSB7105KTCA01` | Taiyo Yuden, 1 µF, 100 V, X7R, 1206; DigiKey showed 3,245 in stock. The 100 V rating leaves voltage headroom above 39 V OVP; verify effective capacitance at the actual operating voltage. |
| RSET | `CRCW06032R80FKEA` | Vishay Dale, 2.80 Ω, 1%, 0.125 W, 0603; DigiKey showed 8,445 in stock. |
| R_PD | `RC0603FR-07100KL` | Yageo, 100 kΩ, 1%, 0603, pulls CTRL low during host reset/off. |

## Open qualification items

- Request HOTHMI confirmation that the 80 mA drawing value is permitted as a continuous operating point for the delivered V3-1 touch revision; the public table has no maximum-current entry.
- Confirm the seller will supply V3-1 and the exact mating flex contact side, then verify connector contact orientation and physical fit.
- Guarantee and measure `SYS_RAW` at U701 within 2.85–4.4 V under all battery/load states, including source, connector and transient drops; 2.85 V leaves only 150 mV to the IC's 2.7 V minimum.
- Capture LED current, LEDA voltage, SW peak voltage, input ripple, startup, CTRL-off current/decay, panel-open and panel-short behavior across min/max rail and temperature. The maximum OVP threshold is 39 V while SW absolute maximum is 40 V; OVP is not a clamp with a documented 1 V overshoot allowance. The IC's 2.4 A maximum switch-limit corner, inductor saturation, and diode repetitive peak/thermal capability must be reconciled; diode 30 A IFSM is a one-cycle surge rating.
- The 188–220 mV feedback bounds apply only at TA ≥25 °C. Measure low-temperature LED current and brightness or obtain TI limits before claiming the 79.37 mA upper current bound applies over the product temperature range.
- CTRL low stops switching after 2.5 ms, but TI documents a DC path through the inductor and Schottky to the LED string. Verify off-state leakage, partial-power and connector hot-plug states before tying this path to a powered host.
- Complete native placement/routing, thermal inspection, ERC/DRC, exact delivered-panel qualification and system brightness evaluation before production promotion.

## Primary references

- HOTHMI manufacturer family datasheet, local source `hardware/datasheets/hothmi-st7701s.pdf`, SHA-256 `36dc72bba3bc11280e9253a3383940a7a810640202af85eb61f84d1b36d19b5a`; 7C20 V3-1 drawing p.7, connector pin description p.10, LED specification p.16: [manufacturer PDF](https://www.hothmi.com/wp-content/uploads/2026/06/hothmi-3.5-inch-sunlight-readable-tft-mipi-st7701s.pdf).
- TI TPS61169 datasheet Rev B, SNVSA40B, June 2024: [datasheet](https://www.ti.com/lit/ds/symlink/tps61169.pdf), [product/order details](https://www.ti.com/product/TPS61169).
- Current distributor product pages: [TI TPS61169DCKR](https://www.digikey.com/en/products/detail/texas-instruments/TPS61169DCKR/5048578), [Vishay sense resistor](https://www.digikey.com/en/products/detail/vishay-dale/CRCW06032R80FKEA/1961586), [ROHM Schottky](https://www.digikey.com/en/products/detail/rohm-semiconductor/RBR3MM60BTFTR/9748148), [Cal-Chip input capacitor](https://www.digikey.com/en/products/detail/cal-chip-electronics-inc/GMC10X7R475K10NT/24343641), [Taiyo Yuden output capacitor](https://www.digikey.com/en/products/detail/taiyo-yuden/MAASH31LSB7105KTCA01/25187300), [Coilcraft inductor](https://www.coilcraft.com/en-us/products/power/shielded-inductors/ferrite-drum/lps/lps4018/lps4018-103/).

No production schematic, PCB, BOM, or charging configuration was changed. This review is electrically actionable as a circuit candidate, not a release or proof of the display's operation.

## Native reproduction and verification

Run `python hardware/tools/phase27_hothmi7c20_backlight_review.py` from the repository root to regenerate the isolated schematic and evidence in `evidence/`. KiCad 10.0.5 exported the actual netlist, schematic SVG and ERC reports. The native netlist matched all 19 terminal-to-net assertions, including J701 pin 19 LEDK and pin 20 LEDA; all other 18 modeled panel pins are explicit no-connects. The seven candidate MPN/footprint pairs passed their native netlist checks. Default ERC and expanded ERC each report 0 violations. Netlist, reports, command receipts and result summary are retained under `evidence/`. No PCB or production schematic was opened for writing by the generator.
