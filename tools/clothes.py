"""What the frog wears, step by step from bitter cold to very hot. Each step has its own colours, so that it can be told
from across the room, and its own small habits."""
import math
from frog import *

# Eight steps of felt temperature. src/weather.ts holds the degrees.
PARKA_, PUFFER_, JACKET_, BOMBER_, SWEATER_, MILD_, WARM_, SWIM_ = range(8)

PARKA = (hexc("7A5CF0"), hexc("4A32AE"), hexc("A994FF"))
PUFFER = (hexc("2F7DF0"), hexc("1B4CA8"), hexc("8CBBFF"))
JACKET = (hexc("F0B01E"), hexc("B07508"), hexc("FFD968"))
BOMBER = (hexc("9A5228"), hexc("643012"), hexc("C98049"))
SWEATER = (hexc("3E6FD8"), hexc("27479A"), hexc("7FA6FF"))
PYJAMAS = (hexc("8E7BE8"), hexc("5F4DB8"), hexc("C0B3FF"))
FUR = hexc("FFF0D8")
FURD = hexc("D9BC94")
REDKNIT = ("E8384F", "FF7A86", "A31D3A")
BLUEKNIT = ("2F7DF0", "8CBBFF", "1B4CA8")
SHOWS_MOUTH = ("open", "o", "grin", "cat")


def parka_hood(c, x, y):
    """A hood with a fur edge: what is left to see is a face."""
    m, d, l = PARKA
    c.rect(x + 4, y - 2, 8, 1, m); c.rect(x + 9, y - 2, 3, 1, l)
    for q in range(1, 15):
        c.px(x + q, y - 1, FUR if q % 3 else FURD)
    c.rect(x + 6, y, 4, 4, d)
    for q in range(9):
        a, b = (0, 15) if q < 2 else (-1, 16)
        c.px(x + a, y + q, FURD if q % 3 == 1 else FUR); c.px(x + b, y + q, FURD if q % 3 == 2 else FUR)
        if 2 <= q < 4:
            c.px(x, y + q, d); c.px(x + 15, y + q, d)
        if q >= 1:
            c.px(x - 2, y + q, d if q < 8 else m); c.px(x + 17, y + q, l if q < 6 else m)


def muffler(c, x, y, col=REDKNIT):
    """The scarf up over the mouth; y is the top of the eyes."""
    m, l, d = map(hexc, col)
    for i in range(14):
        c.px(x + 1 + i, y + 7, l if i % 4 == 2 else m); c.px(x + 1 + i, y + 8, l if i % 4 == 0 else m)
    c.px(x + 1, y + 8, d); c.rect(x + 11, y + 9, 2, 2, m); c.px(x + 12, y + 10, l)


def puffer(c, x, y, col):
    """Quilted: a seam between two rolls, and a little wider than the frog."""
    m, d, l = col
    c.rect(x + 1, y + 9, 14, 1, m); c.rect(x + 11, y + 9, 4, 1, l)
    for q in range(16):
        c.px(x + q, y + 10, d if q % 4 == 1 else m if q < 12 else l)
    c.rect(x + 7, y + 9, 1, 2, d)


def collar(c, x, y, col):
    m, d, l = col
    c.rect(x + 1, y + 8, 3, 1, m); c.rect(x + 12, y + 8, 3, 1, l)


def bomber(c, x, y):
    """Leather, zipped, with a big fur collar turned up."""
    m, d, l = BOMBER
    c.rect(x + 1, y + 9, 14, 2, m); c.rect(x + 12, y + 9, 3, 2, l); c.rect(x + 1, y + 10, 1, 1, d)
    for q in range(16):
        if q < 4 or q > 11:
            c.px(x + q, y + 8, FURD if q % 3 == 1 else FUR)
        if 3 <= q <= 5 or 10 <= q <= 12:
            c.px(x + q, y + 9, FURD if q % 3 == 1 else FUR)
    c.rect(x + 6, y + 9, 4, 1, d); c.px(x + 8, y + 10, hexc("FFE28A")); c.px(x + 7, y + 10, d)


