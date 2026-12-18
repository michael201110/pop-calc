"""pop!calc Day 4 Short - final frame renderer (1080x1920, 30 fps, 23.0 s).

Frame f (0..689) is composed from:
  * Blender/Eevee renders of the actual Fusion/KiCad CAD assembly (popcalc.glb)
  * a plain Blender mock-up for the earlier steps
  * simulated UI (day4_ui.py) mapped onto the CAD / mock-up screens
  * the same handwritten paper card, captions, labels and animated finger.

Run:
  python day4_comp.py stills     -> preview contact sheet + key stills
  python day4_comp.py render     -> MP4 with mix.wav (when available)
"""
from __future__ import annotations
import json, math, os, sys, time, subprocess, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REND = os.path.join(HERE, "renders")
UI = os.path.join(HERE, "ui")
AUDIO = os.path.join(HERE, "audio")
ASSETS_DAY1 = r"C:\Users\michael\AppData\Local\Temp\opencode\tiktok-day1"
sys.path.insert(0, HERE)
import day4_ui as U

W, H, FPS, N = 1080, 1920, 30, 690

# frame boundaries
F_LENS0 = 114        # 3.80 s
LENS_N = 54          # 1.80 s lens hero
F_LENS1 = F_LENS0 + LENS_N   # 168 = 5.60 s
F_B3 = 239           # 7.967 s
F_CHIP0 = 292        # 9.733 s
F_CHIP1 = 332        # 11.067 s
F_B4 = 408           # 13.60 s
F_MATCH = 462        # 15.40 s
F_MAINCAD = 497      # 16.567 s
F_PAYOFF = 546       # 18.20 s

# palette
WHITE = (244, 248, 255)
MINT = (122, 255, 197)
AMBER = (255, 198, 105)
SOFT = (154, 177, 207)
MUTED = (112, 137, 171)
INK = (8, 20, 36)
NAVY = (6, 13, 27)
F_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
F_SEMI = r"C:\Windows\Fonts\seguisb.ttf"
F_BLACK = r"C:\Windows\Fonts\seguibl.ttf"
F_REG = r"C:\Windows\Fonts\segoeui.ttf"

QUADS = json.load(open(os.path.join(REND, "quads.json"), encoding="utf-8"))
SHIFT = tuple(QUADS["main_shift"])  # (125, -150)
CLOSE_RECT = (90, 560, 990, 1066)   # 900 x 506 axis-aligned active display in close-up plates
PAPER_SLOT = (214, 888)
PAPER_SCALE = 0.72
PAPER_ANGLE = -4.5
LENS_QUAD_MAIN = [(667.66, 436.08), (706.86, 439.64), (697.06, 451.55), (657.41, 447.91)]
HOVER_PAPER = (646, 274)
HOVER_SCALE = 0.48


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def smooth(a, b, x):
    if a == b:
        return 1.0 if x >= b else 0.0
    u = clamp((x - a) / (b - a))
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = clamp(u)
    return 1 - (1 - u) ** 3


def lerp(a, b, u):
    return a + (b - a) * u


def lerp2(a, b, u):
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)


def F(path, size):
    return ImageFont.truetype(path, int(size))


