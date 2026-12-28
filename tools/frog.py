"""The canvas and the frog. Everything is drawn a pixel at a time, at the bar's own size."""
import math
import numpy as np

W, H = 72, 16


def hexc(s):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


class Canvas:
    """72x16 RGBA. What is never drawn on stays clear, so the numbers beside the scene show through."""

    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), np.uint8)

    def px(self, x, y, c, k=1.0):
        x, y = int(math.floor(x + .5)), int(math.floor(y + .5))
        if not (0 <= x < self.w and 0 <= y < self.h) or k <= 0:
            return
        old = self.a[y, x]
        if k >= 1:
            self.a[y, x] = (*c, 255)
        elif old[3] == 0:
            # Over the numbers a glow is a darker solid pixel: soft alpha costs the bar more and looks the same.
            self.a[y, x] = (*(int(v * k) for v in c), 255)
        else:
            self.a[y, x] = (*(int(o + (v - o) * k) for o, v in zip(old[:3].tolist(), c)), 255)

    def rect(self, x, y, w, h, c, k=1.0):
        for j in range(h):
            for i in range(w):
                self.px(x + i, y + j, c, k)

    def line(self, x0, y0, x1, y1, c, k=1.0):
        n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
        for i in range(n + 1):
            self.px(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, c, k)

    def disc(self, cx, cy, r, c, k=1.0):
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + r * .3:
                    self.px(x, y, c, k)

    def ring(self, cx, cy, r, c, k=1.0):
        for i in range(48):
            self.px(cx + r * math.cos(i * math.pi / 24), cy + r * math.sin(i * math.pi / 24), c, k)

    def art(self, x, y, rows, pal, k=1.0, flip=False):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row[::-1] if flip else row):
                if ch in pal:
                    self.px(x + i, y + j, pal[ch], k)


INK = hexc("06210F")
WHITE = hexc("FFFFFF")
PINK = hexc("FF6F91")
RED = hexc("F0314A")
SKINS = {
    "green": dict(G=hexc("45C43C"), L=hexc("9BEF4E"), D=hexc("1B8234"), Y=hexc("E9F7A6"), y=hexc("BFD873"), P=hexc("FF7C8C")),
    "cold": dict(G=hexc("3FB88E"), L=hexc("8FEBC6"), D=hexc("1B7466"), Y=hexc("DDF4E4"), y=hexc("A9CFC8"), P=hexc("FF6A7E")),
    "ice": dict(G=hexc("4E9FE8"), L=hexc("A6DBFF"), D=hexc("2563B0"), Y=hexc("E3F4FF"), y=hexc("A5CBEA"), P=hexc("8FC1FF")),
    "soot": dict(G=hexc("4B4B4B"), L=hexc("7A7A7A"), D=hexc("2A2A2A"), Y=hexc("8C8C80"), y=hexc("66665E"), P=hexc("5C4444")),
    "warm": dict(G=hexc("6CC43C"), L=hexc("B9EF4E"), D=hexc("33822F"), Y=hexc("F9F0A6"), y=hexc("DCCB73"), P=hexc("FF5A4C")),
}

DOME = [".LLG.", "GWWWG", "GWWWG", "GWWWG"]
LIDS = {
    "blink": [".LLG.", "GGGGG", "GKKKG", "GGGGG"],
    "happy": [".LLG.", "GGKGG", "GKGKG", "GGGGG"],
    "sleep": [".LLG.", "GGGGG", "GKGKG", "GGKGG"],
    "x": [".LLG.", "GKGKG", "GGKGG", "GKGKG"],
    "heart": [".LLG.", "GRGRG", "GRRRG", "GGRGG"],
    "star": [".LLG.", "GWSWG", "GSSSG", "GWSWG"],
    "weary": [".LLG.", "GGGGG", "KKKKK", "GWKWG"],
    "half": [".LLG.", "GGGGG", "GKKKG", "GWKKG"],
}
FACE = [
    ".GGGGGGGGGGGGLL.",
    "GGGGGGGGGGGGGGLL",
    "GPPGGGGGGGGGGPPL",
    "DGGGGGGGGGGGGGGG",
    ".DDGGGGGGGGGGGG.",
]
BODY = ["..DGYYYYYYYYGG..", ".DGGYYYYYYYYGGL.", "DGGDyYYYYYYyDGGL"]
MOUTHS = {  # row, column: face rows
    "smile": ["....K......K....", ".....KKKKKK....."],
    "grin": ["....KKKKKKKK....", "....KRRRRRRK....", ".....KKKKKK....."],
    "open": [".....KKKKKK.....", ".....KRRRRK.....", "......KKKK......"],
    "o": [".......KK.......", ".......KK......."],
    "flat": ["................", ".....KKKKKK....."],
    "wavy": [".....K.KK.K.....", "......K..K......"],
    "wavy2": ["......K..K......", ".....K.KK.K....."],
    "frown": [".....KKKKKK.....", "....K......K...."],
    "cat": ["....K..KK..K....", ".....KK..KK....."],
    "none": [],
}


