"""The weather pictures: 16x16 beside the numbers, 11x9 in the forecast, and what falls. 10 frames a second, 40 frames."""
import math
from frog import Canvas, hexc, WHITE
from scenes import CLOUD

N = 40
SUN, SUNL, SUND, RAY = hexc("FFC928"), hexc("FFF0A0"), hexc("F59A14"), hexc("FFAE1F")
DISC = ["..LL..", ".MMLL.", "MMMMLL", "DMMMML", ".DMMM.", "..DM.."]
BIG = ["..MLLL..", ".MMMLLL.", "MMMMMLLL", "MMMMMMLL", "DMMMMMML", "DMMMMMMM", ".DDMMMM.", "..DDMM.."]
PAL = dict(M=SUN, L=SUNL, D=SUND)
CL = dict(M=hexc("C3D0DE"), L=WHITE, D=hexc("8396AC"))
CD = dict(M=hexc("7D8CA3"), L=hexc("A9B7C9"), D=hexc("56647A"))
BIGCLOUD = ["....LLL.....", "..MMMLLL....", ".MMMMMLLLLL.", "MMMMMMMMMLLL", "DMMMMMMMMMMM", ".DDDDDDDDDD."]
SMALL = ["...LLL...", ".MMMLLLL.", "MMMMMMLLL", "DMMMMMMMM", ".DDDDDDD."]
MOON = ["..MMM..", ".MML...", "MML....", "MML....", "MMML..L", ".MMMLL.", "..MMM.."]
BIGMOON = ["...MMMM..", "..MML....", ".MML.....", "MMML.....", "MMML.....", "MMMML....", "MMMMML..L", ".MMMMLLL.", "..MMMMM.."]
MP = dict(M=hexc("F2D98C"), L=hexc("FFF6D0"))


def rays(c, x0, y0, n, i, size):
    """Eight rays round an n-wide disc; the straight and the slanted ones take turns to be long."""
    k = .5 + .5 * math.cos(i / N * 2 * math.pi)
    a, b = x0 - 2, x0 + n + 1
    m = x0 + n // 2
    for s in range(size):
        f = 1 if s == 0 else k
        for q in (m - 1, m):
            c.px(q, y0 - 2 - s, RAY, f); c.px(q, y0 + n + 1 + s, RAY, f)
            c.px(a - s, y0 + q - x0, RAY, f); c.px(b + s, y0 + q - x0, RAY, f)
    for s in range(max(1, size - 0)):
        f = (1 - k) if s else .9
        for p, q in ((x0 - s, y0 - s), (x0 + n - 1 + s, y0 - s), (x0 - s, y0 + n - 1 + s), (x0 + n - 1 + s, y0 + n - 1 + s)):
            c.px(p, q, RAY, f)


def drift(i, a=1.0):
    return round(a * math.sin(i / N * 2 * math.pi))


def star(c, x, y, i, off):
    c.px(x, y, hexc("DCE6FF"), .35 + .65 * abs(math.sin((i / N + off) * math.pi)))


def big(name, i):
    c = Canvas(16, 16)
    if name == "sun":
        c.art(4, 4, BIG, PAL); rays(c, 4, 4, 8, i, 2)
    elif name == "moon":
        c.art(3, 3, BIGMOON, MP); star(c, 12, 4, i, 0); star(c, 14, 8, i, .4); star(c, 10, 1, i, .7)
    elif name in ("partly", "npartly"):
        if name == "partly":
            c.art(7, 3, DISC, PAL); rays(c, 7, 3, 6, i, 1)
        else:
            c.art(7, 1, MOON, MP); star(c, 3, 3, i, 0); star(c, 14, 2, i, .5)
        c.art(1 + drift(i), 8, BIGCLOUD, CL if name == "partly" else dict(M=hexc("8FA0C4"), L=hexc("B9C6E4"), D=hexc("5C6E92")))
    elif name == "cloudy":
        c.art(5 - drift(i), 3, SMALL, CD); c.art(1 + drift(i), 7, BIGCLOUD, CL)
    elif name == "fog":
        for q, (x, w) in enumerate(((3, 10), (1, 12), (4, 11), (2, 9))):
            c.rect(x + drift(i + q * 10, 1.4), 2 + q * 3, w, 2, (hexc("DDE6EE"), hexc("9FB0C2"))[q % 2])
    elif name == "wind":
        for q, (y, w) in enumerate(((5, 9), (8, 12), (11, 7))):
            col = (WHITE, hexc("9FE0EA"), hexc("6FB9C9"))[q]
            for x in range(w):
                c.px(1 + x, y, col, .45 + .55 * max(0, math.cos((x / 12 - i / N) * 2 * math.pi)))
        c.art(9, 2, [".WW.", "...W", "...W"], dict(W=WHITE)); c.art(12, 6, [".WW", "..W"], dict(W=hexc("9FE0EA"))); c.art(7, 12, [".W", "W."], dict(W=hexc("6FB9C9")))
    return c