# ---------------------------------------------------------------------------
# low-level image helpers
# ---------------------------------------------------------------------------
def paste_quad(canvas: Image.Image, img: Image.Image, quad, alpha: float = 1.0):
    """Perspective-map RGBA img (src rect) onto quad (TL,TR,BR,BL) in canvas pixels."""
    xs = [p[0] for p in quad]
    ys = [p[1] for p in quad]
    x0 = max(0, int(math.floor(min(xs))) - 1)
    y0 = max(0, int(math.floor(min(ys))) - 1)
    x1 = min(canvas.width, int(math.ceil(max(xs))) + 1)
    y1 = min(canvas.height, int(math.ceil(max(ys))) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    q = [(x - x0, y - y0) for x, y in quad]
    w, h = img.size
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    A, B = [], []
    for (x, y), (u, v) in zip(q, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    co = np.linalg.solve(np.array(A, dtype=np.float64), np.array(B, dtype=np.float64)).tolist()
    warped = img.transform((x1 - x0, y1 - y0), Image.Transform.PERSPECTIVE, co, Image.Resampling.BICUBIC)
    if alpha < 0.999:
        a = warped.getchannel("A").point(lambda v: int(v * alpha))
        warped.putalpha(a)
    canvas.alpha_composite(warped, (x0, y0))


@functools.lru_cache(maxsize=2)
def lens_glass() -> Image.Image:
    return Image.open(os.path.join(UI, "lens_glass.png")).convert("RGBA")


@functools.lru_cache(maxsize=1)
def lens_quads():
    return json.load(open(os.path.join(REND, "lens_quads.json"), encoding="utf-8"))


@functools.lru_cache(maxsize=6)
def base_bg(kind="main") -> Image.Image:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top = np.array([4, 9, 19], dtype=np.float32)
    bot = np.array([7, 15, 30], dtype=np.float32)
    t = (yy / (H - 1))[..., None]
    arr = top * (1 - t) + bot * t
    if kind == "lens":
        cx, cy, rx, ry, power, col = 552, 900, 580, 610, 2.1, (25, 58, 120)
    elif kind == "screen":
        cx, cy, rx, ry, power, col = 540, 860, 640, 560, 2.2, (19, 48, 100)
    else:
        cx, cy, rx, ry, power, col = 690, 770, 520, 640, 2.1, (20, 50, 102)
    r2 = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    glow = np.exp(-r2 * power)[..., None]
    arr = arr + glow * np.array(col, dtype=np.float32)
    # faint secondary glow on the paper side for main framing
    if kind == "main":
        r3 = ((xx - 210) / 380) ** 2 + ((yy - 900) / 480) ** 2
        g2 = np.exp(-r3 * 2.4)[..., None]
        arr = arr + g2 * np.array([9, 20, 38], dtype=np.float32)
    # subtle dot grid (fixed, deterministic)
    dots = np.zeros((H, W), dtype=np.float32)
    for dy in range(420, 1550, 58):
        for dx in range(36, W, 58):
            fade = 1.0 - abs(dy - 950) / 750.0
            if ((dx + dy) % 116 == 0) and fade > 0.1:
                if 0 <= dy < H and 0 <= dx < W:
                    dots[dy, dx] = 0.25 * fade
    arr = arr + dots[..., None] * np.array([70, 110, 170], dtype=np.float32)
    # vignette bottom
    vig = (np.clip((yy - 1320) / 600, 0, 1) ** 1.5)[..., None]
    arr = arr * (1 - 0.45 * vig)
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")


@functools.lru_cache(maxsize=3)
def device_layer(kind: str) -> Image.Image:
    """Shifted main-frame device cutout with soft drop shadow + tiny lens glint."""
    files = {"mock1": "mockup_stage1.png", "mock2": "mockup_stage2.png", "cad": "cad_extended.png"}
    src = Image.open(os.path.join(REND, files[kind])).convert("RGBA")
    shifted = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shifted.alpha_composite(src, SHIFT)
    # drop shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    a = shifted.getchannel("A").point(lambda v: int(v * 0.55))
    sh.putalpha(a)
    sh = sh.filter(ImageFilter.GaussianBlur(24))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow.alpha_composite(sh, (22, 30))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.alpha_composite(shadow)
    layer.alpha_composite(shifted)
    return layer


def shifted_quad(q):
    return [(x + SHIFT[0], y + SHIFT[1]) for x, y in q]


# ---------------------------------------------------------------------------
# paper / finger / scan overlays
# ---------------------------------------------------------------------------
def draw_paper_external(canvas: Image.Image, center, scale=PAPER_SCALE, angle=PAPER_ANGLE, alpha=1.0):
    p = Image.open(os.path.join(UI, "paper_sum.png")).convert("RGBA")
    w, h = int(500 * scale), int(560 * scale)
    p = p.resize((w, h), Image.Resampling.LANCZOS)
    if angle:
        p = p.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    # shadow
    sh = Image.new("RGBA", (p.width + 90, p.height + 90), (0, 0, 0, 0))
    al = p.getchannel("A").point(lambda v: int(v * 0.62))
    blk = Image.new("RGBA", p.size, (0, 0, 0, 255)); blk.putalpha(al)
    sh.alpha_composite(blk, (45, 45)); sh = sh.filter(ImageFilter.GaussianBlur(20))
    if alpha < 1.0:
        for layer in (sh, p):
            layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    canvas.alpha_composite(sh, (int(center[0] - sh.width / 2) + 10, int(center[1] - sh.height / 2) + 16))
    canvas.alpha_composite(p, (int(center[0] - p.width / 2), int(center[1] - p.height / 2)))


def paper_bounds(center, scale=PAPER_SCALE, angle=PAPER_ANGLE):
    w, h = 500 * scale, 560 * scale
    a = math.radians(abs(angle))
    bw = w * math.cos(a) + h * math.sin(a)
    bh = w * math.sin(a) + h * math.cos(a)
    return (center[0] - bw / 2, center[1] - bh / 2, center[0] + bw / 2, center[1] + bh / 2)


def draw_scan_on_paper(canvas: Image.Image, box, u):
    d = ImageDraw.Draw(canvas)
    x0, y0, x1, y1 = [int(v) for v in box]
    # brackets
    arm = 34
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        x = x0 if sx == 1 else x1
        y = y0 if sy == 1 else y1
        d.line((x + sx * arm, y, x, y, x, y + sy * arm), fill=MINT + (255,), width=7, joint="curve")
    if u is None:
        return
    y = int(y0 + (y1 - y0) * clamp(u))
    xa, xb = x0, x1
    hh = 135
    grad = Image.new("L", (1, hh))
    for i in range(hh):
        grad.putpixel((0, i), int(125 * (i / (hh - 1)) ** 2.2))
    grad = grad.resize((xb - xa, hh))
    layer = Image.new("RGBA", (xb - xa, hh), MINT + (0,))
    layer.putalpha(grad)
    canvas.alpha_composite(layer, (xa, y - hh))
    d = ImageDraw.Draw(canvas)
    d.line((xa, y, xb, y), fill=MINT + (255,), width=9)
    d.ellipse((xa - 7, y - 7, xa + 7, y + 7), fill=WHITE + (255,))
    d.ellipse((xb - 7, y - 7, xb + 7, y + 7), fill=WHITE + (255,))


FINGER_KP = [
    (0.30, (1160, 1690)),
    (0.84, (318, 928)),
    (1.06, (286, 902)),
    (1.42, (651, 986)),
    (1.61, (651, 986)),
    (1.98, (744, 1000)),
    (2.17, (744, 1000)),
    (2.52, (467, 885)),
    (2.71, (467, 885)),
    (3.04, (745, 927)),
    (3.25, (745, 927)),
    (3.82, (940, 1510)),
]
PRESS_TIMES = [1.42, 1.98, 2.52, 3.04]
PAPER_TAP = 1.04


def finger_pos(t):
    if t <= FINGER_KP[0][0]:
        return FINGER_KP[0][1]
    if t >= FINGER_KP[-1][0]:
        return FINGER_KP[-1][1]
    for (t0, p0), (t1, p1) in zip(FINGER_KP[:-1], FINGER_KP[1:]):
        if t0 <= t <= t1:
            u = smooth(t0, t1, t)
            return lerp2(p0, p1, u)
    return FINGER_KP[-1][1]


def draw_tap_marker(canvas: Image.Image, t: float):
    """Small clean tap dot that travels from the page to the keys (no human hand/finger)."""
    if t < 0.34 or t > 3.72:
        return
    tip = finger_pos(t)
    press = 0.0
    for pt in PRESS_TIMES + [PAPER_TAP]:
        if pt <= t <= pt + 0.14:
            press = max(press, math.sin((t - pt) / 0.14 * math.pi))
    alpha = clamp(smooth(0.34, 0.52, t) * (1 - smooth(3.52, 3.72, t)))
    if alpha <= 0.01:
        return
    r_ring = 17 + 5 * press
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    # soft amber halo
    d.ellipse((tip[0] - 38, tip[1] - 38, tip[0] + 38, tip[1] + 38), fill=AMBER + (int(34 * alpha),))
    d.ellipse((tip[0] - 25, tip[1] - 25, tip[0] + 25, tip[1] + 25), fill=AMBER + (int(52 * alpha),))
    # crisp ring + centre dot
    d.ellipse((tip[0] - r_ring, tip[1] - r_ring, tip[0] + r_ring, tip[1] + r_ring), outline=AMBER + (int(235 * alpha),), width=5)
    d.ellipse((tip[0] - 6, tip[1] - 6, tip[0] + 6, tip[1] + 6), fill=(255, 246, 224, int(255 * alpha)))
    canvas.alpha_composite(ov)


def draw_ripple(canvas: Image.Image, center, age, color=AMBER):
    if age < 0 or age > 0.34:
        return
    u = age / 0.34
    r = 16 + 72 * ease_out(u)
    alpha = int(230 * (1 - u) ** 1.4)
    if alpha <= 0:
        return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.ellipse((center[0] - r, center[1] - r, center[0] + r, center[1] + r), outline=color + (alpha,), width=7)
    d.ellipse((center[0] - 8, center[1] - 8, center[0] + 8, center[1] + 8), fill=color + (min(255, alpha + 25),))
    canvas.alpha_composite(ov)


def typed_expr(t):
    if t < 1.42:
        return ""
    if t < 1.98:
        return "3"
    if t < 2.52:
        return "3 +"
    if t < 3.04:
        return "3 + 4"
    return "3 + 4 ×"


# ---------------------------------------------------------------------------
# top bar, captions, scrim, flashes
# ---------------------------------------------------------------------------
def top_chip(d, right, y, label, color, border, bg=(8, 20, 37, 222), size=25, h=50, f=F_BOLD):
    ft = F(f, size)
    wtxt = d.textlength(label, font=ft)
    pad = 22
    w = int(wtxt + pad * 2)
    x = right - w
    d.rounded_rectangle((x, y, right, y + h), radius=h // 2, fill=bg, outline=border, width=2)
    d.text((x + w / 2, y + h / 2 - 1), label, font=ft, fill=color, anchor="mm")
    return w


def draw_topbar(canvas: Image.Image, t: float):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    # DAY 4 pill (small)
    d.rounded_rectangle((58, 102, 214, 152), radius=25, fill=(8, 20, 37, 222), outline=(122, 255, 197, 150), width=2)
    d.text((136, 127), "DAY 4", font=F(F_BOLD, 26), fill=MINT + (255,), anchor="mm")
    # stage ticks
    if t < F_LENS0 / FPS:
        stage, prog = 0, clamp(t / (F_LENS0 / FPS))
    elif t < F_B3 / FPS:
        stage, prog = 1, clamp((t - F_LENS0 / FPS) / (F_B3 / FPS - F_LENS0 / FPS))
    elif t < F_B4 / FPS:
        stage, prog = 2, clamp((t - F_B3 / FPS) / (F_B4 / FPS - F_B3 / FPS))
    elif t < F_PAYOFF / FPS:
        stage, prog = 3, clamp((t - F_B4 / FPS) / (F_PAYOFF / FPS - F_B4 / FPS))
    else:
        stage, prog = 4, 1.0
    for i in range(4):
        x = 62 + i * 42
        col = MINT + (255,) if i < stage else ((200, 255, 228, 255) if i == stage else (46, 77, 115, 255))
        d.rounded_rectangle((x, 168, x + 34, 174), radius=3, fill=col)
    canvas.alpha_composite(ov)


@functools.lru_cache(maxsize=1)
def scrim_overlay() -> Image.Image:
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    y0, y1 = 1210, 1700
    ys = np.arange(H)
    a_bot = np.clip((ys - y0) / (y1 - y0), 0, 1) ** 1.3
    arr[..., 0] = 5; arr[..., 1] = 11; arr[..., 2] = 22
    arr[..., 3] = (a_bot * 195).astype(np.uint8)[:, None]
    # subtle top fade
    top = (1 - np.clip(ys / 230.0, 0, 1)) ** 1.2 * 80
    arr[..., 3] = np.maximum(arr[..., 3], top.astype(np.uint8)[:, None])
    return Image.fromarray(arr, "RGBA")


def apply_scrim(canvas: Image.Image):
    canvas.alpha_composite(scrim_overlay())


CAPTIONS = [
    (-0.40, 1.33, [[("This is a calculator.", WHITE)]], 72),
    (1.36, 3.80, [[("It can do the maths —", WHITE)], [("but I still have to ", WHITE), ("type it in.", AMBER)]], 66),
    (3.86, 5.56, [[("So I gave it a ", WHITE), ("camera.", MINT)]], 70),
    (5.76, 7.93, [[("No typing — it's a ", WHITE), ("photo.", MINT)]], 68),
    (7.98, 8.93, [[("Now it's got a ", WHITE), ("photo.", MINT)]], 70),
    (8.95, 10.43, [[("It still doesn't know", WHITE)], [("what it says.", AMBER)]], 68),
    (10.47, 11.55, [[("Faster chip + AI,", WHITE)], [("to read the handwriting.", MINT)]], 64),
    (11.73, 13.57, [[("Now it's ", WHITE), ("editable text.", MINT)]], 68),
    (13.67, 15.37, [[("Except I can ", WHITE), ("barely see", AMBER)], [("what it read.", WHITE)]], 68),
    (15.48, 18.14, [[("High-res display.", MINT)], [("Room for both.", WHITE)]], 70),
    (18.25, 19.57, [[("Same test. ", WHITE), ("Same page.", SOFT)]], 68),
    (20.42, 22.96, [[("One hint: ", WHITE), ("Multiply first.", MINT)], [("4 × 2 = 8.", MINT)]], 68),
]


def draw_captions(canvas: Image.Image, t: float):
    for t0, t1, lines, size in CAPTIONS:
        if t < t0 or t > t1:
            continue
        ain = smooth(t0, t0 + 0.20, t)
        aout = 1 - smooth(t1 - 0.14, t1, t)
        alpha = clamp(ain * aout)
        if alpha <= 0.0:
            continue
        slide = int((1 - ain) * 20)
        # normalise lines and sizes (last hint line slightly larger)
        norm = []
        for i, parts in enumerate(lines):
            sz = size + (14 if (t0 > 20 and i == 1) else 0)
            # fit to 940 px
            total = sum(U.tw(ImageDraw.Draw(Image.new("RGB", (1, 1))), s, sz, F_BOLD) for s, c in parts)
            if total > 940:
                sz = int(sz * 940 / total)
            lh = int(sz * 1.23)
            norm.append((parts, sz, lh))
        total_h = sum(lh for _, _, lh in norm)
        layer = Image.new("RGBA", (W, 400), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        ycur = 200 - total_h / 2
        # draw shadow pass then fill pass
        for pas in (0, 1):
            yy = ycur
            for parts, sz, lh in norm:
                ft = F(F_BOLD, sz)
                widths = [ld.textlength(s, font=ft) for s, c in parts]
                x = (W - sum(widths)) / 2
                for (s, c), wtxt in zip(parts, widths):
                    if pas == 0:
                        ld.text((x, yy + lh / 2 + 4), s, font=ft, fill=(0, 0, 0, 150), anchor="lm")
                    else:
                        ld.text((x, yy + lh / 2), s, font=ft, fill=tuple(c) + (255,), anchor="lm")
                    x += wtxt
                yy += lh
        a = layer.getchannel("A").point(lambda v: int(v * alpha))
        layer.putalpha(a)
        canvas.alpha_composite(layer, (0, int(1466 - 200 + slide)))


CUTS = [(F_LENS0 / FPS, 0.34), (F_LENS1 / FPS, 0.30), (F_B3 / FPS, 0.18), (F_CHIP0 / FPS, 0.18),
        (F_CHIP1 / FPS, 0.24), (13.60, 0.26), (F_B4 / FPS, 0.24), (F_MATCH / FPS, 0.34),
        (F_MAINCAD / FPS, 0.22), (F_PAYOFF / FPS, 0.10)]


def apply_cut_flashes(canvas: Image.Image, t: float, f: int):
    # cut flashes
    for tc, strength in CUTS:
        dt = t - tc
        if 0 <= dt <= 0.11:
            a = strength * (1 - dt / 0.11) ** 2
            if a > 0.004:
                ov = Image.new("RGBA", (W, H), (205, 255, 236, int(255 * a)))
                canvas.alpha_composite(ov)
    # recognition snap at 11.70
    dt = t - 11.70
    if 0 <= dt <= 0.14:
        a = 0.24 * (1 - dt / 0.14) ** 2
        canvas.alpha_composite(Image.new("RGBA", (W, H), (122, 255, 197, int(255 * a))))
    # shutter flash at 19.44
    dt = t - 19.44
    if 0 <= dt <= 0.16:
        a = 0.62 * (1 - dt / 0.16) ** 2.2
        canvas.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * a))))