def frog(c, x, y, eyes="open", look=(None, 0), mouth="smile", duck=0, skin="green", arms="", coat=None, legs=0, blush=False, k=1.0):
    """The frog from the front, 16 wide and 12 high; x, y is its top left. `duck` sinks the head into the body
    (1 is a breath, more is a squash) and `legs` stretches them out under it, for a leap."""
    s = dict(SKINS[skin], K=INK, W=WHITE, R=RED, S=hexc("FFD23C"))
    if blush:
        s["P"] = hexc("FF3F6E")
    # Legs and body stay on the ground, the head moves.
    b = dict(s)
    if coat:
        b.update(Y=coat[0], y=coat[1], G=coat[0], D=coat[1], L=coat[2])
    c.art(x, y + 9, BODY[:2], b, k)
    if legs:
        for i in range(legs):
            for q, col in ((2, "D"), (3, "G"), (12, "G"), (13, "L")):
                c.px(x + q, y + 11 + i, s[col], k)
        c.art(x, y + 11 + legs, [".LGG........LGG."], s, k)
    else:
        c.art(x, y + 11, BODY[2:], dict(b, L=s["L"], G=s["G"], D=s["D"]) if not coat else dict(b, G=s["G"], D=s["D"], L=s["L"]), k)
    hy = y + duck
    c.art(x, hy + 4, FACE, s, k)
    for side, ex in ((0, x + 1), (1, x + 10)):
        if eyes in LIDS:
            c.art(ex, hy, LIDS[eyes], s, k, flip=False)
            continue
        c.art(ex, hy, DOME, s, k)
        if eyes == "wide":
            c.px(ex + 2, hy + 2, INK, k)
        elif eyes == "wink" and side:
            c.art(ex, hy, LIDS["happy"], s, k)
        else:
            lx = look[0] if look[0] is not None else (1 if side == 0 else 0)
            c.rect(ex + 1 + lx, hy + 1 + (1 if look[1] == 0 else 0 if look[1] < 0 else 1), 2, 2, INK, k)
    c.art(x, hy + 6, MOUTHS[mouth], s, k)
    hand, arm = s["L"], (coat[0] if coat else s["G"])
    if "l" in arms:  # left arm up
        c.line(x, y + 9, x - 2, y + 5, arm, k); c.rect(x - 3, y + 3, 2, 2, hand, k)
    if "r" in arms:
        c.line(x + 15, y + 9, x + 17, y + 5, arm, k); c.rect(x + 17, y + 3, 2, 2, hand, k)
    if "h" in arms:  # both hold something in front
        c.rect(x + 3, y + 9, 2, 2, hand, k); c.rect(x + 11, y + 9, 2, 2, hand, k)
    if "c" in arms:  # over the eyes
        c.art(x + 1, hy + 1, ["LLLLL", "GLGLG", "GGGGG"], s, k); c.art(x + 10, hy + 1, ["LLLLL", "GLGLG", "GGGGG"], s, k)


# ------------------------------------------------------------------------------------------------ what it wears

def shades(c, x, y, glint=-1, k=1.0):
    """Sunglasses over the eyes; y is the top of the eyes. `glint` runs 0..5 across the lenses."""
    f, l, h = hexc("FF9A1F"), hexc("2A1650"), hexc("7A4BE0")
    c.rect(x + 6, y + 2, 4, 1, f, k)
    for ex in (x, x + 9):
        c.rect(ex, y + 1, 7, 1, f, k); c.rect(ex, y + 2, 1, 2, f, k); c.rect(ex + 6, y + 2, 1, 2, f, k)
        c.rect(ex + 1, y + 2, 5, 2, l, k); c.px(ex + 1, y + 2, h, k); c.px(ex + 2, y + 2, h, k); c.px(ex + 1, y + 3, h, k)
        c.rect(ex + 1, y + 4, 5, 1, f, k)
        if 0 <= glint < 6:
            c.px(ex + 1 + glint, y + 2, WHITE); c.px(ex + glint, y + 3, WHITE)


