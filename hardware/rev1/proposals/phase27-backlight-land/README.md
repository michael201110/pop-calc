# Bourns backlight land review

**UNAPPROVED component/library proposal.** No production symbol, BOM, PCB or global library table is changed. This isolated `.pretty` library is ready for review/import if the exact inductor is approved. It is for **SRN5040TA**, not the differently landedSRN5040TA-P family.

The actual Bourns product-dimension/recommended-layout figure was rendered and visually inspected. Each pad is1.5mm acrossX and4.2mm alongY;2.1mm is the **inner gap**, giving3.6mm centre pitch and5.1mm outer copper span. The manufacturer does not number terminals; KiCad1left/2right is a two-terminal-coil convention, not a claimed winding-start identification. Fab graphics show a rectangular nominal body envelope, not a detailed housing model. No3D model is supplied.

For220M the figure's150M..101K group specifies nominal3.8mm height with±0.2mm tolerance: reserve **4.0mm maximum**, not3.9mm. XY4.95±0.2mm gives5.15mm maximum body envelope. The5.65mm courtyard gives0.25mm from maximum body envelope to courtyard line centre; that review margin and all paste/mask/process rules need fabrication review. Electrical table Irms1.50A/Isat1.62A is **typical**, not a guaranteed full-temperature current limit. Inductor selection/loop/current/thermal suitability remains unqualified.

Reproduce native KiCad10 loading, numbered copper measurements and SVG export:

```text
python hardware/tools/phase27_backlight_land.py
```

The exact official source must exist at `D:/popcalc-offload/phase27-backlight-land/SRN5040TA.pdf`, SHA256`cac61fedd09c62c749f69df447921e9419e26cb3daf446d559d570604f54b3e3`. Source: [Bourns datasheet](https://www.bourns.com/docs/product-datasheets/SRN5040TA.pdf), physicalpage1. Rendered drawing, actual native checks, command receipts, SVG and inspected PNG remain onD: to conserve laptop space. Native tool checks the current23 protected production hashes before/after. No board is created or saved by this tool.

Initial SVG invocation with a single footprint path failed; library-directory/footprint-name invocation is required here. KiCad then returned0 despite reporting failure because its output directory did not exist. The tool now creates that directory and checks both error text and the actual SVG. Failed receipt is retained. SystemPython lackedCairoSVG; the existing bundledNode/Sharp runtime rendered the successful native SVG without installing packages or changing global configuration. No physical test or manufacturing release is implied.
