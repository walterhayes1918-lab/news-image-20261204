#!/usr/bin/env python3
"""Entry generator for the make.fun news-image bounty news-image-20261204.

Draws a one-page newspaper front page, 1024x1024, summing up the world
news of Friday 4 December 2026. Pure Python standard library: the bitmap
font, the rasteriser and the PNG encoder below are all written from
scratch for this entry. No network, no clock, no randomness -- two runs
produce byte-identical output.
"""

import os
import struct
import zlib

W = 1024
H = 1024

# ---- palette: restrained newspaper tones -------------------------------
PAPER = (243, 238, 224)      # off-white paper
INK = (24, 24, 28)           # near-black ink
NAVY = (26, 40, 74)          # masthead / footer band
NAVY_DARK = (18, 29, 56)
RED = (156, 26, 26)          # lead-story accent
GOLD = (216, 180, 96)        # masthead date
RULE = (120, 110, 92)        # thin divider
GREY = (96, 96, 96)          # secondary text
SKY_TOP = (46, 58, 86)
SKY_MID = (94, 84, 96)
SKY_LOW = (198, 122, 66)     # dusk glow at the horizon
SILHOUETTE = (28, 34, 50)
FACADE = (216, 205, 178)     # opera house stone
FACADE_DARK = (178, 164, 132)
MALL = (104, 108, 118)
SMOKE = (112, 110, 104)
SMOKE_DARK = (82, 80, 76)
FIRE = (224, 110, 40)
FIRE_HOT = (240, 178, 60)
BEAM = (232, 216, 138)
WINDOW_LIT = (240, 200, 90)

# ---- 5x7 bitmap font, drawn from scratch -------------------------------
# Each glyph is 7 rows of 5 bits, "1" = ink. Two sizes are produced by
# scaling these cells (scale 5 for display headlines, 3 for strip
# headlines, 2 for body copy).
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "\u2013": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
}

# ---- canvas ------------------------------------------------------------
img = bytearray(W * H * 3)


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        img[i] = color[0]
        img[i + 1] = color[1]
        img[i + 2] = color[2]


def fill_rect(x, y, w, h, color):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    r, g, b = color
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            img[i] = r
            img[i + 1] = g
            img[i + 2] = b


def hline(x, y, length, color):
    fill_rect(x, y, length, 1, color)


def vline(x, y, length, color):
    fill_rect(x, y, 1, length, color)


def line(x0, y0, x1, y1, color):
    """Bresenham line."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        set_px(x0, y0, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def fill_circle(cx, cy, r, color):
    for yy in range(cy - r, cy + r + 1):
        half = int((r * r - (yy - cy) * (yy - cy)) ** 0.5) if abs(yy - cy) <= r else 0
        if half > 0:
            fill_rect(cx - half, yy, half * 2 + 1, 1, color)


def fill_triangle(x0, y0, x1, y1, x2, y2, color):
    """Scanline-filled triangle."""
    pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
    (ax, ay), (bx, by), (cx, cy) = pts
    if ay == cy:
        return
    for y in range(ay, cy + 1):
        if y < by:
            t1 = (y - ay) / (by - ay) if by != ay else 0.0
            xa = ax + (bx - ax) * t1
        else:
            t1 = (y - by) / (cy - by) if cy != by else 0.0
            xa = bx + (cx - bx) * t1
        t2 = (y - ay) / (cy - ay)
        xb = ax + (cx - ax) * t2
        x_left, x_right = int(min(xa, xb)), int(max(xa, xb))
        fill_rect(x_left, y, x_right - x_left + 1, 1, color)


def vgrad_rect(x, y, w, h, top, bottom):
    """Vertical colour gradient."""
    for yy in range(h):
        t = yy / max(1, h - 1)
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        fill_rect(x, y + yy, w, 1, c)


def blend(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


# ---- text --------------------------------------------------------------
CHAR_W = 6  # 5 glyph columns + 1 column of tracking


def text_width(s, scale):
    if not s:
        return 0
    return len(s) * CHAR_W * scale - scale


def draw_text(x, y, s, scale, color):
    s = s.upper()  # the bitmap font only defines capitals; fold case here
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(cx + col * scale, y + row * scale, scale, scale, color)
        cx += CHAR_W * scale
    return cx


def draw_text_centered(cx, y, s, scale, color):
    draw_text(cx - text_width(s, scale) // 2, y, s, scale, color)


def wrap_lines(text, scale, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w pixels."""
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def draw_para(x, y, text, scale, color, max_w, leading):
    yy = y
    for ln in wrap_lines(text, scale, max_w):
        draw_text(x, yy, ln, scale, color)
        yy += 7 * scale + leading
    return yy


