# pop!calc interactive 3D preview

A browser 3D view of the pop!calc V7 mechanical assembly with the KiCad PCB
inside, the live host firmware screen rendered onto the LCD, animated
press-and-hold keypad keys and side wake button, and firmware-driven simulation
of the battery, charging and pop-out camera.

## Run

From the repository root (stop any earlier preview on the same port first):

```powershell
python firmware/tools/build_host.py
python firmware/tools/model_preview.py --port 8765
```

Open http://127.0.0.1:8765 . Loopback only; the host firmware binary runs
natively (`firmware/build-host/popcalc_host.exe`, same as `preview.py`). The
server binds to loopback and serves only the local assets and firmware bridge.

## Controls

- **Keys (all 49)**: press a key on the 3D calculator; the keycap depresses
  while held and returns on release. Pointer down sends `down <n>`, pointer
  up/cancel (or dragging off) sends `up <n>`, so firmware debounce, long-press
  (700 ms, e.g. hold HOME for the main menu) and repeat (500 ms delay, then
  every 80 ms) run exactly as they do from the host. A normal click is a short
  press-and-release. Hover shows the key ring and `SWxx` tooltip with the CG100
  primary legend plus SHIFT/ALPHA alternates. The keypad uses the 49-key CG100
  layout without a keypad ON key (the side button owns wake/sleep): top row is
  HOME, TAB◀, TAB▶, ▲, [gap], PAGEUP. In this GLB all legends are white on
  the original dark keycaps (see the staleness note under Assets — the Fusion
  source has since gained a carbon-black case with white/black keycap legends,
  grey specials, CG100-style case-printed turquoise/orange alternates and
  coloured SHIFT/ALPHA keycaps).
- **Side button**: click or press-and-hold the solid pill button on the right
  edge of the 3D calculator, or the *Side button* button in the Battery card.
  Pointer down sends `side down`, pointer up sends `side up` (the same
  active-low debounce path as the physical input), toggling display sleep/wake;
  the pill smoothly presses inward and releases. Keyboard activation of the
  side-panel button sends `side tap`.
- **Battery**: slider maps 3.00–4.20 V across 0–100 % (`sim battery <mv>`).
  Uncheck *Battery connected* to restore `BAT -- OFFLINE` (`sim battery off`).
- **Charging**: toggle sends `sim charging 0|1`; the LCD status bar shows a green
  battery bar and bolt. *Auto drain / charge* slowly moves the level. The
  simulated battery state is saved as session state only; polling does not
  overwrite the sliders.
- **Pop-out camera**: there are no HTML camera controls. The camera moves only
  from firmware state: press **HOME**, choose **CAMERA** in the main menu with
  the arrow keys and **OK**, then **OK** to run **EXTEND CAMERA** (the first
  camera item) or **▼** then **OK** for **RETRACT CAMERA**. The host runs the
  firmware `CameraMotion` state machine with a host-only `SimulatedCameraMotor`
  (4 mm/s, 0–8 mm, full travel about 2 s); `/api/state` exposes
  `camera_motion`, `camera_motion_fault` and `camera_position_mm`, and the 3D
  `cam_moving` node follows that position. The camera page UI is still
  firmware-rendered text only — no synthetic camera image or hardware claim.
- **PCB / ghost shell**: toggle *Ghost shell (reveal PCB)* to swap cloned
  transparent materials onto the enclosure, keypad, display bezel and display;
  the KiCad PCB (`pcb` node), camera mechanism and `side_button` stay solid so
  the board and components are visible inside the sleeve.
- **View**: drag to orbit, scroll to zoom, Reset/Front/Angle buttons.
- **Live LCD**: the 854 × 480 canvas texture is refreshed from the native host
  framebuffer (~5 fps), while `/api/state` polls camera/battery/firmware state
  every 150 ms. Camera position and key/side press animations are smoothed in
  the render loop.

## Assets