# ---------------------------------------------------------------------------
# scene drawers
# ---------------------------------------------------------------------------
def draw_main_mock(canvas: Image.Image, kind: str, ui_img: Image.Image, t: float = 0.0, finger: bool = False):
    canvas.alpha_composite(device_layer(kind))
    key = "mock_main_screen_quad"
    paste_quad(canvas, ui_img, shifted_quad(QUADS[key]), 1.0)
    draw_paper_external(canvas, PAPER_SLOT, PAPER_SCALE, PAPER_ANGLE)
    if finger:
        # ripples on paper / keys
        draw_ripple(canvas, (286, 902), t - PAPER_TAP, AMBER)
        for pt in PRESS_TIMES:
            tip = finger_pos(pt + 0.07)
            draw_ripple(canvas, tip, t - pt, (230, 250, 255))
        draw_tap_marker(canvas, t)


def draw_main_cad(canvas: Image.Image, ui_img: Image.Image, paper_center=PAPER_SLOT, paper_scale=PAPER_SCALE,
                  paper_angle=PAPER_ANGLE, scan_u=None, brackets_on=False):
    canvas.alpha_composite(device_layer("cad"))
    paste_quad(canvas, ui_img, shifted_quad(QUADS["cad_main_screen_quad"]), 1.0)
    draw_paper_external(canvas, paper_center, paper_scale, paper_angle)
    if brackets_on or scan_u is not None:
        draw_scan_on_paper(canvas, paper_bounds(paper_center, paper_scale, paper_angle), scan_u)


