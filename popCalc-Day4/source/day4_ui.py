"""Simulated pop!calc screen UI assets for the Day 4 Short.

Everything here is *simulated UI* drawn for the film. It is mapped onto renders of
the mock-up screen / the real CAD display; it is not firmware output.
"""
from __future__ import annotations
import math, os, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
UI = os.path.join(ROOT, "ui")
F_BLACK = r"C:\Windows\Fonts\seguibl.ttf"
F_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
F_SEMI = r"C:\Windows\Fonts\seguisb.ttf"
F_REG = r"C:\Windows\Fonts\segoeui.ttf"
F_MONO = r"C:\Windows\Fonts\consolab.ttf"
F_PRINT = r"C:\Windows\Fonts\segoeprb.ttf"

UW, UH = 1600, 900

WHITE = (244, 248, 255, 255)
MINT = (122, 255, 197, 255)
MINT_DIM = (78, 220, 160, 255)
SOFT = (154, 177, 207, 255)
MUTED = (112, 137, 171, 255)
NAVY = (7, 18, 35, 255)
PANEL = (12, 28, 51, 255)
PANEL2 = (16, 37, 66, 255)
BORDER = (31, 64, 104, 255)
AMBER = (255, 198, 105, 255)
BLUE = (84, 136, 252, 255)
INK = (8, 22, 40, 255)


@functools.lru_cache(maxsize=128)
def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def text(d: ImageDraw.ImageDraw, xy, s, size, fill=WHITE, f=F_BOLD, anchor="la", spacing=4):
    d.text(xy, s, font=font(f, size), fill=fill, anchor=anchor, spacing=spacing)