def beanie(c, x, y, k=1.0, col=("E8384F", "FF7A86", "A31D3A")):
    m, l, d = map(hexc, col)
    c.rect(x + 7, y - 2, 2, 1, WHITE, k)
    c.rect(x + 5, y - 1, 6, 1, m, k); c.px(x + 10, y - 1, l, k); c.px(x + 5, y - 1, d, k)
    c.rect(x + 3, y, 10, 1, m, k); c.rect(x + 10, y, 2, 1, l, k); c.px(x + 3, y, d, k)
    c.rect(x + 2, y + 1, 12, 1, hexc("FFE9E2"), k)


def scarf(c, x, y, t=0.0, k=1.0, col=("E8384F", "FF7A86", "A31D3A"), wind=0):
    """Round the neck, y is the top of the eyes with the head's duck in it. The end flutters with wind."""
    m, l, d = map(hexc, col)
    for i in range(12):
        c.px(x + 2 + i, y + 9, l if i % 4 == 3 else m, k)
    if wind:
        for i in range(8):
            yy = y + 9 + math.sin(t * 2 * math.pi - i * .9) * min(i, 3) * .55
            c.px(x + 13 + i, yy, l if i % 3 == 2 else m, k); c.px(x + 13 + i, yy + 1, d, k)
    else:
        c.rect(x + 11, y + 10, 2, 2, m, k); c.px(x + 11, y + 11, l, k)


def hood(c, x, y, k=1.0):
    """The raincoat's hood, round the face."""
    m, l, d = hexc("FFC21A"), hexc("FFE878"), hexc("C98500")
    c.rect(x + 1, y - 1, 9, 1, m, k); c.rect(x + 10, y - 1, 5, 1, l, k); c.rect(x + 4, y - 2, 8, 1, m, k); c.rect(x + 9, y - 2, 3, 1, l, k)
    c.rect(x + 6, y, 4, 4, d, k)
    for q, col in ((x, d), (x + 15, l)):
        c.rect(q, y, 1, 4, col, k)
    c.rect(x - 1, y + 2, 1, 6, d, k); c.rect(x + 16, y + 2, 1, 6, m, k)
    c.rect(x, y + 8, 2, 1, d, k); c.rect(x + 14, y + 8, 2, 1, m, k)


def nightcap(c, x, y, sway=0, k=1.0):
    m, l, d = hexc("5B62E8"), hexc("98A0FF"), hexc("3338A0")
    c.rect(x + 3, y, 10, 1, m, k); c.rect(x + 2, y + 1, 12, 1, WHITE, k)
    c.rect(x + 5, y - 1, 8, 1, m, k); c.px(x + 11, y - 1, l, k); c.px(x + 5, y - 1, d, k)
    c.rect(x + 8, y - 2, 6, 1, m, k); c.px(x + 13, y - 2, l, k)
    c.px(x + 14, y - 1, m, k); c.px(x + 15, y, m, k); c.rect(x + 15, y + 1 + sway, 2, 2, WHITE, k)


def sunhat(c, x, y, k=1.0):
    m, l, d = hexc("F1C35B"), hexc("FFE59A"), hexc("B07F2C")
    c.rect(x + 5, y - 2, 6, 1, l, k); c.rect(x + 4, y - 1, 8, 1, m, k); c.rect(x + 4, y, 8, 1, RED, k)
    c.rect(x, y + 1, 16, 1, m, k); c.rect(x + 10, y + 1, 6, 1, l, k); c.rect(x, y + 1, 3, 1, d, k)


def heart(c, x, y, size=2, k=1.0, col=None):
    m, l = col or (hexc("FF3B6B"), hexc("FFA3B8"))
    rows = {1: [".M.", "MMM", ".M."], 2: ["MM.ML", "MMMMM", ".MMM.", "..M.."], 0: ["M"]}[size]
    if size == 1:
        rows = ["M.M", "MMM", ".M."]
    c.art(x, y, rows, dict(M=m, L=l), k)


def sparkle(c, x, y, r, col=hexc("FFF6B8")):
    c.px(x, y, WHITE)
    for i in range(1, r + 1):
        for dx, dy in ((i, 0), (-i, 0), (0, i), (0, -i)):
            c.px(x + dx, y + dy, col, 1 if i < r else .6)
