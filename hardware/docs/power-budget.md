> Phase 6 qualification supersedes earlier certainty: see [power qualification](power-qualification.md), [battery selection](battery-selection.md) and reproducible sensitivity calculations (archive reference `../validation/phase6/power-sensitivity.json`). The0.547A active/1.753A peak estimates and assumed80–90% efficiency are planning inputs. Charging remains disabled. Exact8N20 LED reference is12±1V/80mA, not the touch-variant55mA point. GPIO39–48 default1.8V domain must be configured/verified independently.

> Phase 4 display reset: minimum 3.5 inches, HD preferred, touch optional, flexible enclosure. Older compact-display targets in this historical circuit analysis are superseded by [display selection](display-selection.md) and [mechanical constraints](mechanical-constraints.md). Existing circuitry/allocation remains unchanged.

# Battery power design and preliminary budget - Phase 2

## 26 October 2026: do not use the historical totals as the current parts budget

microSD has been removed, external SPI NOR has been added, SC0023 now replaces the undocumented camera head in the assembly BOM, and a fast DC motor is being evaluated. The old table below includes an SD allowance and **no motor**. Its totals are historical planning scenarios, not a verified Rev1 load budget or a battery acceptance test.

For the Pololu #2357 candidate at 6 V, the source-based linear motor model estimates about 137 mA at the 1-second/12-mm target and 225 mA at 1.5 seconds; actual screw/guide losses and startup remain unmeasured. At an assumed 2.85-V battery and 80% combined driver/converter efficiency, those motor-only inputs are approximately 0.36 A and 0.59 A. The catalog 400-mA stall point would imply about 1.05 A from that same assumed battery condition. These are sensitivity calculations, not selected converter ratings, allowed stall operation or measured waveforms.

**Motor-life concern:** Pololu generally recommends operating brushed DC motors at 25% or less of stall current; for the quoted 400 mA stall point that is 100 mA. The illustrative 137 mA and 225 mA figures exceed this general recommendation. The model assumes constant speed and a straight line between nominal motor endpoints; it does not establish actual loaded current or say that these currents are safe for the brief camera duty cycle. The proposed DRV8833 current limit is also above 100 mA and is not motor thermal protection. Measure current, travel time, repeated-cycle heating and life on a safe fixture, and assess an alternative motor or mechanical drive if the recommendation cannot be met. Do not extend the travel target to four seconds to conceal the issue. Source: https://www.pololu.com/product/2357. Reproduce the ideal speed/current screen with `python hardware/tools/camera_travel_screen.py`.

Rebuild the budget using actual camera/display maxima, flash operating states, driver/converter losses and startup, motor duty and simultaneous loads. Do not automatically add every old peak or treat the old 2.32–2.61-A sensitivity as continuous battery current. Camera/radio sequencing during deployment is a possible load-management strategy, not an implemented guarantee. The protected pack, current limits and temperature-sensing arrangement remain unresolved; JP1 stays open. See [sourced motor/battery candidates](../../docs/home-build-motor-battery-selection.md).

## Historical preliminary analysis

Status: **datasheet-reviewed initial circuit, not measured hardware**. All currents and efficiencies below are planning assumptions unless explicitly identified as a datasheet condition. Run `python hardware/tools/power_estimates.py` to reproduce the estimates (archive reference `../validation/power-estimates.json`).

## Implemented architecture

`protected 1S pack -> F1 -> PACK_P <-> BQ24074 BAT`

`USB 5V -> BQ24074 IN -> SYS_RAW -> TPS63070 -> REG_3V3 -> JP3 -> +3V3`

`J3 regulated bench 3.3V -> JP3 alternate position -> +3V3`

U1 module pads 84/85/86 remain regulated +3V3 inputs. The module implements its core DC/DC, internal LDO supplies, PSRAM/flash power and MIPI/USB PHY bypassing; do not duplicate or inject raw cell voltage into those rails. Module VBAT is a low-power-domain supply, not a 4.2V battery pin. The V1.1 schematic routes MIPI power from internal LDO circuitry: firmware must configure the appropriate internal MIPI LDO for 2.5V before DSI operation. Current module/silicon revision still needs confirmation. [Module schematic](../datasheets/module-schematic-v1.1.pdf), [Espressif checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/schematic-checklist-esp32p4.html).