def draw_closeup(canvas: Image.Image, kind: str, ui_img: Image.Image):
    plate = Image.open(os.path.join(REND, "screen_mock_closeup.png" if kind == "mock" else "screen_cad_closeup.png")).convert("RGBA")
    canvas.alpha_composite(plate)
    x0, y0, x1, y1 = CLOSE_RECT
    ui_r = ui_img.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS)
    canvas.alpha_composite(ui_r, (x0, y0))


@functools.lru_cache(maxsize=1)
def lens_halo():
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for r, a in [(520, 16), (420, 22), (330, 26), (240, 24), (160, 20)]:
        d.ellipse((540 - r, 880 - r, 540 + r, 880 + r), fill=(60, 112, 220, max(8, a - 6)))
    return ov.filter(ImageFilter.GaussianBlur(80))


@functools.lru_cache(maxsize=1)
def chip_panel_base():
    """Existing Day-1 PCB render (project asset) cropped to the processor area."""
    src = Image.open(os.path.join(ASSETS_DAY1, "v3", "board", "0380.png")).convert("RGB")
    return src


def draw_chip(canvas: Image.Image, u: float, t: float):
    # panel box
    x0, y0, x1, y1 = 84, 356, 996, 1172
    # glow / shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle((x0 + 6, y0 + 18, x1 + 6, y1 + 24), 54, fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(26)); canvas.alpha_composite(sh)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle((x0, y0, x1, y1), 54, fill=(7, 18, 34, 255), outline=(60, 120, 185, 255), width=4)
    canvas.alpha_composite(ov)

    # animated crop from processor render (slow push-in)
    src = chip_panel_base()
    # crop window 900x760 around processor module, zooming in slightly
    base_w, base_h = 930, 790
    z = 1.0 + 0.085 * ease_out(u)
    cw, ch = base_w / z, base_h / z
    cx0, cy0 = 16 + (base_w - cw) * 0.42, 116 + (base_h - ch) * 0.35
    crop = src.crop((int(cx0), int(cy0), int(cx0 + cw), int(cy0 + ch))).resize((884, 748), Image.Resampling.LANCZOS).convert("RGBA")
    # rounded mask
    mask = Image.new("L", (884, 748), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 883, 747), 38, fill=255)
    crop.putalpha(mask)
    canvas.alpha_composite(crop, (x0 + 14, y0 + 14))
    d = ImageDraw.Draw(canvas)
    # mint focus brackets around the processor module (module sits upper-left of crop)
    bxx0, byy0, bxx1, byy1 = 138, 438, 650, 866
    arm = 46
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        x = bxx0 if sx == 1 else bxx1
        y = byy0 if sy == 1 else byy1
        d.line((x + sx * arm, y, x, y, x, y + sy * arm), fill=MINT + (255,), width=8, joint="curve")
    # mini chip labels
    d.rounded_rectangle((128, 388, 414, 432), radius=22, fill=(8, 20, 37, 220), outline=(122, 255, 197, 190), width=2)
    d.text((271, 409), "FASTER CHIP", font=F(F_BOLD, 22), fill=MINT + (255,), anchor="mm")
    d.rounded_rectangle((426, 388, 518, 432), radius=22, fill=(11, 26, 48, 225), outline=(76, 120, 175, 255), width=2)
    d.text((472, 409), "AI", font=F(F_BOLD, 22), fill=WHITE + (255,), anchor="mm")
    # honesty chip inside panel
    d.rounded_rectangle((114, 1112, 390, 1152), radius=20, fill=(8, 20, 37, 210), outline=(60, 96, 140, 200), width=2)
    d.text((252, 1132), "PCB CAD RENDER", font=F(F_BOLD, 20), fill=SOFT + (255,), anchor="mm")