# ---- the Kyiv lead scene -----------------------------------------------
def draw_scene(x, y, w, h):
    # dusk sky: dark blue-grey down to a burning orange horizon
    vgrad_rect(x, y, w, h, SKY_TOP, SKY_LOW)
    # (searchlight beams were tried and removed: against this low skyline
    # only their tips cleared the rooftops, reading as spikes. The dusk
    # gradient, lit windows and fire glow carry the night-sky light.)
    horizon = y + h - 96
    ground_y = y + h - 26

    # distant skyline silhouettes
    towers = [
        (0, 52, 46), (52, 78, 60), (118, 60, 44), (168, 92, 70),
        (244, 66, 52), (302, 84, 58), (366, 58, 40), (412, 74, 66),
        (484, 60, 48), (540, 88, 62), (608, 64, 46), (660, 78, 58),
        (724, 58, 42), (772, 86, 64), (842, 62, 48), (896, 76, 56),
        (958, 56, 40),
    ]
    for tx, th, tw in towers:
        fill_rect(x + tx, horizon - th, tw, th + 70, SILHOUETTE)
    # a few lit windows in the towers
    for wx, wy in [(14, horizon - 40), (70, horizon - 62), (130, horizon - 44),
                   (262, horizon - 50), (322, horizon - 68), (430, horizon - 58),
                   (556, horizon - 72), (676, horizon - 62), (740, horizon - 42),
                   (856, horizon - 70), (912, horizon - 58), (972, horizon - 40)]:
        fill_rect(x + wx, wy, 7, 9, WINDOW_LIT)

    # --- National Opera House facade, centre-left ---
    ox, ow = x + 150, 300
    o_top = horizon - 118
    fill_rect(ox, o_top, ow, 118, FACADE)
    fill_triangle(ox - 12, o_top, ox + ow + 12, o_top, ox + ow // 2, o_top - 34,
                  FACADE_DARK)
    fill_rect(ox - 12, o_top - 6, ow + 24, 6, FACADE_DARK)
    # colonnade: six columns with a dark recessed wall behind
    fill_rect(ox + 16, o_top + 26, ow - 32, 66, (52, 46, 52))
    for i in range(6):
        cx0 = ox + 26 + i * 44
        fill_rect(cx0, o_top + 22, 14, 72, FACADE)
        fill_rect(cx0, o_top + 14, 18, 8, FACADE_DARK)
    # steps
    fill_rect(ox - 6, horizon - 8, ow + 12, 8, FACADE_DARK)
    # damage: a dark gash across the facade's right side + fallen rubble
    fill_triangle(ox + 236, o_top + 30, ox + 268, o_top + 44, ox + 244, o_top + 92,
                  (40, 34, 36))
    fill_rect(ox + 232, horizon - 16, 66, 16, (58, 50, 46))

    # --- Oasis shopping mall, right ---
    mx, mw = x + 620, 300
    m_top = horizon - 82
    fill_rect(mx, m_top, mw, 82, MALL)
    fill_rect(mx, m_top, mw, 10, (70, 72, 80))
    # glass front, half shattered dark
    fill_rect(mx + 18, m_top + 22, mw - 36, 34, (52, 62, 76))
    fill_rect(mx + 150, m_top + 22, 90, 34, (30, 30, 34))
    draw_text(mx + 70, m_top - 26, "OASIS", 2, PAPER)
    # fire glow at the mall entrance
    fill_circle(mx + 120, horizon - 6, 34, FIRE)
    fill_circle(mx + 120, horizon - 6, 20, FIRE_HOT)
    fill_circle(mx + 210, horizon - 4, 22, FIRE)
    fill_circle(mx + 210, horizon - 4, 12, FIRE_HOT)

    # --- smoke columns rising from both buildings ---
    def smoke_column(bx, base_y, top_limit, seed):
        # dense, heavily overlapping puffs so the column reads as one
        # plume; stops before any puff would cross the top of the scene
        yy = base_y
        r = 18
        step = 0
        while yy - r > top_limit:
            wob = ((step * 29 + seed) % 25) - 12
            col = SMOKE if step % 2 == 0 else SMOKE_DARK
            fill_circle(bx + wob, yy, r, col)
            yy -= 10
            r = min(30, r + 2)
            step += 1

    # smoke columns rising from both buildings; capped at the top of the
    # scene so the smoke never covers the headline above it
    smoke_column(x + 400, o_top + 10, y + 4, 11)
    smoke_column(x + 850, m_top + 6, y + 4, 29)
    smoke_column(x + 90, horizon - 30, y + 4, 47)

    # ground strip
    fill_rect(x, ground_y, w, h - (ground_y - y), (16, 18, 26))
    # thin red rule under the scene
    fill_rect(x, y + h - 2, w, 2, RED)


