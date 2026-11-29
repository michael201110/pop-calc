# pop!calc fit clearance prototype

25 November 2026 · [Offline assembly viewer](popcalc-camera-screen-fit.html) · [Archived KiCad prototype](../../../docs/kicad-history.md#fit-and-display-prototypes) · [Measured geometry](fit-check.json)

The revised assembly clears the three reported interferences in CAD. The archived prototype contains the main-board changes for this fit study. The camera motion check sampled every 0.5 mm from 0 to 8 mm. The display and camera mounting positions, board outline and Hall sensor locations use the audited assembly datum.

| Interference | Applied design change | CAD result |
|---|---|---|
| Integrated camera ribbon could not reach J60 | Replaced the stock envelope with a 34.5 mm free-tail rolling loop. The rising section starts after the fixed chassis exit. Rerouted the J63 motor leads toward the keys, outside the loop. | The proposed flex reaches the seated J60 position with 3.35 mm of insertion. It clears the chassis, display, boards and wire routes at all 17 sampled camera positions. |
| Camera motor touched J60 | Moved J60 from X 119.40 to X 120.60 mm at Y 49.50 mm and reworked the local CSI and camera-support copper. | 1.10 mm nominal separation along X between the motor and the specified connector housing. |
| Display host flex hit F1 and entered the keycap space | Rotated F1 to 0° at X 82.10, Y 83.85 mm and reworked the fuse and NTC escapes. Raised the first-row cap undersides. The guided SW3 stem actuates the existing switch through a thin insulated offset lever. | At least 0.38 mm of nominal fore-aft gap to F1. The display flex clears the modeled first-row caps, stems and offset actuator at rest and fully pressed. |

## Camera cable and guide

For the V6 inset case and thin PCB, the [stock-camera fit study](../stock-camera/README.md) keeps the factory Waveshare tail and adds a moving socket and separate rolling extension. This page records the previous extended-tail prototype.

The Waveshare 20869 has a populated integral flex. Its stock 10.75 mm free section still appears in the viewer for comparison. Procurement or fabrication of a longer integral tail or a qualified equivalent camera-flex assembly is required for this design.

The candidate uses 34.5 mm of developed free length from the end of the populated area to the seated tip. The main tail envelope is 16.0 mm wide. Its flat pattern jogs 1.15 mm toward +X between 8 and 15 mm into the free tail. The rolling bend has a 2.45 mm centerline radius and the rise uses a 2.50 mm radius. The trial moving section is 0.12 mm thick. Model the fixed J60 tongue with the specified 1.00 mm contact pitch, 15 ways and 0.30 mm end thickness. Verify which face carries the contacts and continuity from the camera pinout to J60 before powering.

Keep the rising section after KiCad Y 46.15 mm and protect the loop from pinching. The vendor needs to approve the material, copper type, shielding and repeated bend radius. The loop has 0.67 mm nominal vertical clearance to the maximum-thickness panel. The tight moving radius is a design constraint. Validate a sample through the expected life cycle and test the full CSI link at speed. [Waveshare camera](https://www.waveshare.com/rpi-fpc-camera-b.htm) · [Amphenol J60 receptacle](https://www.amphenol-cs.com/product/sfw15r1ste1lf.html) · [Dynamic flex construction guidance](https://www.goldphoenixpcb.com/html/Support_Resource/arc_9289.html)

[Retracted camera flex STEP](prototype/camera-flex-0mm.step) · [Deployed camera flex STEP](prototype/camera-flex-8mm.step). Both use the KiCad board’s X/Z orientation and STEP Y equal to negative KiCad Y. The exports show the fitted envelope and do not define copper or the cable manufacturing drawing.

## Display ribbon and key motion

The original Omron connectors stay in their positions. The 23.23 mm tip-to-tip host loop preserves both modeled 4.50 mm reinforcement lengths, 20.50 mm overall width, the 0.50 mm pitch and 0.30 mm mating tongues. The loop has a 1.825 mm static centerline bend radius. Keep the DSI wiring pin n to pin n and confirm continuity and the 100 Ω differential target with the installed cable. [Omron connector and flex drawing](https://omronfs.omron.com/en_US/ecb/products/pdf/en-xf2m.pdf)

The top-row cap surfaces keep their 10 mm plan footprints. At full press the cap undersides sit 6.15 mm above front copper, leaving 0.83 mm above the nearby flexible ribbon. SW3 stays at X 90.80, Y 80.35 mm. Its 1.70 mm actuator stem sits at Y 83.85 mm under the same cap and returns to the switch over a 0.45 mm insulating lever. The nominal lever-to-flex gap at rest is 0.35 mm and the nominal offset stem-to-fold gap is 0.78 mm. Reserve a guided stem bore in the eventual enclosure and verify repeatable straight-line actuation, lever stiffness, return and overtravel. [SW3 actuator envelope STEP](prototype/SW3-offset-actuator.step) · [Panasonic switch geometry](https://industry.panasonic.com/ap/en/products/control/switch/light-touch/number/evp0afb65)

The centered Focus panel sits 6.00–6.20 mm behind the stepped PCB top edge and its face is 9.40 mm above front copper. The panel clears the camera by 3.07 mm vertically in their shared footprint. The Focus tail to adapter J2 uses the existing left fold with a 1.20 mm trial radius. Check the latch, contact face and 0.30 mm adapter-to-MCU stack margin with physical parts. [Focus panel specification](https://focuslcds.com/wp-content/uploads/2025/09/E30RA-I-MS550-N_Spec.pdf)

## PCB checks

The candidate passes KiCad DRC, ERC and schematic parity with zero reported violations and zero unconnected items. Only the F1 and J60 footprints move. The pad net assignments, board outline and DSI copper match the audited main board. The camera CSI traces stay on the front layer. The prototype planar pair mismatches are 0.016 mm for clock, 0.040 mm for data 0 and 0.209 mm for data 1. Mean pair lengths span 0.403 mm. Verify the 100 Ω stack and the longer camera interconnect on a first article. [KiCad DRC report](prototype/checks/drc.json) · [KiCad ERC report](prototype/checks/erc.json) · [Electrical change data](prototype/checks/pcb-delta.json) · [Espressif MIPI layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html#mipi)

## Rear battery fit

Select **Battery** in the viewer for the rear close-up. **Show 6.2 mm battery bay limit** overlays the planned depth envelope. The model uses the shortlisted LiPol LP525090 3,000 mAh cell at its catalog dimensions of **50 × 90 × 5.2 mm**. The measured clearances use a full rectangular envelope around that nominal pouch. [LiPol catalog dimensions](https://lipolbattery.com/Compact-Li-Po-Packs-for-Future-E-Mobility-LP903090.html) · [Project battery shortlist](../../docs/battery-selection.md)

| Fit dimension | Result |
|---|---:|
| Pouch to rear PCB face | 0.75 mm |
| Nominal thickness left in the 6.20 mm bay | 1.00 mm |
| Pouch to camera hardware in plan | 25.40 mm |
| Pouch to the PCB bottom edge in plan | 12.30 mm |
| Cable to the left PCB edge in plan | 0.66 mm inside the outline |

The pouch is at KiCad X 72.90–122.90 and Y 84.50–174.50 mm. The pouch, bay, mated J2 envelope and new wire paths clear the modeled board and camera hardware. The camera hardware was sampled at 17 positions. The **1.00 mm** is remaining nominal thickness budget. The nominal cell uses the full planned bay width and length. A finished-pack drawing is still needed for the pouch tolerances, protection circuit, exit and strain relief, retention and swelling space.

J2 uses a bottom-side JST ADH envelope with 1.90 mm mated height. The plug mates perpendicular to the rear PCB surface and its three leads turn under the connector, then enter the pack near the upper-left edge. Pin 1 is PACK_CONN_P, pin 2 is GND and pin 3 is PACK_NTC. The modeled lead paths are 27.9, 30.0 and 32.1 mm before termination and service allowances. The exit and bend are routing assumptions until the pack drawing and connector sample are available. [JST ADH drawing](https://www.jst-mfg.com/product/pdf/eng/eADH.pdf)

## Other installed geometry

- The three camera mount centers still match the routed PCB holes. At the endpoints the magnet remains 0.27 mm from the corresponding Hall sensor in plan. U12/GPIO52 is retracted and U13/GPIO51 is deployed. The camera uses the verified Fusion v2 magnet assembly. The separately named guide-refinements copy remains unavailable.
- The revised J63 leads measure about 39.8 and 41.1 mm on their modeled centerlines. Add allowance for the actual termination and strain relief. The J64 speaker leads are 15.6 and 12.5 mm before allowance. The highest modeled speaker gasket sits 0.23 mm below the maximum-thickness screen. [Speaker fit and tests](../../docs/speaker-prototype.md)
- The RF exit, speaker duct and USB-C service plug remain selectable. The enclosure must provide restraint, bend allowance, key guidance and plug access. No enclosure was used for the clearance tests.

The CAD and electrical checks support a prototype build. Material and cable sourcing, key guidance and a physical fit and cycle check are still required. The fit evidence reflects the earlier audited board. The native prototype STEP uses the KiCad socket proxies. The fit viewer uses the supplier dimensions for the J60 housing. [Current Rev1 fabrication package](../../fabrication/rev1-20261129-single-sided/RELEASE.md)

## Enclosure V4 and thickness study

26 November 2026 · [Flat Fusion enclosure](../../mechanical/fusion360/popcalc-wraparound-enclosure-v4-flat.f3d)

V4 puts the display and keypad on a single flat front plane. The wraparound sleeve is 18.62 mm deep with 1 mm walls. The provisional key tops bring the maximum retracted depth to 19.36 mm. The modeled enclosure clears 540 static envelopes and the camera at 17 points through its 8 mm stroke. The cap and guide check also clears the PCB and battery insertion envelopes. The model uses the 5.2 mm LP525090 pouch.

| Cell candidate | Nominal cell | Estimated flat body | Fit at this stage |
|---|---|---:|---|
| [LiPol LP415780](https://www.lipolbattery.com/LiPo-Battery-2023.html) | 57 × 80 × 4.1 mm, 3,000 mAh | 17.52 mm | CAD clears the PCB and routed J2 harness. Widen the guides. The lead exit can stay at the existing fore-aft position. |
| [LiPol LP356888](https://www.lipolbattery.com/lipoly-battery.html) | 68 × 88 × 3.5 mm, 3,000 mAh | 16.92 mm | CAD clears the PCB and J2 with the pouch starting 4.9 mm closer to the bottom cap. Widen the guides and adjust the pigtail. |

Both estimates retain the 0.75 mm board gap and 1 mm of nominal thickness allowance above the pouch dimension. Confirm maximum finished pack dimensions and discharge rating with the supplier. The modeled J2 pigtail reaches 5.24 mm behind the PCB, so an even thinner pouch would need a shallower lead route to recover the difference.

Lowering the Focus panel and speaker carrier by 0.35 mm clears the modeled rigid parts and leaves 0.32 mm over the camera ribbon. Combined with the 3.5 mm pouch this gives a 16.57 mm body target, pending flex folds, key travel and support design. For a larger redesign, route the rolling camera ribbon outside the LCD footprint, set the speaker beside the LCD, and integrate the display adapter into the main PCB. With those envelopes removed from the stack, a 1.5 mm LCD drop leaves 1.03 mm to the highest remaining modeled item, the J63 motor leads. New routing, mounts and final assembly clearance need validation.

## V5 thin redesign

The 15.42 mm prototype applies the thinner battery, lower display, revised camera ribbon and upper-bezel speaker layout. See the [thin redesign](../thin-redesign/README.md) for the editable Fusion and KiCad files, pin mapping and validation.
