# External data SPI NOR — review only

No production chip, footprint assignment, GPIO reservation, partition or firmware change is authorised by these files. The production storage sheet remains empty of physical storage endpoints after microSD removal. Keep the existing module16MiB boot flash.

Start with the engineering report (archive reference `../../../docs/storage-architecture-revision.md`). Open `spi-nor-review.kicad_sch` in KiCad10 or its PDF. U401 is the exact proposed **W25Q512JVEIM**, X401 is a nonphysical interface to existing U1 pads, and `pin-net.csv` / `module-connections.csv` define all proposed connections. Review references are deliberately separate from production references. `spi-review.kicad_sym` is a project-created pin-checked symbol, not a Winbond-supplied ECAD model. Standard Package_SON footprint assignment exists only on this review sheet.

The proposal uses SPI2, standardSPI20MHz initially, on GPIO12 CLK /13 MOSI /53 MISO /34 CS, powered from regulated3.3V. GPIO34's10k pull-up deliberately samples HIGH at reset; designer acceptance and actual module/eFuse confirmation are mandatory. No VO4 GPIO39–48 or module boot-memory pins are used. Three10k pulls, three33R initial SI-tuning resistors and100nF+1uF local bypass are included. Exact passive procurement and stencil/mounted-height review remain open.

Approval must cover the **exact device, land, signal/power connections, GPIO34 strap policy and passives** in the report before anything is integrated. Native ERC/land checks do not qualify physical sequencing, SI, flash timing or data-loss resilience. Rev1 remains DESIGN IN PROGRESS; PCB unchanged and charging disabled.
