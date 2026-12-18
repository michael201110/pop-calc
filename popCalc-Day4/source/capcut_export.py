"""Render clean shot plates and transparent screen-UI overlays for the CapCut project.

Outputs:
  source/capcut_media/shots/NN_name.mp4         (1080x1920, 30 fps, no captions, blank screens)
  source/capcut_media/overlays/ov_NN_name.mov   (QuickTime Animation RGBA, transparent outside screen UI)
These are the same visual elements as the finished MP4, split into editable layers.
"""
from __future__ import annotations
import os, sys, subprocess, time, json, shutil
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import day4_comp as C
import day4_ui as U

OUT = os.path.join(HERE, "capcut_media")
SHOTS = [
    ("01_calculator_mockup", 0, 114),
    ("02a_lens_hero", 114, 168),
    ("02b_captured_photo", 168, 239),
    ("03a_photo_sits", 239, 292),
    ("03b_chip_ai", 292, 332),
    ("03c_editable_text", 332, 408),
    ("04a_cramped_screen", 408, 462),
    ("04b_highres_closeup", 462, 497),
    ("04c_highres_device", 497, 546),
    ("05_payoff_hint", 546, 690),
]
OVERLAYS = [
    ("ov_01_lcd_typing", 0, 114),
    ("ov_02_captured_photo", 168, 292),
    ("ov_03_recognized_text", 332, 408),
    ("ov_04_cramped_editor", 408, 462),
    ("ov_05_highres_closeup", 462, 497),
    ("ov_06_highres_device", 497, 546),
    ("ov_07_scan_and_hint", 546, 690),
]


def scene_kind(f):
    if f < C.F_LENS0: return "lens_start"
    if f < C.F_LENS1: return "lens"
    return "main"


def render_base(f):
    t = f / C.FPS
    kind = "lens" if C.F_LENS0 <= f < C.F_LENS1 else ("screen" if C.F_CHIP1 <= f < C.F_MAINCAD else "main")
    canvas = C.base_bg(kind).copy()
    if f < C.F_LENS0:
        canvas.alpha_composite(C.device_layer("mock1"))
        C.draw_paper_external(canvas, C.PAPER_SLOT, C.PAPER_SCALE, C.PAPER_ANGLE)
        C.draw_ripple(canvas, (286, 902), t - C.PAPER_TAP, C.AMBER)
        for pt in C.PRESS_TIMES:
            C.draw_ripple(canvas, C.finger_pos(pt + 0.07), t - pt, (230, 250, 255))
        C.draw_tap_marker(canvas, t)
    elif f < C.F_LENS1:
        C.draw_lens_scene(canvas, f - C.F_LENS0)
    elif f < C.F_CHIP0:
        canvas.alpha_composite(C.device_layer("mock2"))
        C.draw_paper_external(canvas, C.PAPER_SLOT, C.PAPER_SCALE, C.PAPER_ANGLE)
    elif f < C.F_CHIP1:
        u = (f - C.F_CHIP0) / max(1, C.F_CHIP1 - C.F_CHIP0 - 1)
        C.draw_chip(canvas, u, t)
    elif f < C.F_B4:
        # mock-up screen close-up plate only
        plate = Image.open(os.path.join(C.REND, "screen_mock_closeup.png")).convert("RGBA")
        canvas.alpha_composite(plate)
    elif f < C.F_MATCH:
        plate = Image.open(os.path.join(C.REND, "screen_mock_closeup.png")).convert("RGBA")
        canvas.alpha_composite(plate)
    elif f < C.F_MAINCAD:
        plate = Image.open(os.path.join(C.REND, "screen_cad_closeup.png")).convert("RGBA")
        canvas.alpha_composite(plate)
    elif f < C.F_PAYOFF:
        canvas.alpha_composite(C.device_layer("cad"))
        C.draw_paper_external(canvas, C.PAPER_SLOT, C.PAPER_SCALE, C.PAPER_ANGLE)
    else:
        c, sc, ang, scan_u, br = C.payoff_paper_state(t)
        canvas.alpha_composite(C.device_layer("cad"))
        C.draw_paper_external(canvas, c, sc, ang)
        if br or scan_u is not None:
            C.draw_scan_on_paper(canvas, C.paper_bounds(c, sc, ang), scan_u)
    C.draw_topbar(canvas, t)
    C.apply_scrim(canvas)
    C.apply_cut_flashes(canvas, t, f)
    return canvas.convert("RGB")


