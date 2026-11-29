> Phase19 schematic update: module pad81 / GPIO53 / existing net EXP_GPIO now serves J5 card detection (active LOW,10k pull-up; GCT MEM2085 switch closes to VSS). No physical module pad or SD GPIO has changed. GPIO39–44 retain all four data wires for compatibility, while initial SDMMC operation is1-bit only. IO-domain/reset qualification remains open.

> Phase 6 current status: all88 external pads retain their exported-netlist allocation. Domain-aware allocation CSV (archive reference `gpio-allocation-phase6.csv`) and [module qualification](module-qualification.md) supersede blanket3.3V assumptions. GPIO39–48 are ESP_LDO_VO4 controlled, default1.8V. Actual silicon lot is unresolved because archived/current V1.1 schematics differ. No GPIO reassignment was made.

> Phase 4 display reset: minimum 3.5 inches, HD preferred, touch optional, flexible enclosure. Older compact-display targets in this historical circuit analysis are superseded by [display selection](display-selection.md) and [mechanical constraints](mechanical-constraints.md). Existing circuitry/allocation remains unchanged.

# Pin allocation

Status: verified external module pads, **proposed** peripheral allocation. Physical pins are Waveshare module pad numbers, not ESP32-P4 QFN numbers. The source of the 88-pad map is U1 in the official V1.1 module schematic. Every U1 pad is represented in the custom three-unit symbol.

## Internal reservations not available for new peripherals

| P4 GPIO | Existing internal function | Carrier policy |
| --- | --- | --- |
| 0, 1 | Onboard 32.768kHz crystal | No external loads despite accessible pads |
| 6 | C6 GPIO2 / handshake | Reserve, no carrier load |
| 14, 15, 16, 17 | C6 SDIO DATA0, DATA1, DATA2, DATA3 | Not exposed as general module pads |
| 18, 19 | C6 SDIO CLK, CMD | Not exposed as general module pads |
| 54 | C6 CHIP_PU reset, onboard RC | Reserve, no separate external output driver |

The P4 flash bus is already connected inside the module; in-package PSRAM needs no carrier GPIO assignment. No SPI0/flash pins are repurposed. P4 GPIO34-38 are strapping pins: only GPIO35 receives the deliberate boot-switch connection; others are not allocated. C6 GPIO8/9 are only used for boot servicing.

## Conflicts and electrical limits

- All regular GPIO allocations assume a 3.3V logic domain; do not infer 5V tolerance. Display/camera endpoint voltage compatibility remains unverified. MIPI lanes are dedicated PHY signals, not 3.3V GPIO.
- GPIO24/25 are reserved for default USB serial/JTAG. Dedicated module DM/DP are the separate HS OTG interface, deliberately NC. Camera controls on GPIO26/27 preclude using the default FS OTG pair without reallocation.
- DSI preserves the matrix/storage budget. Parallel RGB would require a new GPIO allocation; it is not available simultaneously under this plan.
- microSD pin reservations match the official carrier, but no socket or electrical completion is claimed. No Ethernet PHY bus is allocated. GPIO48 remains spare; GPIO45/46 now control charger EN1/EN2 and GPIO47 controls display power.
- Touch and camera share the proposed I2C bus; check address conflicts, I/O levels, endpoint-off backfeed and a single reviewed pullup network. No bus devices or pullups are fitted yet.
- Camera enable, position, display control and physical exam sense are reservations, not implemented circuits. No camera clock GPIO is allocated yet: select the sensor and clock source first.
- Matrix columns are LP GPIO2-5/7-9; rows are ordinary GPIO20-23/28-30. Wake and pad hold behavior require firmware/hardware validation. The scan matrix is 49 keys; physical key arrangement/keymap remains free.
- GPIO49 ADC has a slow high-impedance divider/filter. Q1/Q2 now disconnect the pack feed automatically when +3V3 is off; Q3/R45 also discharge/clamp the ADC node. Verify rail-collapse injection/leakage and calibrate before battery use.
- C6 and P4 share module power: C6 reset does not establish independent radio power isolation.

## Complete external-pad table

"NC" means no external carrier connection in this revision, not necessarily unconnected inside the module. Manufacturer names preserve the source naming; U1 unit split is organizational only.

