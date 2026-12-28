"""The movements between the views. The bar plays an .anim smoothly by itself, but redraws what an app moves only a few
times a second. So everything that slides has files of its own, with a section for each number, name or picture it can
show, and one file for each way to go: u(p), d(own), l(eft) and r(ight). Each is no larger than the path it takes.
The app starts a dozen of them with one request (see src/slides.ts)."""
import json, pathlib
import numpy as np
from frog import Canvas
import icons, scenes

FPS = 40
#: How many frames a view takes to move by 16 rows, and the days by 72 columns: these go at one speed, 3 columns a frame.
#: The bar runs each file on its own clock. At a steady, moderate speed that never shows; in a fast start the numbers of a
#: page drift apart.
ROWS, COLUMNS = 13, 24
#: The chart waits until the words and numbers have arrived, and then is drawn from left to right.
WAIT, DRAW = 16, 24
WHITE, HIGH, LOW, WET, GRAY = (255, 255, 255), (255, 200, 97), (125, 184, 255), (143, 210, 255), (168, 176, 188)
DAYS = ["SU", "MO", "TU", "WE", "TH", "FR", "SA"]
FONTS = json.loads((pathlib.Path(__file__).parent / "glyphs.json").read_text())


def way(n, distance):
    """What is left to go in each frame: off at once, and slower and slower."""
    return [round(distance * (1 - (i + 1) / n) ** 2.4) for i in range(n)]


def text(t, font, color):
    f = FONTS[font]
    glyphs = [f["glyphs"][c] for c in t]
    c = Canvas(sum(w for w, _ in glyphs), f["height"]); x = 0
    for w, rows in glyphs:
        c.art(x, 0, rows, {"#": color}); x += w
    return c.a


def beside(*parts):
    """Pictures into one: (x, y, pixels)."""
    w = max(x + a.shape[1] for x, y, a in parts); h = max(y + a.shape[0] for x, y, a in parts)
    c = Canvas(w, h)
    for x, y, a in parts:
        lit = a[..., 3] > 0
        c.a[y:y + a.shape[0], x:x + a.shape[1]][lit] = a[lit]
    return c.a


def slide(a, w, h, to):
    """A picture on its way to its place, on a canvas for everything up to w x h that takes that path."""
    level = to in "lr"; n, distance = (COLUMNS, 72) if level else (ROWS, 16)
    for left in ([72 - 3 * (i + 1) for i in range(n)] if level else way(n, distance)):
        c = Canvas(w + 72 * level, h + 16 * (not level))
        x = 0 if not level else left if to == "l" else 72 - left
        y = 0 if level else left if to == "u" else 16 - left
        c.a[y:y + a.shape[0], x:x + a.shape[1]] = a
        yield c


def pictures():
    """name: (pictures by section, the ways they go)"""
    degree = Canvas(3, 3); degree.art(0, 0, [".W.", "W.W", ".W."], dict(W=WHITE))
    values = [str(v) for v in range(-80, 131)]

    def now(v):
        a = text(v, "extra_large" if len(v) <= 2 else "large", WHITE)
        return beside((0, 0, a), (a.shape[1], 0, degree.a))

    def day(icon, name, color):
        return beside((0, 0, text(name, "tiny", color)), (0, 5, icons.small(icon, 0).a))

    def clock(labels):
        parts = [(t, text(t, "tiny", GRAY)) for t in labels]
        return beside(*((14 * i + 14 - a.shape[1] // 2, 0, a) for i, (t, a) in enumerate(parts)))

    yield "hi", {v: text(v, "small", HIGH) for v in values}, "udlr"
    yield "lo", {v: text(v, "small", LOW) for v in values}, "udlr"
    yield "now", {v: now(v) for v in values}, "ud"
    yield "wet", {t: text(t, "small", WET) for v in range(101) for t in (f"{v}", f"{v}%")}, "ud"
    yield "day", {f"{icon}{name}{today}": day(icon, name, WHITE if today else GRAY)
                  for icon in icons.SMALLS for name in DAYS for today in ("", "1")}, "udlr"
    yield "sky", {**{f"i_{n}": icons.big(n, 0).a for n in icons.BIGS}, **{f"p_{n}": icons.fall(n, 0).a for n in icons.FALLS},
                  **{f"s_{n}": icons.small(n, 0).a for n in icons.SMALLS + icons.NIGHTS}}, "ud"
    yield "clock", {"f": clock(["6A", "12", "6P"]), "c": clock(["6", "12", "18"])}, "ud"


def curtain():
    """Black over the chart: drawn aside from left to right, or closing from below or above."""
    for section, n, box in (("open", DRAW, lambda k: (round(56 * (1 - k)), 0, 56, 11)), ("u", ROWS, lambda k: (0, round(16 * k), 56, 11)),
                            ("d", ROWS, lambda k: (0, 0, 56, min(11, round(16 * (1 - k)))))):
        def frames(section=section, n=n, box=box):
            for left in [1000] * WAIT * (section == "open") + way(n, 1000):
                c = Canvas(56, 11); x, y, x1, y1 = box(left / 1000); c.a[y:y1, x:x1] = (0, 0, 0, 255); yield c
        yield section, frames()


def bake_all(bake):
    for name, sections, ways in pictures():
        h, w = (max(a.shape[i] for a in sections.values()) for i in (0, 1))
        for to in ways:
            bake(f"{to}_{name}", [(s, slide(a, w, h, to)) for s, a in sections.items()], FPS)
    bake("curtain", curtain(), FPS)
    for name, s in scenes.ALL.items():
        if name in ("load", "lost"):
            continue

        def frog(s=s, down=False):
            still = Canvas(); s.idle(still, 0)
            for left in way(ROWS, 16):
                c = Canvas(); y = -left if down else left - 16
                rows = range(max(0, y), min(16, 16 + y))
                for r in rows:
                    c.a[r] = still.a[r - y]
                yield c
        # Up, it leaves; down, it comes in.
        bake(f"{name}_go", [("u", frog()), ("d", frog(down=True))], FPS)