def rr(d: ImageDraw.ImageDraw, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def tw(d: ImageDraw.ImageDraw, s, size, f=F_BOLD) -> float:
    return d.textlength(s, font=font(f, size))


@functools.lru_cache(maxsize=1)
def ui_background() -> Image.Image:
    yy, xx = np.mgrid[0:UH, 0:UW].astype(np.float32)
    top = np.array([8, 20, 39], dtype=np.float32)
    bot = np.array([10, 26, 49], dtype=np.float32)
    t = (yy / (UH - 1))[..., None]
    arr = top * (1 - t) + bot * t
    # soft glow from upper right
    gx, gy = 1180.0, 160.0
    r = np.sqrt(((xx - gx) / 760.0) ** 2 + ((yy - gy) / 420.0) ** 2)
    glow = np.exp(-(r ** 2) * 1.8)[..., None]
    arr = arr + glow * np.array([14, 38, 74], dtype=np.float32)
    # subtle bottom vignette
    vig = (np.clip((yy - 520) / 380, 0, 1) ** 1.5)[..., None]
    arr = arr * (1 - 0.22 * vig)
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    out = Image.fromarray(arr, "RGB").convert("RGBA")
    return out


@functools.lru_cache(maxsize=1)
def paper_asset() -> Image.Image:
    return Image.open(os.path.join(UI, "paper_sum.png")).convert("RGBA")


def paste_paper(canvas: Image.Image, center, scale: float, angle: float, shadow=True, darkened=0.0):
    """Paste the same handwritten paper photo into a UI panel."""
    p = paper_asset()
    w, h = int(500 * scale), int(560 * scale)
    p = p.resize((w, h), Image.Resampling.LANCZOS)
    if darkened:
        a = np.array(p).astype(np.float32)
        a[..., :3] *= (1 - darkened)
        p = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    if angle:
        p = p.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    if shadow:
        sh = Image.new("RGBA", (p.width + 80, p.height + 80), (0, 0, 0, 0))
        alpha = p.split()[3].point(lambda v: int(v * 0.55))
        black = Image.new("RGBA", p.size, (0, 0, 0, 255))
        black.putalpha(alpha)
        sh.alpha_composite(black, (40, 40))
        sh = sh.filter(ImageFilter.GaussianBlur(18))
        canvas.alpha_composite(sh, (int(center[0] - sh.width / 2), int(center[1] - sh.height / 2) + 14))
    canvas.alpha_composite(p, (int(center[0] - p.width / 2), int(center[1] - p.height / 2)))


def brackets(d: ImageDraw.ImageDraw, box, arm=46, width=9, col=MINT, inset=0):
    x0, y0, x1, y1 = [v + (inset if i < 2 else -inset) for i, v in enumerate(box)]
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        x = x0 if sx == 1 else x1
        y = y0 if sy == 1 else y1
        d.line((x + sx * arm, y, x, y, x, y + sy * arm), fill=col, width=width, joint="curve")


def header(d: ImageDraw.ImageDraw, section: str, accent=MINT):
    # brand wordmark: pop!calc
    x = 38
    y = 46
    text(d, (x, y), "pop", 36, WHITE, F_BLACK, "lm")
    x += tw(d, "pop", 36, F_BLACK)
    text(d, (x, y), "!", 36, accent, F_BLACK, "lm")
    x += tw(d, "!", 36, F_BLACK)
    text(d, (x, y), "calc", 36, WHITE, F_BLACK, "lm")
    x += tw(d, "calc", 36, F_BLACK) + 22
    d.line((x, 26, x, 66), fill=(45, 75, 112, 255), width=3)
    x += 22
    text(d, (x, y), section, 24, SOFT, F_BOLD, "lm")
    # right status
    text(d, (UW - 38, y), "10:04", 24, MUTED, F_SEMI, "rm")
    d.ellipse((UW - 150, y - 10, UW - 126, y + 14), outline=SOFT, width=3)
    d.ellipse((UW - 146, y - 6, UW - 134, y + 10), fill=MINT)
    d.line((38, 92, UW - 38, 92), fill=(26, 55, 92, 255), width=2)


def pill(d, x, y, label, size=26, fg=INK, bg=MINT, padx=22, pady=12, f=F_BOLD, anchor="l"):
    wtxt = tw(d, label, size, f)
    w = int(wtxt + 2 * padx)
    h = size + 2 * pady
    if anchor == "r":
        x -= w
    elif anchor == "c":
        x -= w // 2
    rr(d, (x, y, x + w, y + h), h // 2, fill=bg)
    text(d, (x + w / 2, y + h / 2), label, size, fg, f, "mm")
    return w, h


def frame_photo_layer(canvas, box, center, scale, angle=-3.0, show_brackets=False, scan_u=None, dim=0.0):
    """Photo viewport with the same paper photo."""
    d = ImageDraw.Draw(canvas)
    x0, y0, x1, y1 = box
    rr(d, box, 34, fill=(8, 19, 35, 255), outline=BORDER, width=3)
    paste_paper(canvas, center, scale, angle, shadow=True, darkened=dim)
    if show_brackets:
        brackets(d, (box[0] + 26, box[1] + 86, box[2] - 26, box[3] - 26), arm=40, width=8, col=MINT)
    if scan_u is not None and 0 <= scan_u <= 1:
        # scan line sweeping across photo viewport
        y = int(box[1] + 86 + (box[3] - box[1] - 112) * scan_u)
        xa, xb = box[0] + 26, box[2] - 26
        h = 112
        grad = Image.new("L", (1, h))
        for i in range(h):
            grad.putpixel((0, i), int(120 * (i / (h - 1)) ** 2))
        grad = grad.resize((xb - xa, h))
        layer = Image.new("RGBA", (xb - xa, h), (122, 255, 197, 0))
        layer.putalpha(grad)
        canvas.alpha_composite(layer, (xa, y - h))
        d = ImageDraw.Draw(canvas)
        d.line((xa, y, xb, y), fill=MINT, width=10)
        d.ellipse((xa - 8, y - 8, xa + 8, y + 8), fill=WHITE)
        d.ellipse((xb - 8, y - 8, xb + 8, y + 8), fill=WHITE)


# ---------------------------------------------------------------------------
# LCD for the plain mock-up (stage 1)
# ---------------------------------------------------------------------------
def ui_lcd(expr: str, caret: bool = True) -> Image.Image:
    im = Image.new("RGBA", (UW, UH), (168, 184, 160, 255))
    d = ImageDraw.Draw(im)
    # soft LCD vignette
    yy, xx = np.mgrid[0:UH, 0:UW].astype(np.float32)
    r = np.sqrt(((xx - UW / 2) / (UW * 0.62)) ** 2 + ((yy - UH / 2) / (UH * 0.72)) ** 2)
    arr = np.array(im).astype(np.float32)
    arr[..., :3] *= (1.03 - 0.12 * r[..., None]).clip(0, 1.1)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    # faint dot matrix
    for y in range(18, UH, 24):
        for x in range(18, UW, 24):
            d.point((x, y), fill=(120, 140, 124, 70))
    d.rectangle((10, 10, UW - 11, UH - 11), outline=(88, 108, 96, 255), width=5)
    text(d, (66, 74), "DEG", 38, (62, 82, 72, 255), F_MONO, "lm")
    text(d, (202, 74), "NORMAL", 38, (62, 82, 72, 255), F_MONO, "lm")
    text(d, (UW - 68, 74), "SCI", 38, (62, 82, 72, 255), F_MONO, "rm")
    d.line((50, 122, UW - 50, 122), fill=(99, 119, 105, 255), width=4)
    fs = 178
    right = UW - 104
    if expr:
        text(d, (right, 470), expr, 226, (24, 42, 34, 255), F_BLACK, "rm")
    else:
        text(d, (right, 470), "0", 226, (24, 42, 34, 255), F_BLACK, "rm")
    if caret:
        bar = Image.new("RGBA", (18, 196), (24, 42, 34, 210))
        im.alpha_composite(bar, (min(UW - 46, right + 14), 372))
    text(d, (66, 810), "TYPE  EXPRESSION", 36, (70, 90, 79, 255), F_MONO, "lm")
    for i in range(10):
        d.rectangle((1200 + i * 30, 796, 1218 + i * 30, 824), fill=(80, 100, 88, 255) if i % 2 else (146, 162, 143, 255))
    return im


# ---------------------------------------------------------------------------
# Camera / photo state
# ---------------------------------------------------------------------------
def ui_photo(scan_u=None, reading=False, captions=True) -> Image.Image:
    im = ui_background().copy()
    d = ImageDraw.Draw(im)
    header(d, "CAMERA  /  PHOTO")
    box = (236, 126, 1364, 856)
    # frame backing
    rr(d, box, 38, fill=(7, 17, 32, 255), outline=BORDER, width=3)
    paste_paper(im, (800, 505), 0.92, -3.5, shadow=True)
    d = ImageDraw.Draw(im)
    brackets(d, (box[0] + 42, box[1] + 110, box[2] - 42, box[3] - 38), arm=58, width=10, col=MINT)
    # top left chip / top right chip
    pill(d, box[0] + 34, box[1] + 28, "PHOTO", 30, INK, AMBER, padx=26, pady=12)
    if reading:
        pill(d, box[2] - 34, box[1] + 28, "READING…", 28, INK, MINT, padx=26, pady=13, anchor="r")
    else:
        pill(d, box[2] - 34, box[1] + 28, "not text yet", 28, SOFT, (16, 36, 62, 255), padx=26, pady=13, anchor="r")
    if scan_u is not None:
        draw_scan_overlay(im, (box[0] + 42, box[1] + 110, box[2] - 42, box[3] - 38), scan_u)
    if captions:
        text(d, (UW / 2, 880), "Still just pixels. No text to edit.", 26, MUTED, F_SEMI, "mm")
    return im


def draw_scan_overlay(canvas, box, u, col=MINT):
    d = ImageDraw.Draw(canvas)
    x0, y0, x1, y1 = box
    y = int(y0 + (y1 - y0) * max(0.0, min(1.0, u)))
    h = 150
    grad = Image.new("L", (1, h))
    for i in range(h):
        grad.putpixel((0, i), int(125 * (i / (h - 1)) ** 2.2))
    grad = grad.resize((x1 - x0, h))
    layer = Image.new("RGBA", (x1 - x0, h), (col[0], col[1], col[2], 0))
    layer.putalpha(grad)
    canvas.alpha_composite(layer, (x0, y - h))
    d = ImageDraw.Draw(canvas)
    d.line((x0, y, x1, y), fill=col, width=11)
    d.ellipse((x0 - 9, y - 9, x0 + 9, y + 9), fill=WHITE)
    d.ellipse((x1 - 9, y - 9, x1 + 9, y + 9), fill=WHITE)


# ---------------------------------------------------------------------------
# Recognised / editable text state (small screen, good moment)
# ---------------------------------------------------------------------------
def ui_recognized(t: float = 0.0, reveal: float = 1.0) -> Image.Image:
    im = ui_background().copy()
    d = ImageDraw.Draw(im)
    header(d, "SCAN  /  EDITABLE TEXT")
    # left photo
    pbox = (34, 126, 572, 858)
    rr(d, pbox, 34, fill=(8, 19, 35, 255), outline=BORDER, width=3)
    paste_paper(im, (303, 512), 0.78, -3.0, shadow=True)
    d = ImageDraw.Draw(im)
    pill(d, pbox[0] + 26, pbox[1] + 24, "PHOTO", 24, INK, AMBER, padx=20, pady=9)
    # recognised check badge on photo
    rr(d, (pbox[2] - 108, pbox[1] + 22, pbox[2] - 22, pbox[1] + 86), 32, fill=MINT)
    d.line((pbox[2] - 84, pbox[1] + 54, pbox[2] - 68, pbox[1] + 69, pbox[2] - 42, pbox[1] + 40), fill=INK, width=8, joint="curve")

    # right text editor panel
    rbox = (606, 126, 1566, 858)
    rr(d, rbox, 36, fill=(11, 27, 49, 255), outline=(35, 74, 120, 255), width=3)
    # accent line top
    d.line((648, 184, 648, 220), fill=MINT, width=6)
    text(d, (668, 202), "EDITABLE TEXT", 28, MINT, F_BOLD, "lm")
    # field
    fbox = (646, 248, 1528, 520)
    rr(d, fbox, 30, fill=(7, 20, 37, 255), outline=(66, 130, 122, 255), width=4)
    expr = "3 + 4 × 2"
    fs = 134
    text(d, (694, 384), expr, fs, WHITE, F_BLACK, "lm")
    wtxt = tw(d, expr, fs, F_BLACK)
    # selection underline
    d.line((694, 466, 694 + wtxt, 466), fill=(122, 255, 197, 150), width=5)
    # caret
    if (int(t * 2.2) % 2) == 0:
        cx = 694 + wtxt + 24
        d.rounded_rectangle((cx, 300, cx + 9, 458), 4, fill=MINT)
    # edit affordances row
    pill(d, 652, 566, "EDIT", 28, INK, MINT, padx=28, pady=13)
    pill(d, 802, 566, "COPY", 28, SOFT, (17, 39, 68, 255), padx=28, pady=13)
    pill(d, 964, 566, "CLEAR", 28, SOFT, (17, 39, 68, 255), padx=28, pady=13)
    text(d, (656, 686), "Recognised from the photo.", 32, SOFT, F_SEMI, "lm")
    text(d, (656, 740), "Tap the line to change it.", 28, MUTED, F_REG, "lm")
    # small decorative rule dots
    for i in range(3):
        d.ellipse((656 + i * 28, 812, 670 + i * 28, 826), fill=(38, 76, 118, 255))
    if reveal < 1.0:
        # quick scan flash mask from right
        w = int(UW * (1 - reveal) * 0.55)
        if w > 0:
            d.rectangle((UW - w, 92, UW, UH), fill=(122, 255, 197, 38))
    return im


# ---------------------------------------------------------------------------
# Cramped small-screen editor (stage 4 before)
# ---------------------------------------------------------------------------
def ui_cramped(t: float = 0.0, keyboard: float = 1.0, squeeze: float = 1.0) -> Image.Image:
    im = ui_background().copy()
    d = ImageDraw.Draw(im)
    header(d, "EDIT")
    # photo panel, deliberately wide & cropped by keyboard
    pbox = (22, 116, 776, 882)
    rr(d, pbox, 30, fill=(8, 19, 35, 255), outline=BORDER, width=3)
    paste_paper(im, (398, 492), 0.90, -8.0, shadow=True)
    d = ImageDraw.Draw(im)
    pill(d, pbox[0] + 22, pbox[1] + 20, "PHOTO", 24, INK, AMBER, padx=18, pady=8)
    # squeeze label
    # right editor: too narrow, text wraps and is clipped by the keypad
    rbox = (798, 116, 1578, 500)
    rr(d, rbox, 28, fill=(11, 27, 49, 255), outline=(122, 92, 44, 255), width=4)
    text(d, (830, 162), "EDITABLE TEXT", 24, AMBER, F_BOLD, "lm")
    # amber warning dot
    d.ellipse((1524, 150, 1548, 174), fill=AMBER)
    text(d, (1536, 162), "!", 22, INK, F_BLACK, "mm")
    fbox = (824, 204, 1552, 496)
    rr(d, fbox, 24, fill=(7, 20, 37, 255), outline=(59, 92, 132, 255), width=3)
    fs = 102
    text(d, (852, 292), "3 + 4", fs, WHITE, F_BLACK, "lm")
    text(d, (852, 414), "× 2", fs, WHITE, F_BLACK, "lm")
    # caret hangs at the clipped line end
    if (int(t * 2.5) % 2) == 0:
        d.rounded_rectangle((1110, 362, 1118, 456), 4, fill=MINT)
    d.line((852, 470, 1520, 470), fill=(70, 98, 134, 255), width=3)

    # keypad slides up from bottom and takes most of the space
    ky0 = int(900 - 448 * keyboard)
    kbox = (0, ky0, UW, UH + 20)
    rr(d, (14, ky0, UW - 14, UH + 40), 34, fill=(10, 25, 46, 255), outline=(44, 88, 140, 255), width=4)
    # top border glow
    d.line((46, ky0 + 2, UW - 46, ky0 + 2), fill=(96, 150, 218, 255), width=4)
    rows = [["7", "8", "9", "÷", "DEL"], ["4", "5", "6", "×", "AC"], ["1", "2", "3", "+", "−"], ["0", ".", "(", ")", "OK"]]
    cols_x = [40, 342, 644, 946, 1248]
    kw, kh = 286, 88
    for ri, row in enumerate(rows):
        y = ky0 + 42 + ri * 100
        for ci, lab in enumerate(row):
            x = cols_x[ci]
            active = lab == "OK"
            rr(d, (x, y, x + kw, y + kh), 44, fill=MINT if active else (20, 46, 80, 255), outline=None if active else (47, 85, 132, 255), width=3)
            text(d, (x + kw / 2, y + kh / 2 - 1), lab, 44 if len(lab) < 3 else 36, INK if active else WHITE, F_BOLD, "mm")
    return im


# ---------------------------------------------------------------------------
# High-res spacious editor (stage 4 after / stage 5)
# ---------------------------------------------------------------------------
def ui_spacious(t: float = 0.0, scan_on_photo: float | None = None, focus: str = "edit") -> Image.Image:
    im = ui_background().copy()
    d = ImageDraw.Draw(im)
    header(d, "EDIT  /  HIGH-RES DISPLAY")
    # left photo panel
    pbox = (34, 118, 562, 864)
    rr(d, pbox, 34, fill=(8, 19, 35, 255), outline=BORDER, width=3)
    paste_paper(im, (298, 462), 0.74, -3.0, shadow=True)
    d = ImageDraw.Draw(im)
    pill(d, pbox[0] + 24, pbox[1] + 24, "PHOTO", 24, INK, AMBER, padx=20, pady=9)
    text(d, (pbox[0] + 34, pbox[3] - 38), "3 + 4 × 2", 32, SOFT, F_PRINT, "lm")
    if scan_on_photo is not None:
        draw_scan_overlay(im, (pbox[0] + 24, pbox[1] + 96, pbox[2] - 24, pbox[3] - 74), scan_on_photo)
        d = ImageDraw.Draw(im)

    # right editor panel
    rbox = (590, 118, 1566, 864)
    rr(d, rbox, 36, fill=(11, 27, 49, 255), outline=(35, 74, 120, 255), width=3)
    # label row
    d.ellipse((632, 170, 654, 192), fill=MINT)
    text(d, (670, 181), "EDITABLE TEXT", 28, MINT, F_BOLD, "lm")
    pill(d, 1528, 148, "ON DEVICE", 22, SOFT, (17, 39, 68, 255), padx=22, pady=11, anchor="r")
    # expression field
    fbox = (626, 220, 1530, 432)
    rr(d, fbox, 28, fill=(7, 20, 37, 255), outline=(66, 130, 122, 255), width=4)
    expr = "3 + 4 × 2"
    fs = 122
    ex_x, ex_y = 672, 325
    text(d, (ex_x, ex_y), expr, fs, WHITE, F_BLACK, "lm")
    wtxt = tw(d, expr, fs, F_BLACK)
    d.line((ex_x, ex_y + 76, ex_x + wtxt, ex_y + 76), fill=(122, 255, 197, 150), width=5)
    if (int(t * 2.2) % 2) == 0:
        cx = ex_x + wtxt + 24
        d.rounded_rectangle((cx, ex_y - 76, cx + 8, ex_y + 72), 4, fill=MINT)
    # keypad (comfortable, compact, plenty of margin)
    rows = [["7", "8", "9", "÷", "DEL"], ["4", "5", "6", "×", "AC"], ["1", "2", "3", "+", "−"], ["0", ".", "(", ")", "OK"]]
    cols_x = [648, 824, 1000, 1176, 1352]
    kw, kh = 160, 68
    for ri, row in enumerate(rows):
        y = 478 + ri * 84
        for ci, lab in enumerate(row):
            x = cols_x[ci]
            active = lab == "OK"
            rr(d, (x, y, x + kw, y + kh), 34, fill=MINT if active else (19, 43, 75, 255), outline=None if active else (45, 82, 128, 255), width=3)
            text(d, (x + kw / 2, y + kh / 2 - 1), lab, 36 if len(lab) < 3 else 28, INK if active else WHITE, F_BOLD, "mm")
    return im


# ---------------------------------------------------------------------------
# Hint state (high-res display, final payoff)
# ---------------------------------------------------------------------------
def ui_hint(t: float = 0.0, reveal: float = 1.0) -> Image.Image:
    im = ui_background().copy()
    d = ImageDraw.Draw(im)
    header(d, "SCAN  /  ONE HINT", accent=MINT)
    # left photo panel
    pbox = (34, 118, 526, 864)
    rr(d, pbox, 34, fill=(8, 19, 35, 255), outline=BORDER, width=3)
    paste_paper(im, (280, 456), 0.68, -3.0, shadow=True)
    d = ImageDraw.Draw(im)
    pill(d, pbox[0] + 24, pbox[1] + 24, "PHOTO", 24, INK, AMBER, padx=20, pady=9)
    brackets(d, (pbox[0] + 20, pbox[1] + 92, pbox[2] - 20, pbox[3] - 24), arm=34, width=7, col=MINT)
    # recognized line chip at top right
    text(d, (572, 166), "3 + 4 × 2", 64, WHITE, F_BLACK, "lm")
    wtxt = tw(d, "3 + 4 × 2", 64, F_BLACK)
    pill(d, 572 + wtxt + 24, 136, "READ", 22, INK, MINT, padx=18, pady=11)
    # hint card
    yoff = int((1 - reveal) * 60)
    cbox = (554, 236 + yoff, 1566, 850 + yoff)
    # soft glow behind card
    glow = Image.new("RGBA", (1080, 740), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rounded_rectangle((30, 30, 980, 690), 60, fill=(122, 255, 197, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(38))
    im.alpha_composite(glow, (int(cbox[0] - 20), int(cbox[1] - 32)))
    d = ImageDraw.Draw(im)
    rr(d, cbox, 44, fill=MINT, outline=(205, 255, 232, 255), width=4)
    # label one hint
    pill(d, cbox[0] + 46, cbox[1] + 38, "ONE HINT", 28, MINT, INK, padx=26, pady=12)
    # text
    text(d, (cbox[0] + 54, cbox[1] + 192), "Multiply first:", 98, INK, F_BLACK, "lm")
    text(d, (cbox[0] + 46, cbox[1] + 392), "4 × 2 = 8", 176, INK, F_BLACK, "lm")
    # small confirmation tick at lower right
    cx, cy = cbox[2] - 92, cbox[3] - 92
    d.ellipse((cx - 36, cy - 36, cx + 36, cy + 36), fill=INK)
    d.line((cx - 16, cy, cx - 4, cy + 13, cx + 19, cy - 14), fill=MINT, width=8, joint="curve")
    return im


if __name__ == "__main__":
    # quick preview sheet of all simulated UI screens
    previews = [
        ("lcd_typed", ui_lcd("3 + 4 ×")),
        ("photo", ui_photo(scan_u=0.55, reading=True)),
        ("recognized", ui_recognized(0.3)),
        ("cramped", ui_cramped(0.3)),
        ("spacious", ui_spacious(0.3)),
        ("hint", ui_hint(0.3)),
    ]
    sh = Image.new("RGB", (1600, 3 * 450), (4, 9, 18))
    for i, (name, im) in enumerate(previews):
        sh.paste(im.convert("RGB").resize((800, 450), Image.Resampling.LANCZOS), ((i % 2) * 800, (i // 2) * 450))
    out = os.path.join(ROOT, "ui", "_ui_preview.jpg")
    sh.save(out, quality=92)
    print(out)