- `popcalc.glb` — ~41 MB, ~1.43 M triangles, based on the Fusion
  `pop!calc V7 - Complete Parametric Calculator` assembly with the KiCad board
  merged in (`pcb` node) and the enclosure pill split out as `side_button`.
  Nodes: `enclosure`, `display`, `display_surround`, `cam_fixed`, `cam_moving`,
  `key_01`…`key_49`, `pcb`, `side_button`, `cg100_alt_legends`. World coordinates
  in metres: +X right, +Y toward the camera/top end, +Z out of the front face.
  All keypad legends are white: primary labels are attached to each animating
  key mesh and SHIFT/ALPHA alt legends are one static faceplate mesh.
  Note (pass 32): the Fusion source legends were redesigned after this GLB was
  exported (Segoe UI Semibold primaries/digits/math with enlarged lower
  digits, Font Awesome 6 icons for tool/d-pad keys, the fraction key's
  stacked-rectangle glyph, the word `EXE`, black legends on white keycaps
  with a carbon-black case and grey navigation/OK/side specials,
  turquoise/orange alternate legends printed on the case in the gaps above
  their keys, a turquoise SHIFT keycap with a dark up-arrow and a blank
  orange ALPHA keycap); the legends and key colours baked into this GLB are
  the previous export and lag that redesign until
  the external Fusion/Blender pipeline below is re-run. The live LCD
  screen and key actions are unaffected.
- `model_meta.json` — LCD rectangle from the Focus panel body and group metadata.
- `keys.json` — 49 physical key centres (mm) and CG100 primary/SHIFT/ALPHA
  legends and actions from `firmware/keymap.json`.
- `vendor/` — three.js r170 (MIT) module, GLTFLoader, OrbitControls,
  BufferGeometryUtils, RoomEnvironment.

The source Fusion/Blender export scripts are development-only artifacts outside
this repository; `popcalc.glb` is the viewer asset. The PCB geometry came from
the `tiktok-day1/board.glb` KiCad export and is positioned to the Fusion PCB
proxy bounds (x −42.5…42.76, y −81.8…81.9, z −1.99…5.26 mm). When the workspace
drive is slow (for example exFAT), `model_preview.py` keeps the scratch
`frame.ppm` on the OS temp drive (`POPCALC_FRAME_DIR`) while the firmware
journal/session stays in `--session-dir`.

## Firmware simulation commands

Shared C++ UI/host simulation support (`components/ui/ui.cpp`, `runtime.cpp`,
`components/ui/interaction.cpp`, `host/main.cpp`):

| Command | Effect |
| --- | --- |
| `down <1-49>` / `up <1-49>` | press and release a physical key through `Keyboard` debounce/long/repeat; `tap <n>` remains a quick down/up |
| `side down` / `side up` | hold/release the active-low side button through `SideButton` debounce; `side tap` remains a quick press/release |
| `sim battery <mv>` / `sim battery off` | simulated pack voltage (2500–4500 mV) or unavailable |
| `sim charging <0\|1>` | simulated charge state (drawn when a battery is present) |
| `camera extend` / `camera retract` / `camera stop` / `camera acknowledge` | existing firmware camera-motion commands (normally reached through the Camera app) |

Runtime JSON adds `camera_position_mm` alongside the existing camera state
fields. Host-only camera simulation widens `CameraMotionLimits::service_gap_ms`
to 500 ms so a Windows scheduling stall is not reported as a motor timeout; the
firmware default limits used by tests and hardware targets are unchanged.
Default battery state is unchanged: `battery_mv: null`, `charging: false`, LCD
shows `BAT --  OFFLINE`. These are host/model simulation only, not hardware
status; no device testing is implied.

## Browser build

The [public 3D preview](https://michael201110.github.io/pop-calc/) runs the C++ runtime as WebAssembly. It uses the simulated motor and temporary in-memory storage. A reload starts a new session. WebGL 2 is required.

With Emscripten 4.0.21 activated and Node installed, run from the repository root

```powershell
npm install --prefix .tools/web --no-audit --no-fund gltfpack@1.3.0 meshoptimizer@1.3.0 three@0.170.0
python firmware/tools/build_pages.py
python -m http.server 8777 --bind 127.0.0.1 --directory firmware/build-pages
```

Serve only the generated site directory. Keep the mesh decoder, license notices, JavaScript and WebAssembly alongside the model. Test the front keypad, battery controls, side button, rotation and zoom before publishing.