def earmuffs(c, x, y):
    o = hexc("FF9A1F")
    c.rect(x + 3, y - 1, 10, 1, o)
    for ex in (x - 1, x + 14):
        c.rect(ex, y + 3, 3, 4, hexc("FF5C8A")); c.rect(ex + 1, y + 3, 2, 2, hexc("FFA9C4"))
    c.px(x + 2, y, o); c.px(x + 13, y, o); c.line(x, y + 1, x, y + 2, o); c.line(x + 15, y + 1, x + 15, y + 2, o)


def pulled(c, x, y, d, col=REDKNIT):
    """The beanie on its way down over the whole head, eyes and all: `d` runs from 1 to 5."""
    m, l, k = map(hexc, col)
    c.rect(x + 7, y - 2, 2, 1, WHITE)
    for q in range(-1, d):
        a = (4, 2, 1, 0, 0, 0)[q + 1]
        for r in range(a, 16 - a):
            c.px(x + r, y + q, k if r == a or r % 4 == 1 and q > 0 else l if r > 12 - a // 2 else m)
    a = 0 if d < 4 else -1
    for r in range(a, 16 - a):  # the turned-up edge, ribbed
        c.px(x + r, y + d, hexc("FFE9E2")); c.px(x + r, y + d + 1, hexc("E9BDB4") if r % 2 else hexc("FFE9E2")) if d >= 4 else None


def quilt(c, x, y, i):
    """A patchwork quilt, up to the chin. It rises and falls."""
    cols = [hexc(v) for v in ("E8506A", "F2B84B", "4F8DE8", "F5EAD8")]
    for j in range(4):
        w = 1 + min(j, 2)
        for q in range(-w, 16 + w):
            c.px(x + q, y + 8 + j, FUR if j == 0 else mix_(cols[((q + 20) // 4 + (j + 1) // 2) % 4], j == 3))


def mix_(col, dark):
    return tuple(int(v * .72) for v in col) if dark else col


def wester(c, x, y):
    """A yellow rain hat, for rain that is too warm for a coat."""
    m, l, d = hexc("FFC21A"), hexc("FFE878"), hexc("C98500")
    c.rect(x + 5, y - 2, 6, 1, m); c.rect(x + 9, y - 2, 2, 1, l); c.rect(x + 4, y - 1, 8, 1, m); c.rect(x + 10, y - 1, 2, 1, l)
    c.rect(x + 4, y, 8, 1, d); c.rect(x + 1, y + 1, 14, 1, m); c.rect(x + 11, y + 1, 4, 1, l); c.px(x, y + 2, d); c.px(x + 15, y + 2, m)


def daisy(c, x, y):
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        c.px(x + dx, y + dy, WHITE)
    c.px(x, y, hexc("FFC21A"))


class Outfit:
    """One step, for one kind of place."""

    def __init__(self, step, place="", night=False, bright=False):
        self.step, self.windy = step, place == "wind"
        s = step
        self.pose = dict(skin="cold" if s <= PUFFER_ else "warm" if s == SWIM_ else "green")
        coat = {PARKA_: PARKA, PUFFER_: PUFFER, JACKET_: JACKET, BOMBER_: BOMBER, SWEATER_: SWEATER}.get(s)
        if coat:
            self.pose["coat"] = coat
        sunny = not night and place in ("sunny", "hot")
        # Sunglasses on any comfortable sunny day, and from the beanie up when the sun is strong.
        self.shades = sunny and (s in (MILD_, WARM_) or bright and JACKET_ <= s <= SWEATER_)
        self.hat = {PARKA_: "hood", PUFFER_: "beanie", JACKET_: "muffs" if place in ("partly", "cloudy") else "beanie"}.get(s)
        if s == SWIM_ and sunny:
            self.hat = "sunhat"
        elif place == "partly" and s in (SWEATER_, MILD_, WARM_):
            self.hat = "daisy"
        self.scarf = REDKNIT if s <= PUFFER_ or self.windy and s <= MILD_ else None

    def wear(self, c, i, x, y, duck, mouth="none", off=()):
        s = self.step
        if s in (PUFFER_, JACKET_):
            puffer(c, x, y, self.pose["coat"])
            if s == JACKET_:
                collar(c, x, y + duck, JACKET)
        elif s == BOMBER_:
            bomber(c, x, y)
        elif s == SWEATER_:
            c.rect(x + 4, y + 9, 8, 1, SWEATER[2]); c.rect(x + 1, y + 10, 14, 1, SWEATER[0])
            for q in range(2, 14, 3):
                c.px(x + q, y + 10, WHITE, .9)
        if self.scarf and "scarf" not in off:
            if s == PARKA_ and mouth not in SHOWS_MOUTH:
                muffler(c, x, y + duck, self.scarf)
            else:
                scarf(c, x, y, i / 20, col=self.scarf, wind=1 if self.windy else 0)
        if "hat" not in off:
            self.top(c, x, y + duck)
        if self.shades and "shades" not in off:
            shades(c, x, y + duck, (i - 90) // 2)

    def top(self, c, x, y):
        h = self.hat
        if h == "hood":
            parka_hood(c, x, y)
        elif h == "beanie":
            beanie(c, x, y, col=BLUEKNIT if self.step == PUFFER_ else REDKNIT)
        elif h == "muffs":
            earmuffs(c, x, y)
        elif h == "sunhat":
            sunhat(c, x, y)
        elif h == "daisy":
            daisy(c, x + 8, y + 2)

    def move(self, i, x):
        """The habits: shivers, stamping feet, a tune."""
        s, t = self.step, (i // 2) % 2
        if s == PARKA_:
            return dict(x=x + (t if i % 40 >= 14 else 0), arms="h", eyes="blink" if 100 <= i < 116 else "open", mouth="none")
        if s == PUFFER_:
            on = 44 <= i % 80 < 74
            return dict(x=x + (t if on else 0), mouth=("wavy" if t else "wavy2") if on else "flat", arms="h" if 84 <= i < 124 else "")
        if s == JACKET_:
            return dict(x=x + (i // 6) % 2, mouth="flat") if 84 <= i < 120 else {}
        if s == BOMBER_:
            return dict(x=x + t, eyes="blink", mouth="wavy") if 92 <= i < 104 else {}
        if s == MILD_:
            return dict(mouth="o", eyes="happy", duck=(i // 5) % 2) if 90 <= i < 130 else {}
        if s == WARM_:
            return dict(mouth="grin", eyes="happy" if 96 <= i < 116 else "open") if 84 <= i < 124 else {}
        if s == SWIM_:
            return dict(mouth="open" if i % 40 < 24 else "flat")
        return {}

    def fg(self, c, i, x, y):
        s = self.step
        if s <= BOMBER_ and (s <= PUFFER_ or i % 80 < 40):  # breath
            t = i % 40
            if t < 26:
                c.disc(x + 17.5 + t / 6, y + 7 - t / 7, .6 + t / 18, hexc("DDE8F2"), .75 * (1 - t / 26))
        elif s == MILD_ and 92 <= i < 134:  # a tune
            for q in range(2):
                t = i - 92 - q * 14
                if 0 <= t < 28:
                    nx, ny = x + 18 + q * 2 + round(math.sin(t / 4)), y + 6 - t // 4
                    c.art(nx, ny, [".NN", ".N.", "NN."], dict(N=hexc("FFE58A")), 1 - t / 34)
        elif s == SWIM_:
            t = i % 80
            if t < 26:
                c.px(x + 14, y + 4 + t // 4, hexc("8AD8FF")); c.px(x + 14, y + 3 + t // 4, hexc("D8F4FF"), .8)
