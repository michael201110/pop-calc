# Upper-bezel speaker assembly

Use the Seltech CR1506L025YN8WPGDA, 15 × 6 × 2.848 mm including the gasket, rated 8 Ω and 0.5 W. The thin assembly places the speaker to the left of the camera at KiCad X 75.00–90.00 mm and Y 22.90–28.90 mm. The speaker rear is at STEP Z 4.4642 mm and the nominal gasket face is at Z 7.3122 mm. Use the thin fit model for the installed height. [Seltech gasketed speaker drawing](https://www.micro-processor.com/parts-file/e1-cr1506l025yn8wpgda.pdf) · [Thin speaker assembly STEP](../validation/thin-redesign/fit/thin-speaker.step)

The carrier uses gold-plated spring lands and solder pads for the J64 pigtail. Orient its notch toward the top edge and set spring preload with the actual speaker and carrier fitted. Use part 15 from the V7 print kit to seal the front duct against the grille. Keep the seal and pigtail out of the display and camera paths. [Speaker contact carrier](../speaker-contact-carrier/README.md) · [V7 print kit](../mechanical/print-v7-exam/README.md)

## Wiring

| Function | Connection |
|---|---|
| Bit clock | U1 pad 67, GPIO39 to U14 pin 16 |
| Frame sync | U1 pad 68, GPIO40 to U14 pin 14 |
| PCM data | U1 pad 69, GPIO41 to U14 pin 1 |
| Enable | U1 pad 70, GPIO42 to U14 pin 4, low for mute |
| Speaker | J64 pin 1 OUT+, J64 pin 2 OUT− |
| Amplifier supply | Main +3V3, local 10 µF and 100 nF bypass |

U14 is MAX98357AETE+T in the manufacturer’s 16-pin TQFN land pattern. The open gain pin selects 9 dB. Its shutdown input has an internal pulldown. J64 is a right-angle JST SH header that carries the two differential output leads to the speaker carrier. Keep the harness short and paired. Both speaker wires connect to amplifier outputs. [Amplifier datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf) · [Land pattern](https://mds.analog.com/api/public/content/90-0031.pdf) · [JST SH drawing](https://www.jst-mfg.com/product/pdf/eng/eSH.pdf)

## Bench test

The standalone ESP32-P4 probe sends one softly ramped 100 ms tone after the command `speaker test` on USB Serial/JTAG. Use it after checking the 3.3 V supply, J64 continuity and the speaker spring compression. Check 16 kHz frame sync and 512 kHz bit clock at U14 and measure the speaker output differentially across J64 pins 1 and 2. Verify GPIO42 is low after the tone. [Standalone speaker probe](../../firmware/diagnostics/speaker-probe/README.md)

Record rail droop and acoustic response with the actual speaker, duct and enclosure installed. Check GPIO51 and GPIO52 at both Hall endpoints with the amplifier muted and during playback. Verify the same clearances through the full camera stroke. The tone build checks the firmware path. The first article provides the electrical and mechanical results.