def draw_lens_scene(canvas: Image.Image, fi: int):
    fi = max(0, min(LENS_N - 1, fi))
    canvas.alpha_composite(lens_halo())
    fr = Image.open(os.path.join(REND, "lens_hero", f"{fi:04d}.png")).convert("RGBA")
    canvas.alpha_composite(fr)
    # corner brackets snap around the landed real camera lens (local frame >= 33)
    if fi >= 33:
        pop = ease_out(clamp((fi - 33) / 4.0))
        ql = lens_quads()[33]["lens_quad"]
        xs = [p[0] for p in ql]; ys = [p[1] for p in ql]
        pad = 34 + (1 - pop) * 28
        box = (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        arm = 62
        al = int(255 * pop)
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            x = box[0] if sx == 1 else box[2]
            y = box[1] if sy == 1 else box[3]
            d.line((x + sx * arm, y, x, y, x, y + sy * arm), fill=MINT + (al,), width=8, joint="curve")
        canvas.alpha_composite(ov)


def payoff_paper_state(t: float):
    """Returns center, scale, angle, scan_u, brackets."""
    t_lift0, t_lift1 = 18.72, 19.42
    t_back0, t_back1 = 22.36, 22.94
    if t <= t_lift0 or t >= t_back1:
        return PAPER_SLOT, PAPER_SCALE, PAPER_ANGLE, None, False
    if t < t_lift1:
        u = smooth(t_lift0, t_lift1, t)
        c = lerp2(PAPER_SLOT, HOVER_PAPER, u)
        c = (c[0], c[1] - 38 * math.sin(math.pi * u))
        sc = lerp(PAPER_SCALE, HOVER_SCALE, u)
        ang = lerp(PAPER_ANGLE, -6.5, u)
        return c, sc, ang, None, u > 0.86
    if t < t_back0:
        # hover + scan
        bob = math.sin((t - t_lift1) * 2.2) * 4
        c = (HOVER_PAPER[0], HOVER_PAPER[1] + bob)
        scan_u = smooth(19.50, 20.06, t) if 19.48 <= t <= 20.10 else None
        return c, HOVER_SCALE, -6.5, scan_u, (t < 20.12)
    u = smooth(t_back0, t_back1, t)
    c = lerp2(HOVER_PAPER, PAPER_SLOT, u)
    c = (c[0], c[1] + 30 * math.sin(math.pi * u))
    sc = lerp(HOVER_SCALE, PAPER_SCALE, u)
    ang = lerp(-6.5, PAPER_ANGLE, u)
    return c, sc, ang, None, False


def payoff_ui(t: float):
    if t < 19.44:
        return U.ui_spacious(t)
    if t < 20.02:
        su = smooth(19.50, 20.00, t)
        return U.ui_photo(scan_u=su, reading=True, captions=False)
    rev = smooth(20.02, 20.34, t)
    return U.ui_hint(t, reveal=rev)


def render_frame(f: int) -> Image.Image:
    t = f / FPS
    canvas = base_bg("lens" if F_LENS0 <= f < F_LENS1 else ("screen" if F_CHIP1 <= f < F_MAINCAD else "main")).copy()

    if f < F_LENS0:
        ui = U.ui_lcd(typed_expr(t))
        draw_main_mock(canvas, "mock1", ui, t, finger=True)
    elif f < F_LENS1:
        draw_lens_scene(canvas, f - F_LENS0)
    elif f < F_B3:
        draw_main_mock(canvas, "mock2", U.ui_photo(captions=False), t)
    elif f < F_CHIP0:
        draw_main_mock(canvas, "mock2", U.ui_photo(captions=False), t)
    elif f < F_CHIP1:
        u = (f - F_CHIP0) / max(1, F_CHIP1 - F_CHIP0 - 1)
        draw_chip(canvas, u, t)
    elif f < F_B4:
        if t < 11.70:
            su = smooth(11.12, 11.64, t) if t >= 11.12 else 0.0
            ui = U.ui_photo(scan_u=su, reading=True, captions=False)
        else:
            ui = U.ui_recognized(t)
        draw_closeup(canvas, "mock", ui)
    elif f < F_MATCH:
        kb = 0.88 + 0.12 * ease_out(clamp((t - 13.60) / 0.20))
        ui = U.ui_cramped(t, keyboard=kb)
        draw_closeup(canvas, "mock", ui)
    elif f < F_MAINCAD:
        draw_closeup(canvas, "cad", U.ui_spacious(t))
    elif f < F_PAYOFF:
        draw_main_cad(canvas, U.ui_spacious(t))
    else:
        ui = payoff_ui(t)
        c, sc, ang, scan_u, br = payoff_paper_state(t)
        draw_main_cad(canvas, ui, paper_center=c, paper_scale=sc, paper_angle=ang, scan_u=scan_u, brackets_on=br)

    draw_topbar(canvas, t)
    apply_scrim(canvas)
    draw_captions(canvas, t)
    apply_cut_flashes(canvas, t, f)
    return canvas.convert("RGB")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def make_preview():
    times = [0.0, 1.55, 2.55, 3.6, 4.15, 4.85, 5.9, 7.5, 8.45, 9.25, 10.4, 11.35, 12.3, 14.25, 15.2, 15.7, 16.9, 18.6, 19.3, 19.75, 20.45, 21.6, 22.7, 22.96]
    sheet = Image.new("RGB", (6 * 216, 4 * 384), (3, 8, 16))
    os.makedirs(os.path.join(ROOT, "preview"), exist_ok=True)
    for i, tm in enumerate(times):
        fr = render_frame(int(round(tm * FPS)))
        th = fr.resize((216, 384), Image.Resampling.LANCZOS)
        sheet.paste(th, ((i % 6) * 216, (i // 6) * 384))
        if i in (0, 5, 11, 15, 19, 21, 23):
            fr.save(os.path.join(ROOT, "preview", f"still_{tm:05.2f}.jpg"), quality=93)
    sheet.save(os.path.join(ROOT, "preview", "contact_sheet.jpg"), quality=92)
    print("preview saved")


def render_video(out_path=None, audio_path=None, crf=15, preset="medium", log=True):
    out_path = out_path or os.path.join(ROOT, "popcalc-day4-short.mp4")
    audio_path = audio_path or os.path.join(AUDIO, "mix_master.wav")
    t0 = time.time()
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if audio_path and os.path.isfile(audio_path):
        cmd += ["-i", audio_path]
    cmd += ["-vf", "scale=out_color_matrix=bt709,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-movflags", "+faststart"]
    if audio_path and os.path.isfile(audio_path):
        cmd += ["-c:a", "aac", "-b:a", "256k", "-shortest"]
    cmd += [out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(N):
        img = render_frame(f)
        proc.stdin.write(img.tobytes())
        if log and f % 30 == 0:
            print(f"frame {f}/{N} ({time.time() - t0:.1f}s)", flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError("ffmpeg failed")
    print("rendered", out_path, f"{time.time() - t0:.1f}s")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "stills"
    if mode == "stills":
        make_preview()
    elif mode == "render":
        render_video()