def small(name, i):
    """11 wide, 9 high."""
    c = Canvas(11, 9)
    if name == "sun":
        c.rect(3, 2, 5, 5, SUN); c.rect(5, 2, 3, 2, SUNL); c.px(3, 6, SUND); c.px(4, 6, SUND); c.px(3, 5, SUND)
        for x, y in ((3, 2), (7, 2), (3, 6), (7, 6)):
            c.a[y, x] = 0
        k = .55 + .45 * math.cos(i / N * 2 * math.pi)
        for x, y in ((5, 0), (5, 8), (1, 4), (9, 4)):
            c.px(x, y, RAY, k)
        for x, y in ((2, 1), (8, 1), (2, 7), (8, 7)):
            c.px(x, y, RAY, 1.1 - k)
        return c
    if name == "moon":
        c.art(2, 1, MOON, MP); star(c, 9, 2, i, 0); star(c, 8, 7, i, .5); return c
    if name == "npartly":
        c.art(5, 0, MOON[:4], MP); c.art(1 + drift(i, .6), 3, SMALL, dict(M=hexc("8FA0C4"), L=hexc("B9C6E4"), D=hexc("5C6E92"))); return c
    if name == "partly":
        c.rect(6, 0, 4, 4, SUN); c.rect(8, 0, 2, 2, SUNL); c.a[0, 9] = 0; c.a[0, 6] = 0
        c.art(1 + drift(i, .6), 3, SMALL, CL); return c
    if name == "cloudy":
        c.art(2 - drift(i, .6), 0, SMALL, CD); c.art(0 + drift(i, .6), 3, SMALL, CL); return c
    if name == "fog":
        for q in range(4):
            c.rect(1 + q % 2 + drift(i + q * 10, 1), 1 + q * 2, 7 + q % 2, 1, (hexc("DDE6EE"), hexc("9FB0C2"))[q % 2])
        return c
    if name == "wind":
        for q, (y, w) in enumerate(((3, 7), (5, 9), (7, 5))):
            for x in range(w):
                c.px(1 + x, y, (WHITE, hexc("9FE0EA"), hexc("6FB9C9"))[q], .5 + .5 * max(0, math.cos((x / 9 - i / N) * 2 * math.pi)))
        c.px(8, 2, WHITE); c.px(7, 1, WHITE); c.px(6, 1, WHITE); return c
    c.art(1, 0, SMALL, CD if name == "storm" else CL)
    if name == "rain":
        for q in range(3):
            t = (i // 2 + q * 2) % 5
            for s in range(2):
                y = 5 + t - s
                if 5 <= y < 9:
                    c.px(2 + q * 3 - 0, y, hexc("4FB2FF") if s == 0 else hexc("2A6FC0"))
    if name == "snow":
        for q in range(3):
            t = (i // 4 + q * 3) % 5
            if t < 4:
                c.px(2 + q * 3 + (t % 2), 5 + t, WHITE)
    if name == "storm":
        k = 1 if (i % 20) not in (2, 3, 6) else .35
        c.art(4, 4, ["..Y", ".Y.", "YYY", ".Y.", "Y.."], dict(Y=hexc("FFD92E")), k)
    return c


def fall(name, i):
    """What falls, over its chance: 13 wide, 8 high."""
    c = Canvas(13, 8)
    if name == "drop":
        rows = ["...L...", "..MLL..", "..MML..", ".MMMLL.", ".MMMML.", ".DMMMW.", "..DDM.."]
        c.art(3, 0 + (1 if i % 20 >= 10 else 0), rows, dict(M=hexc("2F9BFF"), L=hexc("8FD2FF"), D=hexc("1A62C4"), W=WHITE))
        for q, x in enumerate((1, 11)):
            t = (i // 2 + q * 5) % 10
            if t < 8:
                c.px(x, t, hexc("4FB2FF")); c.px(x, t - 1, hexc("2A6FC0"))
    elif name == "flake":
        rows = ["...W...", ".W.W.W.", "..LWL..", "WWWWWWW", "..LWL..", ".W.W.W.", "...W..."]
        c.art(3, 0 + (1 if i % 20 >= 10 else 0), rows, dict(W=WHITE, L=hexc("9FD4FF")))
        for q, x in enumerate((1, 11)):
            t = (i // 3 + q * 6) % 13
            if t < 8:
                c.px(x, t, hexc("CFE6FF"))
    elif name == "bolt":
        rows = ["...YYY", "..YYY.", ".YYYL.", "YYYYYY", "..YYL.", ".YYL..", ".YY...", ".Y...."]
        c.art(3, 0, rows, dict(Y=hexc("FFD21F"), L=hexc("F59A14")), .35 if i in (4, 5, 8) else 1)
        for q, x in enumerate((1, 11)):
            t = (i // 2 + q * 5) % 10
            if t < 8:
                c.px(x, t, hexc("4FB2FF")); c.px(x, t - 1, hexc("2A6FC0"))
    return c


BIGS = ("sun", "moon", "partly", "npartly", "cloudy", "fog", "wind")
SMALLS = ("sun", "partly", "cloudy", "fog", "wind", "rain", "storm", "snow")
#: By night, beside the frog only.
NIGHTS = ("moon", "npartly")
FALLS = ("drop", "flake", "bolt")
