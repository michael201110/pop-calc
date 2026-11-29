# Stock Waveshare camera with a moving socket

The camera is Waveshare RPi FPC Camera (B), SKU 20869, with an OV5647 sensor and a factory-integrated 35 × 16 mm flex assembly. Keep the original camera and tongue together. The registered assembly measures 10.75 mm of free length behind the populated section. [Waveshare camera specification](https://www.waveshare.com/rpi-fpc-camera-b.htm)

[Camera extension supplier request](../../camera-flex-thin/README.md) · [RFQ ZIP](../../camera-flex-thin-quote.zip)

## Moving connection

The 8 mm camera travel moves the flex root from KiCad Y47.35 to Y39.35. The original ribbon ends at Y58.10 and Y50.10 respectively. The earlier board-mounted socket opens at Y55.50. When deployed, there is a 5.40 mm gap to the mouth and 8.75 mm to the insertion seat. The fixed socket also faces the return direction. Even with a straight, forward-facing socket moved toward the camera, the retracted root is already 0.95 mm beyond the latest mouth position the deployed stock tail can reach at full insertion.

For the slim case, put a 15-way site on the carriage and mate the unmodified camera tongue there. A separate rolling flex runs from this site to the thin PCB's J60 solder lands and absorbs the motion. The squarely seated stock ribbon, moving socket and spine travel together. This is a CAD-qualified interconnect candidate for physical development.

| Interface | Nominal fit geometry |
|---|---|
| Moving connector | Amphenol HFW15R-1STE1H1LF envelope, 17.6 mm nominal width, 5.5 mm drawing depth and 1.9 mm nominal height. The screen uses the 17.8 × 5.6 × 2.0 mm envelope. |
| Camera tongue | 1 mm pitch. X119.50 mm center. Use 3.70 mm nominal full insertion. The connector opening follows the stock tongue at Y54.40 mm retracted and Y46.40 mm deployed. |
| Stiffened launch | X110.45 to 128.55 mm. Top near Z1.959 mm. The CAD assumes a 0.92 mm slot datum above the mounting plane. Check actual contact height and tongue thickness before committing the stiffener. |
| Moving support | 10.00 mm wide insulating spine, nominal Z4.20 to Z4.42 mm. The mounting lap registers against the moving cap. Reserve a recessed adhesive lap on the cap and a second saddle or thin retention tab on the socket side. Provide cartridge retention that keeps cable loads off the OEM tongue. |
| Rolling extension | 33.50 mm developed length along the Y/Z datum, plus the stiffened launch. The neutral radius is 2.45 mm at the rolling bend. The 8.50 mm flex neck shifts 6.20 mm inboard around the PCB parts. Route the motor leads downstream of the roll. |
| Fixed termination | 15 J60 lands at X120.60 mm center, Y48.65 mm cable-tip datum, Z1.1342 mm cable center. Provide stationary strain relief after soldering the extension. |

[Amphenol HFW15R connector](https://www.amphenol-cs.com/product/hfw15r1ste1h1lf.html) · [Connector and mating drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10149903.pdf) · [Thin PCB details](../thin-redesign/README.md)

## Fit results and models

The V6 inset assembly clears the stock ribbon, moving socket and support, and rolling extension at 17 positions spaced 0.50 mm apart. The rolling extension has **0.20 mm nominal clearance** below the display glass. The two rerouted motor leads run around the lower edge of the loop and have modeled lengths of 41.15 and 43.64 mm before termination and strain relief allowances. The support includes an intentional lap where it joins the moving cap.

![Stock tongue and rolling flex in both camera positions](camera-travel.svg)

All STEP files use millimetres, with X equal to KiCad X, Y equal to negative KiCad Y, and Z measured from the PCB's rear datum. Import the parts at their original coordinates. The JSON includes the flex stations at all 17 camera positions, material envelopes, pin mapping and the SHA-256 for the case and PCB used in the check. [Fit data](fit-evidence.json)

| Model | Retracted | Deployed |
|---|---|---|
| Socket, stiffener and carriage spine | [0 mm STEP](socket-spine-0mm.step) | [8 mm STEP](socket-spine-8mm.step) |
| Rolling extension | [0 mm STEP](rolling-extension-0mm.step) | [8 mm STEP](rolling-extension-8mm.step) |
| Stationary motor leads | [STEP](routed-motor-leads.step) | Same wires |

## Electrical connections

The modeled HFW15R-1STE1H1LF is a bottom-contact, tin-plated non-ZIF socket. Its drawing specifies a 0.30 ± 0.05 mm mating tongue. Check contact face and plating on the actual Waveshare sample and choose a matching option. Repeat the fit if the connector geometry changes. Provide positive retention for the connector and the fully seated tongue. The moving socket points toward the camera, so route by verified continuity and annotate pin 1 on both surfaces. Carry the three CSI pairs over the supplier's agreed 100 Ω differential stack and maintain the signal return path through the moving connector and fixed landing. [Amphenol connector specification](https://www.amphenol-cs.com/product/hfw15r1ste1h1lf.html)

| J60 pin | Signal |
|---:|---|
| 1 | GND |
| 2, 3 | CSI data lane 0 −, + |
| 4 | GND |
| 5, 6 | CSI data lane 1 −, + |
| 7 | GND |
| 8, 9 | CSI clock −, + |
| 10 | GND |
| 11 | Camera enable |
| 12 | Open |
| 13, 14 | Camera I²C SCL, SDA |
| 15 | Switched 3.3 V |

J60 pin 12 is open on the current PCB. Raspberry Pi's OV5647 overlay describes a fixed 25 MHz sensor clock, while Espressif publishes 24 MHz profiles. Waveshare's public product page specifies the sensor and host compatibility. Confirm the actual module's clock source and frequency, pin 12 function, and operating profile at the stationary bench before approving the final cable layout. [Raspberry Pi OV5647 overlay](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/arch/arm/boot/dts/overlays/ov5647-overlay.dts) · [Espressif OV5647 profile definitions](https://github.com/espressif/esp-video-components/blob/master/esp_cam_sensor/sensors/ov5647/ov5647.c)

## Physical acceptance

1. Begin with the stock camera and the audited Rev1 socket on an open bench. Check the conductive face and pin continuity before applying power. Verify the switched camera rail, sensor identity and OV5647 capture with motion disabled. [Espressif camera sensor component](https://components.espressif.com/components/espressif/esp_cam_sensor)
2. Confirm mating height, tongue thickness, insertion depth, plating, fully seated access and separate positive retention in the proposed carriage. Check the support bond and stationary strain relief, then measure the flex and glass stack in the assembled case. The RFQ gives the preliminary flat profile, installed models and electrical interfaces for the fabricator's stackup and copper layout.
3. Perform slow hand cycles first with the display installed. Verify clearance at both stops and throughout travel, then run 8 mm motor cycles at the installed bend radius while monitoring cable continuity, CSI errors, Hall endpoints and the motor leads. Recheck glass and cable surfaces for rub marks.

[Baseline mechanical registration](../camera-screen-fit/FIT.md) · [V6 inset case](../../mechanical/print-v6-inset-caps/README.md)
