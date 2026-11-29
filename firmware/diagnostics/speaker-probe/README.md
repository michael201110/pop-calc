# Standalone speaker probe

This ESP32-P4 bench image drives the MAX98357A on the audited Rev1 and thin pop!calc boards. At boot it drives GPIO42 low and checks the pad readback. The exact command `speaker test` over USB Serial/JTAG plays one softly ramped 2 kHz tone for 100 ms. The peak PCM value is one eighth of full scale. The probe sends the same signal in both 16-bit I²S slots at 16 kHz and lowers GPIO42 before stopping the clocks. Reset the unit to run another tone.

The workstation build targets ESP32-P4 v3.1–v3.99 and 16 MB flash. [Rev3 speaker image](../../validation/target-images/popcalc-rev3-speaker-probe.zip) · [Build evidence](../../validation/speaker-probe-rev3.json)

Use the [speaker assembly and acceptance steps](../../../hardware/docs/speaker-prototype.md) to check the harness, power path and headroom. With the verified 8 Ω speaker attached to both J64 pins, listen for a single brief tone and verify shutdown on the bench. Keep JP1 open and leave the battery, display and motor disconnected for this probe.

## Build the Rev3 image

Start an [ESP-IDF 6.1 shell](../../docs/build.md), open this project directory and run the following build. Match the measured silicon revision and flash capacity before deploying the resulting image.

```powershell
$probeBuild = Join-Path $env:TEMP 'popcalc-speaker-probe-rev3'
$rev3Defaults = (Resolve-Path '../../sdkconfig.rev3').Path
idf.py -B $probeBuild -D IDF_TARGET=esp32p4 -D "SDKCONFIG=$probeBuild/sdkconfig" -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;$rev3Defaults" build
```

The probe shares the tone routine with the optional calculator diagnostics. Keep it separate from exam operation. Confirm the physical supply, I²S levels and acoustic response on the assembled board. [MAX98357A data sheet](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf) · [ESP-IDF I²S driver](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/i2s.html)
