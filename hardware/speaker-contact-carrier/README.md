# Seltech speaker contact carrier

The 0.60 mm two-layer carrier gives the Seltech CR1506L025YN8WPGDA springs two flat ENIG lands. The outline is 16.30 × 5.25 mm. The notch faces the top edge of the calculator and clears the modeled JST plug by 1.00 mm in plan along Y. Use the [KiCad project](popcalc-speaker-carrier.kicad_pro) or the [carrier Gerber ZIP](../fabrication/rev1-20261125-pcb-audit/popcalc-speaker-carrier-gerbers.zip).

| Connection | Carrier feature | KiCad X, Y |
|---|---|---|
| Main J64 pin 1, OUT+ | J2 pad marked + | 81.65, 30.65 mm |
| Main J64 pin 2, OUT− | J2 pad marked − | 83.35, 30.65 mm |
| Speaker contact on + side | J1 pad 1 | 75.55, 28.10 mm |
| Speaker contact on − side | J1 pad 2 | 89.45, 28.10 mm |

Use a short, paired two-wire JST SHR-02V-S-B pigtail with the S(S)H-003T-P0.2 terminals specified for the wire gauge. The two leads connect to the amplifier's bridge outputs. Hand-solder to J2, route toward the keys under the display, and strain-relieve the wires to the enclosure. Leave the 1.80 × 2.00 mm lands at J1 clean. Orient the spring row toward the keys and verify contact centers on the real part before securing it. [JST SH drawings and crimp contact table](https://www.jst-mfg.com/product/pdf/eng/eSH.pdf) · [Seltech spring land drawing, page 2](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/5971/CR1506L025YN8WP.pdf)

Start with the contact face +3.40 mm above main PCB front copper and the speaker rear +3.75 mm. The resulting 0.35 mm separation is a provisional preload setting. Use a spacer or adjustable clip so the measured spring travel, final height and compression can be set with actual parts. The PCB has no fastener holes. Support the carrier outside the exposed lands and the JST plug, and keep the gasket sealed to the front duct. Verify fit, electrical continuity under motion and enclosure tolerance on the first article. [Exact gasketed speaker drawing](https://www.micro-processor.com/parts-file/e1-cr1506l025yn8wpgda.pdf) · [Offline fit viewer](../validation/camera-screen-fit/popcalc-camera-screen-fit.html)
