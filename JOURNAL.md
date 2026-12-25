---
title: "pop!calc"
github: "[michael201110/pop-calc: Handheld scientific calculator powered by an ESP32-P4 and C6](https://github.com/michael201110/pop-calc)"
description: "ESP32-P4 + C6 powered pocket scientific calculator with a pop-up camera and high-resolution LCD display"
created_at: "2026-12-21"
total_time: "27h 36m"
---

# December 21, 2026: Create first revision of mainboard PCB + camera extender PCB
<!-- fabricate:entry 7264 -->

I used Codex to recommend the ideal components for what my calculator needs, such as the speaker amp, battery charger etc. then connected them using schematics from datasheets and common sense.
Afterwards I placed all of the components in groups based on schematic pages, and then used FreeRouting to create a first draft that I would go on to improve later.
This is my second time creating the PCB (hence the speed) as most of the research stage had already been done, however I did end up swapping the battery connector to JST PH
Schematics did get messy after going from KiCad 9 to 10 but work fine

![](https://fabricate.hackclub-assets.com/12f5910ca812d9f85da65ba3babfa65a7b82f89350c1f190b88c0a64de590843/image-png/image.png)
![](https://fabricate.hackclub-assets.com/af44d64941bf97529d3006ea81e6b67e4dd9c0aaf93cb00aea344e099d6d25da/image-png/image.png)
![](https://fabricate.hackclub-assets.com/5741291a2456c5a5042e727e7669d30e20cbdeafa824c9ee7076337565c168c2/image-png/image.png)
![](https://fabricate.hackclub-assets.com/a94fa49dbeebff0fde4d0a6adddf702e487424ccb60e0b9ce5210087d6f2efef/image-png/image.png)
![](https://fabricate.hackclub-assets.com/1b4616921aed58efe62ed525585126da5194e11c79b42e42eed59093d259a99a/image-png/image.png)
![](https://fabricate.hackclub-assets.com/234a3fd8ad919719f31b1a943db2598497b003aeceaff4991d22321e1f198e5c/image-png/image.png)
![](https://fabricate.hackclub-assets.com/5f221d106a552e76c48eb1e19879a8f402aff56d4cc75de8916738b0ad111f2e/image-png/image.png)
![](https://fabricate.hackclub-assets.com/4fb2b5aef0d4f2d775657fcb62db297ab93e6839b71c7feb756085885bec5b87/image-png/image.png)

**Total time spent: 6h**

# December 21, 2026 (entry 2): Created V1 Fusion 360 document
<!-- fabricate:entry 7280 -->

Mainly building a viable enclosure around a .step of the PCB from KiCad
Designed to be fully 3D printable at home
Most difficult part was definitely the lead screw mechanism for the pop up camera, otherwise I would call this successful

![](https://fabricate.hackclub-assets.com/791009aeae542ef8786de33c31c1912bbbc6d7eaf061f66e32d4b5e9fa848e99/image-png/image.png)

![](https://fabricate.hackclub-assets.com/fb580df886daa600e0be465f837dccb6edba9c56c9aef2c8694027103f821b83/video-mp4/2026-12-21%2018-20-33.mp4)

**Total time spent: 4h**

# December 22, 2026: Built version 1 calcultor firmware
<!-- fabricate:entry 7362 -->

I started by laying out how I wanted the firmware to look in HTML/CSS, then ported it over to C++ for the ESP-32 P4 and ESP32-C6
First I created a barebones implementation of every app I would need on the calculator (most difficult was 3D graphs for sure)
I used ESP-IDF to pull screenshots of the firmware at work to optimise the UI and tried to go for a glassmorphic type of design but got carried away with a 3D startup animation ;-;
No sounds yet, hoping to add a startup sound later today
![](https://fabricate.hackclub-assets.com/928a22cbda7fa3a528269bff4d44db0c7056ce9fd64b3bf44f11cc7157d4640c/image-png/image.png)
![](https://fabricate.hackclub-assets.com/804ede5433626fece07ad55052bbc59b9be1c25ad5f29d3fec1eb28b2985d662/image-png/image.png)

![](https://fabricate.hackclub-assets.com/30402455a13d8b4fcc9b65530b08d527ff5e3b8f760b1eaef79b7783e321837a/image-png/popcalc-cycles-hero.png)
![](https://fabricate.hackclub-assets.com/550e7fe97d93b44278268764199508344eec6159253fdf9dfb2dc75e6f20eb9f/image-png/image.png)
![](https://fabricate.hackclub-assets.com/17df5b53d4186c3ee597f8fdcffe46eebbb03a9a1b95c44344c10a3c198d3c78/image-png/image.png)
![](https://fabricate.hackclub-assets.com/5abec5d8d4f988d595f3325f0a5ce556393ba716d1ef6ccf53e0f334a70789be/image-png/image.png)
![](https://fabricate.hackclub-assets.com/f7b720adf42003ea951a595c3eb56ee4de08cacd1616fd68cb5ea3b556b959de/image-png/image.png)

**Total time spent: 5h 30m**

# December 22, 2026 (entry 2): Created the firmware preview on GitHub Pages
<!-- fabricate:entry 7368 -->

Used Three.JS and WebGL 2 to create a live firmware demo (WebAssembly) running on the actual calculator, complete with clickable keys and a cosmetic (not too accurate) animated pop-up camera
No sound, camera feed or WiFi simulated yet, those come later
Also added a BOM.md with all the parts chosen so far

![](https://fabricate.hackclub-assets.com/78919dc23af91b609ec9abbd9b7b2d624687fa3d73ace753ab52463daf022417/image-png/image.png)
![](https://fabricate.hackclub-assets.com/334e829ee6e6409e91025e43601e34ab238c572f0dfdbaf0b512e8389fe75526/video-mp4/popcalc-voxel-startup-3-seconds.mp4)

**Total time spent: 2h**

# December 22, 2026 (entry 3): Added AI tutor to firmware + fixed compression artifacts
<!-- fabricate:entry 7370 -->

In this pass I added a temporary AI tutor app to the Home screen. This uses Puter's hosted AI for now before I sort out a proper API endpoint for the tutor to run off of
Also manually fixed some artifacts caused by reducing vertex precision on the Pages model to reduce model size
![](https://fabricate.hackclub-assets.com/286cc4cc4e67783afe220dac95eff55dc723108746eba7ad6157a4990dfaf26a/image-png/image.png)

![](https://fabricate.hackclub-assets.com/cd504cc49b1b97193253a8888474416447fea42b8bc78a90128d215b6e2cf2a6/image-png/image.png)
![](https://fabricate.hackclub-assets.com/473563c45411299455900a1b491d2877ba4b7b29cf953ab893d08da15f48daf3/image-png/image.png)

**Total time spent: 30m**

# December 22, 2026 (entry 4): Commit pop!calc.step to the repo
<!-- fabricate:entry 7371 -->

![](https://fabricate.hackclub-assets.com/72d7aea2e112b00e3572cd146a1a14c606448a880744ec93779384dcdfd713d3/image-png/image.png)
self-explanatory self-explanatory self-explanatory self-explanatory self-explanatory self-explanatory self-explanatory self-explanatory self-explanatory

**Total time spent: 6m**

# December 22, 2026 (entry 5): Optimising Fusion model
<!-- fabricate:entry 7382 -->

Did some more work on the CAD model of the calculator: how the PCB is attached to the case, finalising the pop-up camera (guide rods/brass insert) and updating the PCB to the newest KiCad model
Also updated .step on github
Laptop crashed hence 3 hours
![](https://fabricate.hackclub-assets.com/7066dd8190d099e751d67c4a9bc0af474f246750edaf9b7ae0854f633bf5eeff/image-png/image.png)

![](https://fabricate.hackclub-assets.com/9308aa083b97f4fd4677f079cfd6bb564eabff42e937267878c88e5ac2d8e28e/image-png/image.png)
![](https://fabricate.hackclub-assets.com/26b050a16a4e794ff56360a10cde934bc2c15ac3621e79b332b2c99d1834b0c7/image-png/image.png)
![](https://fabricate.hackclub-assets.com/33f65f3c508467095ec91adb8222953c085cc4c9942c297edd70b89a19e6622c/image-png/image.png)

**Total time spent: 3h**

# December 23, 2026: Improved README.md
<!-- fabricate:entry 7521 -->

Since 2010, technology in consumer hardware has improved drastically, especially in PCs and smartphones. In less than two decades, we have seen new display technologies, CPUs with processing speeds orders of magnitude faster than their predecessors, and AI go from an expensive field of research to an inexpensive, useful tool for the masses. Yet almost none of this technology has made its way to the humble calculator.

pop!calc is my vision of what a modern calculator should be - a reliable tool that not only does the math but helps you to do it yourself. It features a high resolution 480x854 display - higher than premium graphing calculators such as the TI-84 Evo and Casio CG100 - a powerful, dual-core ESP32-P4 SoC that surpasses almost every calculator on the market today, and a pop-up HD camera so you can give visual input directly to an AI tutor instead of typing complex sums yourself.

![](https://fabricate.hackclub-assets.com/0795c907dc9f4450d2d613c30871fbf7c34760e25cf6cc27bddd06874bcf1f68/image-jpeg/Screenshot_20261223_140611_com.github.android.jpg)

**Total time spent: 30m**

# December 23, 2026 (entry 2): Finalising BOM
<!-- fabricate:entry 7537 -->

Created a dedicated BOM.csv file on github complete with all parts needed (other than 3d printing which i will do myself) and

![](https://fabricate.hackclub-assets.com/313318ed1276a18f870b00fcf7b9e10ea625acfdb861beacc2b46feae7b4da5c/image-png/image.png)
 shipping costs ahead of design review

**Total time spent: 2h**

# December 24, 2026: Improved firmware demo mobile UX
<!-- fabricate:entry 7676 -->

Several bug fixes including
- buggy webgl anti-aliasing
- smaller legends corrupted by compression again
- pixelation on mobile (reduced render scale)
- Puter AI not connecting randomly

![](https://fabricate.hackclub-assets.com/75f1f8bc81c30781c1eb9b33e10fcb59d757cc607bc58d3c6961da8ed7e3283f/image-png/IMG_0087.png)

**Total time spent: 2h**

# December 25, 2026: Fixed charging on pcb
<!-- fabricate:entry 7746 -->

Rerouted TS pin so it could actually charge without a transistor
Used free routing to draw first traces then optimised them afterwards, PCB should be done now

![](https://fabricate.hackclub-assets.com/8bf26a3db2788f1e33d79c1aea552bffbc2bc3996ccf48e3654833ef8a502184/image-png/codex-remote-image-74CAF2A3-722D-4707-BE4F-8701EC38D7DB.png)
![](https://fabricate.hackclub-assets.com/d8cdf94e8a20873399f0009380ea81b7797654f58c348979e3ad00395e8d20a3/image-png/codex-remote-image-C085B631-532C-4CAF-905A-C57F3E0D5697.png)

**Total time spent: 2h**
