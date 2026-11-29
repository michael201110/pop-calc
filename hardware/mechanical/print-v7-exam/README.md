# Slim enclosure with a front-facing exam indicator

The 14.52 mm inset-cap case carries a square-lettered pop!calc wordmark above the screen. A straight light guide brings D50 to the marked exam window between the speaker grille and the camera.

[Fusion case archive](cad/popcalc-v7-exam-case.f3d) · [Complete editable case STEP](cad/popcalc-v7-exam-case.step) · [Editable sleeve STEP](cad/sleeve-with-exam-port.step) · [Light guide gauge STEP](cad/light-guide-gauge.step) · [OrcaSlicer projects](orca-plates) · [Clearance report](exam-optics-checks.json)

[Offline 3D viewer](exam-window-case.html) · [Assembled case](finished-assembly.png) · [Exam window detail](exam-window-detail.png)

- The wordmark measures 11.75 × 4.00 mm and is recessed 0.24 mm for a light paint fill. For a sleeve you have already printed, use the 1:1 vector as a decal or stencil. Print the artwork at actual size. [Wordmark SVG](popcalc-wordmark.svg) · [Full-scale legend sheet](key-legends-1to1.svg)
- Use the [inset-cap assembly sequence](../print-v6-inset-caps/README.md). Print the PETG sleeve on its long spine. The print includes the breakaway ribs, permanent PCB guides and a reinforced optical bore. Install the battery only after its own qualification.
- Cut a clear 1.75 mm rod to the 6.52 mm CAD gauge length. Start with flat, polished ends. Fit it from the front after the PCB is seated. Check with power disconnected that the outer face sits flush and the inner face stops above D50. Secure the guide at the collar. Remove the guide before sliding the PCB out.
- The pill wake button extends 1.18 mm beyond the sleeve in the nominal CAD assembly. Check its return and press travel after cleaning the printed pocket. [Fit report](../../validation/single-sided-20261129/README.md)
- Follow the [exam-mode hardware check](../../docs/exam-mode-hardware.md) for polarity, pulse visibility, service state, reset and power-loss behavior. Record visibility under representative desk lighting and viewing angles. Successful CAD fit and slicing precede this physical check.

Use the [thin main board with D50 at X96.60, Y26.50](../../fabrication/thin-main-first-article/README.md) and the [slim display flex](../../display-flex-thin/README.md). The [populated board STEP](../../validation/thin-redesign/fit/popcalc-thin-main-top-bar.step) uses the KiCad datum. To register it in the case STEP, translate by X −97.80 mm and Y +105.00 mm. Fit the blank top first. If fitting the camera, use the [stock Waveshare tail architecture and qualification](../../validation/stock-camera/README.md).