def render_overlay(f):
    t = f / C.FPS
    ov = Image.new("RGBA", (C.W, C.H), (0, 0, 0, 0))
    if f < C.F_LENS0:
        ui = U.ui_lcd(C.typed_expr(t))
        C.paste_quad(ov, ui, C.shifted_quad(C.QUADS["mock_main_screen_quad"]), 1.0)
    elif 168 <= f < 292:
        ui = U.ui_photo(captions=False)
        C.paste_quad(ov, ui, C.shifted_quad(C.QUADS["mock_main_screen_quad"]), 1.0)
    elif 292 <= f < 332:
        pass
    elif 332 <= f < 408:
        if t < 11.70:
            su = C.smooth(11.12, 11.64, t) if t >= 11.12 else 0.0
            ui = U.ui_photo(scan_u=su, reading=True, captions=False)
        else:
            ui = U.ui_recognized(t)
        x0, y0, x1, y1 = C.CLOSE_RECT
        ov.alpha_composite(ui.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS), (x0, y0))
    elif 408 <= f < 462:
        kb = 0.88 + 0.12 * C.ease_out(C.clamp((t - 13.60) / 0.20))
        ui = U.ui_cramped(t, keyboard=kb)
        x0, y0, x1, y1 = C.CLOSE_RECT
        ov.alpha_composite(ui.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS), (x0, y0))
    elif 462 <= f < 497:
        ui = U.ui_spacious(t)
        x0, y0, x1, y1 = C.CLOSE_RECT
        ov.alpha_composite(ui.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS), (x0, y0))
    elif 497 <= f < 546:
        ui = U.ui_spacious(t)
        C.paste_quad(ov, ui, C.shifted_quad(C.QUADS["cad_main_screen_quad"]), 1.0)
    elif f >= 546:
        ui = C.payoff_ui(t)
        C.paste_quad(ov, ui, C.shifted_quad(C.QUADS["cad_main_screen_quad"]), 1.0)
    return ov.convert("RGBA")


def encode_shots():
    outdir = os.path.join(OUT, "shots"); os.makedirs(outdir, exist_ok=True)
    t0 = time.time()
    for name, f0, f1 in SHOTS:
        path = os.path.join(outdir, name + ".mp4")
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{C.W}x{C.H}", "-r", str(C.FPS), "-i", "-",
               "-vf", "scale=out_color_matrix=bt709,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
               "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-movflags", "+faststart", "-an", path]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for f in range(f0, f1):
            proc.stdin.write(render_base(f).tobytes())
        proc.stdin.close()
        if proc.wait() != 0: raise RuntimeError("ffmpeg failed " + name)
        print("shot", name, f1 - f0, "frames", f"({time.time() - t0:.1f}s)", flush=True)


def encode_overlays():
    outdir = os.path.join(OUT, "overlays"); os.makedirs(outdir, exist_ok=True)
    t0 = time.time()
    for name, f0, f1 in OVERLAYS:
        path = os.path.join(outdir, name + ".mov")
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{C.W}x{C.H}", "-r", str(C.FPS), "-i", "-",
               "-c:v", "qtrle", "-pix_fmt", "argb", "-r", str(C.FPS), "-an", path]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for f in range(f0, f1):
            proc.stdin.write(render_overlay(f).tobytes())
        proc.stdin.close()
        if proc.wait() != 0: raise RuntimeError("ffmpeg failed " + name)
        print("overlay", name, f1 - f0, "frames", f"({time.time() - t0:.1f}s)", flush=True)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode in ("shots", "all"):
        encode_shots()
    if mode in ("overlays", "all"):
        encode_overlays()

