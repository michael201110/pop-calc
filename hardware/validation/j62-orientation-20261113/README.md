# J61 and J62 mating review, 13 November 2026

**Disposition.** The owner confirmed the intended orientation: the screen faces the user, sits over U1, and the two tails exit toward the keys (+Y). Both current sockets are bottom-contact and open toward +Y. A plain 180° return into those openings leaves both tail contact faces up. J61 also has the opposite lateral pin order in this pose. J62 is on the opposite side of J61 from the projected touch tongue. A physical mate has yet to be established for either connector. The PCB remains at the verified baseline pending a registered fit.

## Drawing evidence and pin order

The left view on Newhaven Rev 4 PDF page 4 is the **display/front view**. It shows the TFT stiffener side with pin 40 on the left and pin 1 on the right. The right view is the **rear/contact view**. Its TFT pin 1 is on the left and pin 40 on the right. In that same rear view the CTP tail has pin 6 on the left and pin 1 on the right. Both section callouts point to the rear for the exposed contacts and toward the glass for the stiffeners. The CTP and TFT mating thicknesses are respectively 0.30 ± 0.05 and 0.30 ± 0.03 mm. Newhaven's downloadable panel STEP independently puts the exposed TFT fingers on the rear-facing side. The STEP CTP tail is shown folded back and only has four modeled fingers at its end, so the six-pin drawing controls pin count and numbering. [Newhaven Rev 4, PDF pp. 4–5](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf) · [Newhaven product and STEP download](https://newhavendisplay.com/3-5-inch-tft-display-640x480-sunlight-readable-capacitive-touchscreen-ips-mipi-dsi-interface/)

Molex drawing SD-52271-036 Rev F sheet 1, section D–D, shows the 52271-0679 bottom contact and the entry at the slider end, opposite the solder leads. The top view puts the circuit-1 mark on the left with the slider below the leads. Its six-position row gives 5 mm between outer contacts, a 7.2 mm slot dimension and an 11 mm housing width dimension. Sheet 2 shows 0.60 × 1.90 mm signal lands and 2.10 × 2.80 mm mounting lands. The board has those pad sizes, a 1.00 mm pitch and the same pin-1 order. The footprint's 13 mm F.Fab envelope and fitted TE proxy are unsuitable for extracting the exact Molex mouth or actuator sweep. [Molex SD-52271-036 Rev F, sheets 1–2](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/522/52271/522710779_sd.pdf)

Hirose specifies FH12-40S-0.5SH(55) as bottom contact. Its FH12 catalog pp. 4, 10 and 15 show the polarizing end, the 19.50 mm outer contact span for 40 positions, and insertion from the actuator side with contacts down. The board's Hirose footprint and STEP put the leads at the smaller-Y side and the actuator at the larger-Y side. [Hirose part and exact 2D drawing](https://www.hirose.com/en/product/p/CL0586-0527-7-55) · [Hirose FH12 catalog](https://www.mouser.com/datasheet/3/731/1/FH12_Catalog_D31648_en.pdf)

In the confirmed screen-facing pose the exposed contacts start toward F.Cu. Both tails leave the panel toward increasing Y. The installed sockets require the tips to enter toward decreasing Y, with the exposed contacts still facing F.Cu. A simple 180° return about X reverses Y and turns the contacts away from F.Cu. It also preserves each tail's X order. In this projection, TFT pin 1 is at high X and CTP pin 1 is at low X. Both connector pad-1 ends are at low X. The opposite rear-view projection used in the earlier review does not describe this assembly.

## Placement and cable path

All dimensions are millimetres. The table gives as-built PCB layout data. Pad rows are listed by increasing KiCad X.

| Ref | Part | Side, rotation | Footprint origin X, Y | Signal pad row | F.CrtYd X and Y | Entry |
|---|---|---|---|---|---|---|
| J61 | Hirose FH12-40S-0.5SH | F.Cu, 0° | 96.70, 72.50 | X 86.95–106.45, Y 70.65 | X 83.65–109.75, Y 69.50–77.40 | From +Y, contacts down |
| J62 | Molex 52271-0679 | F.Cu, 0° | 63.50, 72.50 | X 61.00–66.00, Y 69.45 | X 55.73–71.27, Y 67.53–77.47 | From +Y, contacts down |