| Module pad | Manufacturer signal | U1 unit | Carrier net / state | Requirements and unresolved work |
| --- | --- | --- | --- | --- |
| 1 | GND | 1 | GND | Ground; connect all ground pads. |
| 2 | LNA_OUT | 1 | RF_ANT_50R | Reserved 50-ohm RF feed; antenna and enclosure RF design unresolved. |
| 3 | GND | 1 | GND | Ground; connect all ground pads. |
| 4 | C6_U0RXD | 1 | C6_UART_RX | C6 UART RX, 3.3V logic. Service adapter TX connects here. |
| 5 | C6_U0TXD | 1 | C6_UART_TX | C6 UART TX via onboard 499R. Service adapter RX connects here. |
| 6 | C6_IO15 | 1 | NC - intentionally unused on carrier | Unused C6 service/GPIO pad; no carrier load. Review C6 straps/JTAG before use. |
| 7 | C6_IO14 | 1 | NC - intentionally unused on carrier | Unused C6 service/GPIO pad; no carrier load. Review C6 straps/JTAG before use. |
| 8 | C6_IO13 | 1 | NC - intentionally unused on carrier | Unused C6 service/GPIO pad; no carrier load. Review C6 straps/JTAG before use. |
| 9 | C6_IO9 | 1 | C6_BOOT_N | C6 boot strap: manual boot-low switch; GPIO8 must be high at reset. |
| 10 | C6_IO8 | 1 | C6_BOOT_EN | C6 boot strap: 10k pullup, not a general peripheral allocation. |
| 11 | C6_IO7 | 1 | NC - intentionally unused on carrier | Unused C6 service/GPIO pad; no carrier load. Review C6 straps/JTAG before use. |
| 12 | C6_IO6 | 1 | NC - intentionally unused on carrier | Unused C6 service/GPIO pad; no carrier load. Review C6 straps/JTAG before use. |
| 13 | C6_IO5 | 1 | NC - intentionally unused on carrier | Unused C6 service/GPIO pad; no carrier load. Review C6 straps/JTAG before use. |
| 14 | C6_IO4 | 1 | NC - intentionally unused on carrier | Unused C6 service/GPIO pad; no carrier load. Review C6 straps/JTAG before use. |
| 15 | GND | 1 | GND | Ground; connect all ground pads. |
| 16 | GPIO1 | 1 | NC - intentionally unused on carrier | RESERVED: onboard 32.768kHz crystal; no carrier allocation. |
| 17 | GPIO2 | 2 | KEY_COL0 | LP-capable GPIO; input with 47k pullup; proposed LP wake. Verify pad retention and sleep firmware. |
| 18 | GPIO3 | 2 | KEY_COL1 | LP-capable GPIO; input with 47k pullup; proposed LP wake. Verify pad retention and sleep firmware. |
| 19 | GPIO4 | 2 | KEY_COL2 | LP-capable GPIO; input with 47k pullup; proposed LP wake. Verify pad retention and sleep firmware. |
| 20 | GPIO5 | 2 | KEY_COL3 | LP-capable GPIO; input with 47k pullup; proposed LP wake. Verify pad retention and sleep firmware. |
| 21 | GPIO6 | 2 | NC - intentionally unused on carrier | RESERVED: internal C6 GPIO2 handshake / C6 CHIP_PU respectively; no external load. |
| 22 | GPIO7 | 2 | KEY_COL4 | LP-capable GPIO; input with 47k pullup; proposed LP wake. Verify pad retention and sleep firmware. |
| 23 | GPIO8 | 2 | KEY_COL5 | LP-capable GPIO; input with 47k pullup; proposed LP wake. Verify pad retention and sleep firmware. |
| 24 | GPIO9 | 2 | KEY_COL6 | LP-capable GPIO; input with 47k pullup; proposed LP wake. Verify pad retention and sleep firmware. |
| 25 | GPIO10 | 2 | CTRL_SDA | Proposed shared I2C, open drain at 3.3V; endpoint voltage/address/pullups unresolved. |
| 26 | GPIO11 | 2 | CTRL_SCL | Proposed shared I2C, open drain at 3.3V; endpoint voltage/address/pullups unresolved. |
| 27 | GPIO12 | 2 | NC | Touch circuitry removed. |
| 28 | GPIO13 | 2 | NC | Touch circuitry removed. |
| 29 | GPIO20 | 2 | KEY_ROW0 | Scan output: active low, inactive Hi-Z. All-low idle wake proposal; HP pad hold verification required. |
| 30 | GPIO21 | 2 | KEY_ROW1 | Scan output: active low, inactive Hi-Z. All-low idle wake proposal; HP pad hold verification required. |
| 31 | GPIO22 | 2 | KEY_ROW2 | Scan output: active low, inactive Hi-Z. All-low idle wake proposal; HP pad hold verification required. |
| 32 | GPIO23 | 2 | KEY_ROW3 | Scan output: active low, inactive Hi-Z. All-low idle wake proposal; HP pad hold verification required. |
| 33 | GND | 1 | GND | Ground; connect all ground pads. |
| 34 | DSI_DATAP1 | 3 | DSI_DATAP1 | Verified dedicated DSI PHY; panel/FPC, supplies and routing unresolved. No generic GPIO use. |
| 35 | DSI_DATAN1 | 3 | DSI_DATAN1 | Verified dedicated DSI PHY; panel/FPC, supplies and routing unresolved. No generic GPIO use. |
| 36 | DSI_CLKN | 3 | DSI_CLKN | Verified dedicated DSI PHY; panel/FPC, supplies and routing unresolved. No generic GPIO use. |
| 37 | DSI_CLKP | 3 | DSI_CLKP | Verified dedicated DSI PHY; panel/FPC, supplies and routing unresolved. No generic GPIO use. |
| 38 | DSI_DATAP0 | 3 | DSI_DATAP0 | Verified dedicated DSI PHY; panel/FPC, supplies and routing unresolved. No generic GPIO use. |
| 39 | DSI_DATAN0 | 3 | DSI_DATAN0 | Verified dedicated DSI PHY; panel/FPC, supplies and routing unresolved. No generic GPIO use. |
| 40 | GND | 1 | GND | Ground; connect all ground pads. |
| 41 | CSI_DATAN0 | 3 | CSI_DATAN0 | Verified dedicated CSI PHY; sensor/FPC, clock, rails and isolation unresolved. |
| 42 | CSI_DATAP0 | 3 | CSI_DATAP0 | Verified dedicated CSI PHY; sensor/FPC, clock, rails and isolation unresolved. |
| 43 | CSI_CLKP | 3 | CSI_CLKP | Verified dedicated CSI PHY; sensor/FPC, clock, rails and isolation unresolved. |
| 44 | CSI_CLKN | 3 | CSI_CLKN | Verified dedicated CSI PHY; sensor/FPC, clock, rails and isolation unresolved. |
| 45 | CSI_DATAN1 | 3 | CSI_DATAN1 | Verified dedicated CSI PHY; sensor/FPC, clock, rails and isolation unresolved. |
| 46 | CSI_DATAP1 | 3 | CSI_DATAP1 | Verified dedicated CSI PHY; sensor/FPC, clock, rails and isolation unresolved. |
| 47 | GND | 1 | GND | Ground; connect all ground pads. |
| 48 | DM | 3 | NC - intentionally unused on carrier | Dedicated HS OTG PHY, unused. Distinct from GPIO24/25 serial-JTAG. |
| 49 | DP | 3 | NC - intentionally unused on carrier | Dedicated HS OTG PHY, unused. Distinct from GPIO24/25 serial-JTAG. |
| 50 | GPIO24 | 2 | USB_FS_DM | Default USB serial/JTAG D-/D+ respectively; do not reuse as normal GPIO. |
| 51 | GPIO25 | 2 | USB_FS_DP | Default USB serial/JTAG D-/D+ respectively; do not reuse as normal GPIO. |
| 52 | GND | 1 | GND | Ground; connect all ground pads. |
| 53 | GPIO26 | 2 | MOTOR_IN1 | DRV8837 IN1; motor direction control. |
| 54 | GPIO27 | 2 | MOTOR_IN2 | DRV8837 IN2; motor direction control. |
| 55 | GPIO28 | 2 | KEY_ROW4 | Scan output: active low, inactive Hi-Z. All-low idle wake proposal; HP pad hold verification required. |
| 56 | GPIO29 | 2 | KEY_ROW5 | Scan output: active low, inactive Hi-Z. All-low idle wake proposal; HP pad hold verification required. |
| 57 | GPIO30 | 2 | KEY_ROW6 | Scan output: active low, inactive Hi-Z. All-low idle wake proposal; HP pad hold verification required. |
| 58 | GPIO31 | 2 | CAM_PWR_EN | Proposed 3.3V GPIO/control reservation; verify endpoint power, reset and isolation requirements. |
| 59 | GPIO32 | 2 | LCD_RESET_N | Proposed 3.3V GPIO/control reservation; verify endpoint power, reset and isolation requirements. |
| 60 | GPIO33 | 2 | LCD_BL_PWM | Proposed 3.3V GPIO/control reservation; verify endpoint power, reset and isolation requirements. |
| 61 | GPIO34 | 2 | NC - intentionally unused on carrier | STRAP: leave external carrier NC; GPIO37 has module pullup. UART/JTAG access not assigned. |
| 62 | GPIO35 | 2 | P4_BOOT_N | STRAP: download BOOT low at reset; 10k pullup and service switch only. |
| 63 | GPIO36 | 2 | SIDE_POWER_REQUEST_N: side sleep/wake button | Owner approved GPIO36 for the side button. The current production netlist connects U1.63 to SW54, R86 and C48; do not allocate this pin to another function. Switch physical fit and actual hardware wake behaviour remain unverified. |
| 64 | GPIO37 | 2 | NC - intentionally unused on carrier | STRAP: leave external carrier NC; GPIO37 has module pullup. UART/JTAG access not assigned. |
| 65 | GPIO38 | 2 | NC - intentionally unused on carrier | STRAP: leave external carrier NC; GPIO37 has module pullup. UART/JTAG access not assigned. |
| 66 | VFB_VO4 | 1 | NC - intentionally unused on carrier | Module LDO output; no carrier load. Not an input supply. |
| 67 | GPIO39 | 3 | AUDIO_BCLK | MAX98357A bit clock. |
| 68 | GPIO40 | 3 | AUDIO_LRCLK | MAX98357A frame clock. |
| 69 | GPIO41 | 3 | AUDIO_DIN | MAX98357A I²S data. |
| 70 | GPIO42 | 3 | AUDIO_EN | MAX98357A shutdown control, low for mute. |
| 71 | GPIO43 | 3 | SD_CLK | Reserved 3.3V 4-bit SDMMC carrier assignment; socket/pullups/ESD/power pending. |
| 72 | GPIO44 | 3 | SD_CMD | Reserved 3.3V 4-bit SDMMC carrier assignment; socket/pullups/ESD/power pending. |
| 73 | GPIO45 | 3 | USB_EN1 | Output to BQ24074 EN1; 100k default low. USB500 only after permission; with EN2 high, EN1 high selects suspend. |
| 74 | GPIO46 | 3 | USB_EN2 | Output to BQ24074 EN2; 100k default low. Normal modes 00/01; coordinate both bits for suspend. |
| 75 | GPIO47 | 3 | LCD_PWR_EN | Output to U6 TPS22919 ON; 100k default OFF. Switched 3.3V precursor needs panel-specific rails/level review. |
| 76 | GPIO48 | 3 | NC | Reserved. The Hall endpoints use GPIO51 and GPIO52. |
| 77 | GPIO49 | 3 | BAT_SENSE | GPIO49 ADC2_CH0. 10k/10k divider +100nF; Q1/Q2 automatic pack disconnect, Q3/R45 off-state ADC discharge; >=5ms settling, calibrate. |
| 78 | GPIO50 | 3 | EXAM_LED_EN | Proposed GPIO output, 1k LED path. Untrusted software indication only. |
| 79 | GPIO51 | 3 | MOTOR_LIMIT_DEPLOYED_N | Active-low U13 output, 3.3 V domain. |
| 80 | GPIO52 | 3 | MOTOR_LIMIT_RETRACTED_N | Active-low U12 output, 3.3 V domain. |
| 81 | GPIO53 | 3 | EXP_GPIO | Proposed 3.3V GPIO/control reservation; verify endpoint power, reset and isolation requirements. |
| 82 | GPIO54 | 3 | NC - intentionally unused on carrier | RESERVED: internal C6 GPIO2 handshake / C6 CHIP_PU respectively; no external load. |
| 83 | GND | 1 | GND | Ground; connect all ground pads. |
| 84 | VBAT | 1 | +3V3 | Regulated 3.3V input. VBAT here is LP supply, never raw cell. |
| 85 | ESP_3V3 | 1 | +3V3 | Regulated 3.3V input. VBAT here is LP supply, never raw cell. |
| 86 | ESP_3V3 | 1 | +3V3 | Regulated 3.3V input. VBAT here is LP supply, never raw cell. |
| 87 | CHIP_PU | 1 | P4_EN | P4 enable/reset; 10k pullup and 1uF carrier RC, reset switch. |
| 88 | GPIO0 | 1 | NC - intentionally unused on carrier | RESERVED: onboard 32.768kHz crystal; no carrier allocation. |