# ---- page layout ---------------------------------------------------------
def draw_page():
    fill_rect(0, 0, W, H, PAPER)

    # masthead band
    fill_rect(0, 0, W, 100, NAVY)
    fill_rect(0, 100, W, 4, GOLD)
    draw_text_centered(W // 2, 16, "THE WORLD IN ONE PICTURE", 4, PAPER)
    draw_text_centered(W // 2, 62, "FRIDAY 4 DECEMBER 2026", 3, GOLD)

    # lead headline
    draw_text_centered(W // 2, 122, "KYIV HIT FOR A THIRD DAY", 5, RED)
    fill_rect(32, 168, W - 64, 3, INK)

    # standfirst, two factual lines
    draw_para(48, 182,
              "Missile strike hits Oasis shopping mall in Kyiv \u2014 four killed "
              "at the mall, five in the capital",
              2, INK, W - 96, 6)
    draw_para(48, 224,
              "At least 33 civilians killed in three days of strikes; opera house "
              "badly damaged, musician killed",
              2, INK, W - 96, 6)

    # lead scene
    draw_scene(32, 268, W - 64, 268)

    # supporting strips
    strips = [
        ("HUANG GRILLED IN SENATE",
         "Nvidia chief faces US senators over alleged chip smuggling to China"),
        ("KIM ENDS CHINA VISIT",
         "North Korea's leader wraps Beijing trip after talks with Xi Jinping"),
        ("INDIA PASSES WOMEN'S SEATS BILL",
         "Parliament approves women's reservation and delimitation bills"),
        ("STORM FLOODS GAZA CAMPS",
         "Winter rain kills a child and wrecks shelters of displaced families"),
        ("STRONGEST EL NINO ON RECORD",
         "UN: the strongest El Nino ever recorded set to peak in December-January"),
        ("BITCOIN TUMBLES 14%",
         "Cryptocurrency slides sharply as security warning dents sentiment"),
    ]
    y = 556
    for head, summary in strips:
        fill_rect(32, y, 8, 52, RED)
        draw_text(56, y + 2, head, 3, INK)
        draw_text(56, y + 30, summary, 2, GREY)
        y += 64
        if y < 950:
            hline(32, y - 8, W - 64, RULE)

    # footer band repeats the day
    fill_rect(0, 952, W, H - 952, NAVY)
    draw_text_centered(W // 2, 976, "FRIDAY 4 DECEMBER 2026", 3, PAPER)


# ---- PNG encoder (signature / IHDR / IDAT / IEND, CRC via zlib) --------
def chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def encode_png():
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for yy in range(H):
        raw.append(0)  # filter type 0: none, scanline as-is
        start = yy * W * 3
        raw += img[start:start + W * 3]
    idat = zlib.compress(bytes(raw), 9)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", idat)
    png += chunk(b"IEND", b"")
    return png


def main():
    draw_page()
    data = encode_png()
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