- **Lateral registration.** Newhaven gives a 76.90 mm outline width. In the rear view, the TFT mating tongue starts 33.70 ± 0.50 mm from the left edge and is 20.50 ± 0.10 mm wide, so its centre is 43.95 mm from rear-left. The CTP centre is 26.50 mm from rear-left, from the 23.00 ± 0.50 mm offset and half the 7.00 ± 0.10 mm tongue width. The 37.35 and 13.57 mm front-view attachment-bar offsets independently give a CTP root centre 26.56 mm from rear-left. In the confirmed **screen-facing view** the TFT and CTP centres are **32.95** and **50.40 mm** from the left edge, respectively. The CTP tongue is **17.45 mm to the right of the TFT tongue** with a drawing-only worst-case stack of ±1.10 mm on that separation. With the TFT tongue centred over J61 at X 96.70, the panel spans X 63.75–140.65 and the CTP tongue projects to **X 114.15**. J62 at X 63.50 is **50.65 mm** to its left. The J61 alignment is the nominal X datum used for this check. [Newhaven Rev 4, PDF p. 4](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf)
- **Reach and bend.** At the assumed panel exit Y 87.0, the connector origins are 14.50 mm inboard in plan. The projected offset to J62's entry-side F.Fab edge at Y 76.20 is about 10.8 mm in Y. With the X displacement, the straight planar distance to that edge is approximately **51.8 mm**. This excludes insertion depth, Z offset, bend and strain relief. The drawing shows 50.00 ± 0.50 mm from the panel edge to the straight CTP tip and 55.90 ± 0.50 mm to the TFT tip. Its 39.40 ± 0.20 mm callout spans the CTP body shoulder to the TFT-tip datum. The drawing gives no demonstrated return path to J62. The 3D study uses a trial panel height and shows the exit projections, the existing connectors, and the switches in the approach region. The real fold, panel rear-to-F.Cu distance, connector latch sweep and key clearance are physical checks. [Newhaven Rev 4, PDF p. 4](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf)
- **Placement options.** Moving the existing J62 straight to X 114.15 at Y 72.50 would overlap the right end of J61's courtyard by **3.37 mm** using the nominal courtyard edges. The translated J62 courtyard also intersects R36, U2 and components at the edge of the backlight stage, including C58, C59 and D51. A 180° rotation reverses the connector's pin order and makes it open toward −Y. It still requires the copper fingers to face F.Cu. A top-contact connector could accept a contacts-up return if its opening, pin order and land pattern suit the registered assembly. A correctly indexed adapter or carrier can address pin order and reach once the flex and key-stack clearances are known. There is no verified J62-only board change for this pose.

- **First-article connector fit.** Newhaven's CTP tongue is nominally compatible with the recommended Molex. Check the sample's tongue width, thickness, exposed finger length and seating depth. Newhaven's width tolerance reaches 6.90 mm versus the Molex recommendation's 6.95 mm lower bound, and its exposed length callout of 2.85 ± 0.30 mm reaches below Molex's 2.70 mm recommended minimum. Check that the TFT tongue seats fully at the Hirose latch as well. [Molex SD-52271-036, sheet 2](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/522/52271/522710779_sd.pdf) · [Newhaven Rev 4, PDF p. 4](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf)

## Pad-by-pad mapping

The intended pin columns give the electrical target. The last two columns project the screen-facing pin order onto the pad row if the tongue is centred laterally. The simple return leaves the contacts facing up, so these are geometric projections. Neither projection is an electrical mate at the installed bottom-contact sockets. At J62 the tongue is also laterally displaced. [J62 audit](j62-pad-map.csv) · [J61 audit](j61-pad-map.csv)

### J62 touch

| Board pad | Board net | Intended pin and signal | Projected pin | Projected signal |
|---:|---|---|---:|---|
| 1 | `+3V3` | 1 VDD | 1 | VDD |
| 2 | `GND` | 2 VSS | 2 | VSS |
| 3 | `/CTRL_SCL` | 3 SCL | 3 | SCL |
| 4 | `/CTRL_SDA` | 4 SDA | 4 | SDA |
| 5 | Open | 5 /INT | 5 | /INT |
| 6 | `/LCD_RESET_N` | 6 /RESET | 6 | /RESET |

### J61 TFT

