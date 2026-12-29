"""The movements between the views. The bar plays an .anim smoothly by itself, but redraws what an app moves only a few
times a second. So everything that slides has files of its own, with a section for each number, name or picture it can
show, and one file for each way to go: u(p) and d(own). The days also go l(eft) and r(ight), in one file for each place. Each is no larger than the path it takes. The app starts a dozen of them with one request (see src/slides.ts)."""
import json, pathlib, struct
import numpy as np
from frog import Canvas
import icons, scenes

FPS = 40
#: How many frames a view takes to move by 16 rows.
ROWS = 13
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
    for left in way(ROWS, 16):
        c = Canvas(w, h + 16)
        y = left if to == "u" else 16 - left
        c.a[y:y + a.shape[0], :a.shape[1]] = a
        yield c


#: The pages of the days, side by side: slower pictures, but more than twice as many files at once. The way that is left
#: behind in each: an even scroll that comes to rest softly. The last picture comes twice, so that one frame changes nothing.
PAGE_FPS = 30
PAGE = [0, *np.cumsum([5] * 10 + [4, 4, 3, 3, 3, 2, 2, 1]).tolist()]
PAGE.append(PAGE[-1])
#: Numbers in one file. The bar keeps the names of all sections of an open file in its memory, and here 18 stay open.
SHARE = 50


def across(a, slot, dx, w, h, to):
    """A picture of one of six days as the pages go left or right. It starts where it stands. The canvas is only the part
    of the display that it can touch, the same both ways: where one way ends, the other can begin."""
    home = 24 * (slot % 3) + 1 + dx; first = slot < 3
    x0, x1 = (0, home + w + 1) if first else (home, 73)
    for k in PAGE:
        x = home + (0 if first else 72) - k if to == "l" else home - (72 if first else 0) + k
        c = Canvas(x1 - x0, h); a0, b0 = max(x, x0), min(x + a.shape[1], x1)
        if a0 < b0:
            c.a[:a.shape[0], a0 - x0:b0 - x0] = a[:, a0 - x:b0 - x]
        yield c


def add_rest(path):
    """Adds the section "rest" to a finished file: a single frame that changes nothing. It keeps the bar's clock for this
    file going, at next to no cost, so that the file can start at any moment. The converter can't make one: it begins
    every section with a whole picture."""
    data = path.read_bytes(); head = struct.Struct("<8s4B2H2B4I")
    f = list(head.unpack_from(data)); size, count = f[9], f[11]
    table, frames = data[head.size:head.size + size], data[head.size + size:]
    record = struct.calcsize("<3I") + len(b"rest\0"); start = head.size + size + record
    pos = 0; found = None
    for n in range(f[12]):
        joint, mask, pixels = struct.unpack_from("<BHH", frames, pos)
        # No mask, no pixels, and all of it in one sector of the bar's storage.
        if joint >> 4 == 0 and mask == 0 and pixels == 0 and (start + pos) % 512 <= 512 - 5:
            found = n, start + pos
            break
        pos += 5 + (mask + 7) // 8 + pixels
    assert found, path
    new = b""; at = 0
    for _ in range(count):
        a, b, offset = struct.unpack_from("<3I", table, at); end = table.index(b"\0", at + 12) + 1
        new += struct.pack("<3I", a, b, offset + record) + table[at + 12:end]; at = end
    new += struct.pack("<3I", found[0], found[0], found[1]) + b"rest\0"
    f[9] += record; f[11] += 1
    path.write_bytes(head.pack(*f) + new + frames)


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

    yield "hi", {v: text(v, "small", HIGH) for v in values}, "ud"
    yield "lo", {v: text(v, "small", LOW) for v in values}, "ud"
    yield "now", {v: now(v) for v in values}, "ud"
    yield "wet", {t: text(t, "small", WET) for v in range(101) for t in (f"{v}", f"{v}%")}, "ud"
    yield "day", {f"{icon}{name}{today}": day(icon, name, WHITE if today else GRAY)
                  for icon in icons.SMALLS for name in DAYS for today in ("", "1")}, "ud"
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
    for name, sections, _ in pictures():
        if name not in ("hi", "lo", "day"):
            continue
        h = max(a.shape[0] for a in sections.values())
        for slot in range(6):
            own = {s: a for s, a in sections.items() if name != "day" or slot == 0 or s[-1] != "1"}
            shares = {}
            for s, a in own.items():
                shares.setdefault("" if name == "day" else (int(s) + 100) // SHARE, {})[s] = a
            for share, some in shares.items():
                path = bake(f"p{slot}_{name}{share}", [(to + s, across(a, slot, 0 if name == "day" else 12, 11, h, to))
                                                       for s, a in some.items() for to in "lr"], PAGE_FPS)
                if path:
                    add_rest(path)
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
