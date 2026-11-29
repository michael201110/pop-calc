# Slim stock-camera extension RFQ

Quote a first-article run of the moving-to-fixed camera interconnect for the 14.52 mm pop!calc enclosure. The Waveshare RPi FPC Camera (B), SKU 20869, keeps its original populated flex and 15-way tongue. The moving end of the extension carries a small socket on a stiffened island. The fixed end is hand soldered to the thin PCB's J60 lands.

| File | Purpose |
|---|---|
| `interface.json` | Coordinate system, exact thin PCB pad map, provisional moving interface and fit requirements |
| `flat-profile.dxf` | Initial flat outline, regions for support and component fit, and registered main-board land references |
| `models/` | Installed retracted and deployed extension, moving socket supports and static motor-lead keep-out |
| `evidence/fit-evidence.json` | Source board and case hashes, nominal fit data for 17 positions, and modeled motor-lead paths |

## Layout request

1. Specify the connector from actual camera sample measurements or a Waveshare mating drawing. The CAD envelope uses a bottom-contact Amphenol HFW15R-1STE1H1LF. This is a tin-plated, side-entry, non-ZIF part. Confirm full seating, available insertion force, extraction access and a suitable positive tongue restraint. The manufacturer drawing shows contact finish options. Match the OEM tongue plating, confirm exact part availability, and review clearance with the supplier model if envelope dimensions change. [Amphenol part](https://www.amphenol-cs.com/product/hfw15r1ste1h1lf.html) · [Mating drawing and finish options](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10149903.pdf)
2. Confirm the stock conductive face, pin 1 and pin-to-signal mapping with a physical sample. The dimensions in `interface.json` are the actual thin board pad centers, with J60 pins 1 and 15 at KiCad X113.60 and X127.60. The moving site faces the camera. Specify the routed mapping by signal and include artwork views of both mating faces. Leave J60 pin 12 open pending module-specific confirmation.
3. Design the three MIPI CSI pairs for 100 Ω differential impedance with a continuous return path. Quote the actual stack and controlled strip/space, return geometry, pair skew, solder-joint transition and verification method. Keep vias, solder joints and hard coverlay ends out of the cyclic bend where practical. Check connector placement, J60 hand solder process and strain relief, including the 1.85 mm nominal overlap between the installed tongue and host lands.
4. Maintain the 0.12 mm modeled free-body thickness, 8.50 mm neck, 2.45 mm minimum neutral-axis dynamic radius and 8 mm travel. Confirm dynamic stack feasibility, support and retention, allowed material thickness tolerances, supplied worst-case minimum radius and rated cycle life. Return a 3D sample envelope and the plan for bending and electrical testing. The nominal glass gap is only 0.20 mm. Include connector, flex, stiffener, adhesive and restraint tolerances in the fit response.

`flat-profile.dxf` uses millimetres. X is transverse with zero at the moving socket centerline. Y is the developed longitudinal datum measured along the neutral path in the board Y/Z plane. The moving launch extends from Y−6.50 to 0. The fixed tip is at Y33.50 and X1.10. The neck jog is part of the developed outline. The fixed land and socket reference layers locate mating regions for layout review. The STEP models use absolute KiCad X, negative KiCad Y and height Z from the PCB's rear datum.

## Approval samples

Request a marked unpowered continuity sample, a dimensioned drawing of the exact assembly, and declared impedance and dynamic bend evidence. Check fit and clearance with glass installed at the entire stroke before applying motor power. Validate the original camera on the audited board with the motor disconnected and confirm OSC/XCLK source and frequency. Raspberry Pi configures its OV5647 profile for 25 MHz. Espressif lists 24 MHz modes. Establish the specific Waveshare module clock and the register profile that produces verified images. Check direction and Hall endpoints, then qualify motor cycling, live camera signal integrity and the wire guides. [Raspberry Pi OV5647 configuration](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/arch/arm/boot/dts/overlays/ov5647-overlay.dts) · [Espressif sensor profile source](https://github.com/espressif/esp-video-components/blob/master/esp_cam_sensor/sensors/ov5647/ov5647.c)

This RFQ defines geometry and electrical interfaces for supplier layout and sample qualification. Copper artwork, as-built tolerances, connector approval, physical test evidence and final production approval follow this technical quote.