| Board pad | Board net | Intended pin and signal | Projected pin | Projected signal |
|---:|---|---|---:|---|
| 1 | `LCD_LED_K` | 1 LED_K | 40 | NC(YU) |
| 2 | `LCD_LED_A` | 2 LED_A | 39 | NC(XL) |
| 3 | Open | 3 NC | 38 | NC(YD) |
| 4 | `GND` | 4 VSS | 37 | NC(XR) |
| 5 | `LCD_TFT_VDD` | 5 VDD | 36 | NC |
| 6 | Open | 6 NC | 35 | LANSEL |
| 7 | Open | 7 CSX | 34 | IM0 |
| 8 | Open | 8 DCX | 33 | IM1 |
| 9 | Open | 9 SCL | 32 | T_IM |
| 10 | Open | 10 SDA | 31 | HOUT |
| 11 | Open | 11 NC | 30 | VOUT |
| 12 | `GND` | 12 VSS | 29 | RESX |
| 13 | `/DSI_DATAP0` | 13 DSI_D0P | 28 | NC |
| 14 | `/DSI_DATAN0` | 14 DSI_D0N | 27 | VSS |
| 15 | `GND` | 15 VSS | 26 | DSI_D3N |
| 16 | `/DSI_DATAP1` | 16 DSI_D1P | 25 | DSI_D3P |
| 17 | `/DSI_DATAN1` | 17 DSI_D1N | 24 | VSS |
| 18 | `GND` | 18 VSS | 23 | DSI_D2N |
| 19 | `/DSI_CLKP` | 19 DSI_CP | 22 | DSI_D2P |
| 20 | `/DSI_CLKN` | 20 DSI_CN | 21 | VSS |
| 21 | `GND` | 21 VSS | 20 | DSI_CN |
| 22 | `GND` | 22 DSI_D2P | 19 | DSI_CP |
| 23 | `GND` | 23 DSI_D2N | 18 | VSS |
| 24 | `GND` | 24 VSS | 17 | DSI_D1N |
| 25 | `GND` | 25 DSI_D3P | 16 | DSI_D1P |
| 26 | `GND` | 26 DSI_D3N | 15 | VSS |
| 27 | `GND` | 27 VSS | 14 | DSI_D0N |
| 28 | Open | 28 NC | 13 | DSI_D0P |
| 29 | `/LCD_RESET_N` | 29 RESX | 12 | VSS |
| 30 | Open | 30 VOUT | 11 | NC |
| 31 | Open | 31 HOUT | 10 | SDA |
| 32 | `GND` | 32 T_IM | 9 | SCL |
| 33 | `LCD_TFT_VDD` | 33 IM1 | 8 | DCX |
| 34 | `GND` | 34 IM0 | 7 | CSX |
| 35 | `GND` | 35 LANSEL | 6 | NC |
| 36 | Open | 36 NC | 5 | VDD |
| 37 | Open | 37 NC(XR) | 4 | VSS |
| 38 | Open | 38 NC(YD) | 3 | NC |
| 39 | Open | 39 NC(XL) | 2 | LED_A |
| 40 | Open | 40 NC(YU) | 1 | LED_K |

Grounded DSI lanes 2 and 3 and the interface straps on 32–35 are intentional for the board's two-lane configuration. Newhaven lists the pin functions on PDF page 5 and the two-lane wiring example on PDF page 7. [Newhaven Rev 4, PDF pp. 5–7](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf)

## Verification and required sample evidence

- KiCad **10.0.5** `pcb drc --severity-all --schematic-parity` reported **0 violations, 0 unconnected items, 0 parity findings**. `sch erc --severity-all` reported **0 violations**. Reports retain the project's existing severity settings. [DRC](drc.json) · [ERC](erc.json)
- The Python audit read all 46 signal pads through KiCad's board API and confirmed 232 model assignments for the 232 physical footprints. J62 uses the TE proxy described above. [Native KiCad close-up](j61-j62-pcb.png) · [3D view of the panel and tongue projections](j62-touch-flex-path.png)
- PCB SHA-256 `83d9ef3a2d24d9e2ef69e20ef001db112407a5af07db9ad660efe9b6ab77bee1` matches the starting board and the current fabrication package's recorded hash. The package was not regenerated. No footprint, position, rotation, pad number, copper, zone or placement CSV changed. The finding applies to panel assembly and bring-up.
- **Dry fit with power disconnected.** Hold the glass facing outward over U1, with its flexes toward the keys. Record the panel left X and exit Y relative to the PCB, rear-face Z above F.Cu, and each tongue's centre and pin-1 end at the candidate slot. Check the tightest inside bend radius, latch sweep, access and any strain over the actual keys and U1. If a tail cannot seat contacts-down at the current connector, record the face and direction it naturally presents so a connector or adapter can be specified against that geometry.
- **Unpowered continuity.** Use the actual connectors or matching breakout coupons in the dry-fit orientation. Identify CTP pin 2 from its ground plane or a confirmed ground test point and verify each of the six positions end to end. If the IC-side traces are inaccessible, verify connector solder-tail to known finger position on the breakout and transfer that indexed orientation to the marked panel tongue. Confirm +3V3 reaches CTP pin 1, GND reaches pin 2, SCL/SDA reach pins 3/4 and reset reaches pin 6. Confirm TFT pin 1 goes to J61 pad 1, TFT pin 40 goes to J61 pad 40, and verify the TFT rail, ground, backlight and reset assignments before applying power. Verify J61.1 to TFT pin 1 LED_K, J61.2 to pin 2 LED_A, J61.4 to pin 4 VSS, J61.5 to pin 5 VDD and J61.29 to pin 29 RESX. Perform these checks on the final folded or adapted assembly before panel power-up.