Machine-readable pad map (archive reference `module-pin-map.csv`) and proposed GPIO plan (archive reference `gpio-plan.json`) accompany this table. Any peripheral change must be reflected in the native schematic and these allocations, followed by netlist audit and ERC.

## Phase 2 power-control audit

GPIO45/46/47 are externally available, non-strapping GPIOs in the reviewed V1.1 map. These three former spares are the only added processor allocations. GPIO0/1,6,14-19,54 and all strap policies remain unchanged; the 49-key sheet is byte-for-byte preserved. Charger controls require firmware and USB permission policy; neither hardware pullups nor a larger input current are assumed. LCD_PWR_EN connects through the top hierarchy to the display sheet. Camera GPIO31 now drives a real U5 power switch. No new RGB bus, panel clock, camera XCLK or extra C6 was allocated.

The selected display family has VCI/IO tolerance and FPC revision conflicts. DSI lane signals are verified, but control levels and pullup choices remain provisional. See verification matrix (archive reference `hardware-verification.md`) and [power design](power-budget.md).

## Phase 3 preservation

Physical LANDSCAPE rotation changes no connections. DSI/control allocations remain the electrical baseline. H028A16 is a mechanical study only: four-wire SPI needs four signal allocations beyond existing reset/PWM/touch; GPIO48 spare plus GPIO53 expansion alone are insufficient. No pins were reassigned and no assumption made that DSI PHY pads act as GPIO. Prefer a verified compact DSI+CTP assembly; see display-selection.md.