JP3 is a **single-shunt source selector**, not a power multiplexer. 1-2 selects the regulator; 2-3 selects J3. Move only with sources off and use exactly one shunt. The three nets are separate in the exported netlist. Bench power does not charge the pack. A main-rail power flag describes the selected source through this passive jumper; it does not assert a fictitious supply.

## Charger and protection

Retain **TI BQ24074RGTR**: verified power-path / supplement behavior, 4.2V charging, TS input and standalone control. [SLUS810N Sections 7, 8.3, 9.3, 10](../datasheets/bq24074.pdf). OUT is approximately 4.4V on USB, otherwise battery-derived, and never directly powers the module.

- R2 = 1.78k, nominal fast-charge setting `890 / 1780 = 0.50A`. With TI KISET797-975Aohm and1% R2, the setting spans about 0.443-0.553A before input/thermal limiting; qualify a pack permitting the worst case (practical design requirement >=0.6A), not one with a strict0.5A maximum. The charger voltage can reach4.23V per TI limits, which must also suit the selected cell. R1 = 3.09k sets approximately 0.50A in the resistor-controlled input mode.
- EN1/EN2 now connect to GPIO45/46, each with a 100k pulldown. EN2:EN1 states: 00 USB100, 01 USB500, 10 resistor-programmed input, 11 suspend. Firmware must default low, select01 only after USB500 authorization, and enter11 for suspend. Resistor mode10 has its own tolerances (about 0.53A upper estimate with R1) and is not a substitute for a USB500 guarantee. Firmware and Type-C current-advertisement detection are **not implemented**. Merely attaching Rd does not authorize unlimited current.
- JP1 remains open, pulling CE high and disabling charge until a protected pack and its NTC are qualified. Closing JP1 enables the proposed profile; this is a deliberate prototype gate, not a production UI.
- R38 = 68.1k on TMR gives about `10 x 48 s/kohm x 68.1 = 9.08h` nominal fast-charge timeout, subject to adaptive slowing described by TI. ITERM open uses the default 10% threshold. Confirm timing with simultaneous load/CV taper; timers remain enabled.
- C3 input 4.7uF, C4 OUT 10uF and C5 BAT 10uF are within the datasheet's recommended ranges. Check effective capacitance and place locally. Exposed pad and VSS must both return to ground with an adequate thermal layout.
- J2 requires a protected 1S 4.2V Li-ion/LiPo assembly with an appropriately characterized 10k NTC at pin3. No on-board fixed resistor pretends to measure cell temperature. **No battery pack has been selected or tested.** Charger control is not cell overcharge/overdischarge/short protection.
- F1 is a preliminary **Littelfuse 045102.5MRL** 2.5A fast fuse in the protected-positive lead. Manufacturer nominal cold resistance is 28.6mohm. At 2.1A its nominal loss is about 0.13W and drop 60mV. It is not a precise 2.5A current limiter. Coordinate temperature derating, inrush/I2t, battery PCB trip current, connector and wire ampacity before release. Its footprint is not assigned. [Manufacturer 451/453 data](https://www.littelfuse.com/assetdocs/fuse-451-and-453-datasheet?assetguid=533cd5cc-956c-4243-867f-6ab5a62f6ba1).

The charger supports battery supplement currents beyond the USB input limit; TI lists 4.5A recommended maxima for BAT discharge and OUT, not a guaranteed system delivery current or a design target. Pack, fuse, thermal and drop budgets determine the actual envelope.

At the active planning case, a 500mA USB input leaves only about **44mA** for charging; USB100 cannot sustain normal active operation without battery discharge. Even with USB attached, sustained high load can drain the battery. Batteryless full-performance USB operation and source negotiation are not established. Charging while the system is hardware-off permits much more of the authorized input current to reach the battery.

## Buck-boost circuit and supporting components

Selected **TPS63070RNMR**, adjustable version (not fixed 5V TPS630701), covers SYS_RAW above and below 3.3V. U4's verified 15-terminal map includes PGND pad10; there is **no invented EP16**. [TI datasheet](../datasheets/tps63070.pdf), Section 6 pin map, Sections 8.4/9.2/11 design and layout.

| Circuit | Implemented selection | Basis / qualification still required |
| --- | --- | --- |
| Feedback R30/R31 | 470k / 150k, 1% | TI Table 4; `0.8(1+470/150)=3.3067V` nominal |
| L1 | Coilcraft XFL4020-152ME, 1.5uH | TI Table 5: 4x4x2.1mm, 4.6A saturation / 14.4mohm reference. Exact ordering suffix, derating and carrier footprint still to confirm |
| C9 / C17 near pins | 10uF TMK107BBJ106MA-T | TI reference input/output HF placement in 0603 |
| C10 / C11 input bulk | 2x10uF GRM21BC71E106ME11 | TI listed 0805 family; verify current supplier code and bias curve |
| C13-C16 output bulk | 4x22uF GRM21BC81C226ME44 | Together with C17: 98uF nominal. Larger than the typical 47uF filter, within TI's recommended filter combinations. Effective capacitance must be checked |
| C12 VAUX | 100nF TMK105B7104MV-FR | Reference 0402 part. VAUX has no external load |
| PS/SYNC | R32 10k from SYS_RAW | High selects automatic PFM/PWM, verified from pin table and Section 8.4.5; some application-curve captions are inconsistent, so do not infer polarity from those captions |
| VSEL / FB2 | Ground / deliberately open | Fixed divider ratio; no accidental alternate-voltage switch |
| EN R33/R34 | 1M / 300k | Datasheet EN thresholds allow a user input cutoff. SW53 pulls EN low for hardware OFF |
| PG | R35 100k to REG_3V3, TP6 | Bring-up observation; not a complete reset supervisor |

EN thresholds at SYS_RAW: **3.03V falling / 3.47V rising typical**. With datasheet threshold limits and 1% divider resistors, calculated falling range is about **2.86-3.21V**, rising **3.29-3.65V**, excluding input leakage/noise. This is a wide cutoff: design the pack discharge limits, brownout policy and runtime around it. It prevents indiscriminate operation down to the converter's native 1.85V UVLO, but it is **not a precision cell protector**. At heavy load, charger/fuse/wire drops raise the corresponding cell cutoff. Avoid reconnect oscillation and test recovery with USB attached.

Planning envelope: **1.0A continuous design load; 1.8A short transient target**, not guaranteed output ratings. TI's 3.6A switch-current headline is not available load current. At Vin=2.85V, Iout=1.8A, eta=0.90 and L=1.5uH, TI Equation 8 predicts about **2.37A** inductor peak; verify against minimum current limit, startup limit and component temperature/derating. The Equation 9 RHP zero is only about **145kHz**, below TI's suggested 400kHz criterion: the enlarged output capacitance is a starting mitigation, **not proof of loop stability**. Load-step testing at minimum Vin and maximum load is a release blocker. Do not route this power stage without reviewing the RNM land pattern, hot loops, AGND/PGND layout and effective capacitance.

## Load budget: assumptions to measure

| 3.3V equivalent load | Active planning mA | Simultaneous peak allowance mA |
| --- | ---: | ---: |
| P4 + flash/PSRAM + module conversion | 350 | 650 |
| On-module C6 | 60 | 400 |
| Display + touch logic, not specified by panel vendor | 30 | 60 |
| Backlight, 30% / full, assumed 90% boost-driver efficiency | 97 | 323 |
| Camera, unselected sensor allowance | 0 | 200 |
| SD storage | 5 | 100 |
| Keys, indicators and miscellaneous | 5 | 20 |
| **Total** | **547** | **1753** |

These are not manufacturer promises. The P4 checklist's 380mA minimum supply capability is **not measured typical consumption**; it does not include the whole module/display/radio system. C6 radio bursts, camera/SD and P4 peaks need measurements. The peak budget has little margin under the 1.8A target: qualify a higher-current converter or reduce/constrain loads if measurements exceed it. The unimplemented LED boost driver must eventually supply roughly 12V at the verified panel current; **no 12V supply or final backlight circuit is fitted yet**. Phase5 exact8N20 no-touch drawing and family table agree on80mA at12V/800nit. The55mA/500nit note belongs to a touch variant and must not be applied as guaranteed8N20 performance. Full-load80mA is a nominal test point,not a specified absolute maximum. See display-qualification.md.

At nominal 3.3V, active planning power is **1.81W**; simultaneous allowance **5.79W**; sustained heavy scenario 1.2A is **3.96W**. Battery demand is higher after losses. These are design scenarios, not measured normal use.

## Loss and thermal estimates

For assumed converter efficiency eta: `P_loss=P_out(1/eta-1)`. At eta=90%, losses are approximately 0.20W at the active case, 0.37W at 1A and 0.66W at 1.8A. Applying TPS63070's 63C/W JEDEC RthetaJA gives 13C / 23C / 42C rises respectively. At only 85% efficiency and 1.75A, loss approaches 1.02W / 64C rise. These are preliminary **total conversion-loss** calculations (some heat resides in the inductor); they are not accurate IC-junction predictions for this enclosure.

For USB500 and the active case, charger dissipation is about **0.33W** at 5V input / 4.4V SYS / 3.7V cell. With system off and 0.5A charging at 3.7V, about **0.65W**; at a 3.0V cell and the same programmed charge current, about **1.0W** before precharge/thermal/current regulation changes it. BQ24074's 44.5C/W reference implies roughly 15/29/45C rise, but a compact enclosed PCB can be worse. Consider a switching power-path charger in the next revision if charge rate, thermals or USB source power need to increase. Do not add an unverified switching charger here just for a larger headline current.

## Runtime and capacity recommendation

Assume a conventional 3.7V nominal, 4.2V-charge cell, **80% usable energy**, and converter efficiency 90% for light/active, 85% heavy and 75% standby. `hours = capacity_Ah x 3.7 x 0.8 x eta / rail_power`. The usable-energy factor provisionally covers discharge window, aging/temperature and path losses; it is not a measured cell model.

| Capacity | Light/reading 200mA | Active 547mA | Heavy 1.2A | Standby 5mA sensitivity |
| --- | ---: | ---: | ---: | ---: |
| 1000mAh | 4.04h | 1.48h | 0.64h | 135h |
| 1500mAh | 6.05h | 2.21h | 0.95h | 202h |
| 2000mAh | 8.07h | 2.95h | 1.27h | 269h |
| 2500mAh | 10.09h | 3.69h | 1.59h | 336h |

**Investigate 1500-2000mAh packs for prototypes**, with 2500mAh only if a protected NTC-equipped pack demonstrably fits. Do not set the enclosure from capacity alone. Require at least the measured peak discharge current (planning around 2.5A or more, subject to final fault coordination), the worst-case programmed charging permission (nominal 0.5A, requirement >=0.6A), connector/wire ratings and swelling clearance. Lower-power firmware and backlight dimming will matter more than these assumed figures suggest. At 0.5A charging, 2000mAh needs at least 4h CC-equivalent **plus CV**, and can take far longer while running.

Standby is particularly uncertain: onboard C6, retained PSRAM, internal clocks/LDOs and v1.3 USB-PHY leakage prevent assuming bare-P4 deep-sleep figures describe the module. Measure with C6 held reset, display/camera domains off and the real ESP-IDF sleep configuration. Hardware OFF via SW53 disconnects regulator load but leaves charger/protection/divider leakage paths; it is not a physical battery disconnect.

## Switched domains and monitor

U5/U6 **TPS22919DCKR** switch +3V3 to camera/display **precursor** rails. Both ON pins have 100k pulldowns; GPIO31 controls camera, GPIO47 controls display. Input/output 1uF and 100R external QOD discharge resistors follow TI's supported configuration. The part is self-protected, not reverse-current blocking. [TI pinout and Sections 9/10](../datasheets/tps22919.pdf).

Those rails are testable at TP7/TP8, not connected to invented sensor/panel connectors. HOTHMI LCD VCI is 3.0V +/-0.3V: **do not directly connect LCD_3V3**, which can exceed 3.3V with regulator tolerance/PFM. Add a qualified 3.0V supply and review I/O levels before the panel connection. Camera multi-rail LDOs and signal isolation remain open. Neither switch establishes trusted exam isolation.

Q1 DMP2035U-7 and Q2 2N7002 automatically remove the pack feed when +3V3 is off. Source/body-diode orientation is checked against manufacturer pinouts. R4/R5 are now **10k/10k**, with C6=100nF: source impedance about 5kohm, time constant0.5ms; allow >=5ms after activation and calibrate ADC2/GPIO49. This intentionally trades ~210uA while powered for much less leakage sensitivity than the original 1M divider. Q3 (another 2N7002) turns on from MON_GATE when the main rail is off, discharging/clamping the ADC node through100R R45. The resistor bounds initial2.1V capacitor discharge current to 21mA; actual turn-off timing must still be measured. At1uA hypothetical on-state clamp leakage,5kohm source impedance contributes about 5mV error rather than0.5V with the old divider. Q1 gate pullup can draw 42uA and R40 another 33uA while powered; the planning standby current includes this overhead. Test rail-collapse injection and hot leakage: MOSFET isolation is not galvanic isolation and voltage alone is not accurate state-of-charge under load. Consider a fuel gauge after selecting the pack.
