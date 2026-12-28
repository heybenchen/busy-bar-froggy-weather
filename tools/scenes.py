"""Every scene: the place, what the frog wears in it, its idle loop, and what it does when it is petted.

20 frames a second. An idle loop is 160 frames and a reaction 80, and everything that falls or drifts repeats every 40,
20 or 10 frames, so each part joins the next without a jump."""
import math
from frog import *
from clothes import *

FPS, IDLE, ACT = 20, 160, 80
TAU = 2 * math.pi
FX, FY = 9, 2          # where the frog sits
EDGE = 34              # the scene ends here, the numbers begin at 37


def ease(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def ramp(i, a, b):
    """0 before frame a, 1 after b, eased between."""
    return ease((i - a) / (b - a))


def mix(a, b, t):
    return tuple(int(p + (q - p) * t) for p, q in zip(a, b))


def rnd(n):
    return ((n * 7919 + 104729) * 2654435761 & 0xFFFFFFFF) / 2 ** 32


# --------------------------------------------------------------------------------------------------- places

def fade(x):
    """The scene fades out towards the numbers."""
    return 1.0 if x < EDGE - 6 else max(0.0, (EDGE - x) / 7)


def sky(c, top, low, h=16):
    for y in range(h):
        col = mix(top, low, y / 15)
        for x in range(EDGE):
            c.px(x, y, mix((0, 0, 0), col, fade(x)))


def ground(c, y, top, low, bumps=None):
    for x in range(EDGE):
        k = fade(x)
        yy = y - (bumps[x % len(bumps)] if bumps else 0)
        for j in range(yy, 16):
            c.px(x, j, mix((0, 0, 0), top if j == yy else low, k))


def pond(c, i, night=False, y=14):
    a, b, g = (hexc("0D2F5E"), hexc("081E40"), hexc("4C78B8")) if night else (hexc("1B7FC4"), hexc("0F5590"), hexc("8AD8FF"))
    ground(c, y, a, b)
    for n in range(5):
        p = (i // 10 + n * 5) % 16
        if p < 7:
            for q in range(2 + n % 2):
                x = (n * 7 + 1 + p // 3) % 32
                c.px(x + q, y + (n % 2), g, .8 * fade(x + q))


def pad(c, x=6, y=14, w=22):
    c.rect(x + 1, y, w - 2, 1, hexc("2E9B3C")); c.rect(x + w // 2 + 4, y, w // 2 - 5, 1, hexc("58C64B")); c.rect(x, y + 1, w, 1, hexc("17642A"))


def grass(c, i, night=False, lean=0):
    g, d, l = (hexc("0F4A26"), hexc("0A3019"), hexc("1D6B34")) if night else (hexc("2C8C34"), hexc("1A5A24"), hexc("62C246"))
    ground(c, 14, g, d)
    for n, x in enumerate((1, 4, 6, 26, 29, 31)):
        s = lean if lean else (1 if (i // 20 + n) % 4 == 0 else 0)
        c.px(x, 13, l, fade(x)); c.px(x + s, 12 if n % 2 else 13, l, fade(x))


def sun(c, i, x=3, y=3, r=2.3, col="FFC928"):
    m = hexc(col)
    c.disc(x, y, r, m); c.px(x + 1, y - 1, hexc("FFF3B0")); c.px(x, y - 1, hexc("FFF3B0"))
    long = (i // 10) % 2
    for n in range(8):
        a = n * TAU / 8
        d = r + 2 + (long if n % 2 else 1 - long) * .9
        c.px(x + round(math.cos(a) * d), y + round(math.sin(a) * d), hexc("FF9F1A"), .9)


def moon(c, x=4, y=4):
    c.disc(x, y, 3, hexc("FFF0B8"))
    cut = c.a[0, 20].copy()
    for yy in range(0, 9):
        for xx in range(0, 10):
            if (xx - x - 2) ** 2 + (yy - y + 1) ** 2 <= 7.5 and 0 <= yy < 16:
                c.a[yy, xx] = cut
    c.px(x - 2, y + 1, hexc("E2C983"))


def stars(c, i, some=((10, 1), (28, 3), (1, 10), (24, 0), (31, 8), (8, 7))):
    for n, (x, y) in enumerate(some):
        p = (i / 40 + n * .37) % 1
        c.px(x, y, hexc("DCE6FF"), (.35 + .65 * abs(math.sin(math.pi * p))) * max(.4, fade(x)))


CLOUD = ["...MMM....", ".MMMMMLL..", "MMMMMMMMLL", "DMMMMMMMMM"]


def cloud(c, x, y, m="8C9AAE", l="C4CEDB", d="667489", k=1.0, rows=CLOUD):
    for j, row in enumerate(rows):
        for q, ch in enumerate(row):
            if ch != "." and x + q < EDGE:
                c.px(x + q, y + j, hexc({"M": m, "L": l, "D": d}[ch]), k * max(0.0, fade(x + q)))


def rain(c, i, n=9, period=10, slant=0, col=hexc("4FA8F5"), seed=0):
    """Streaks three pixels long, brightest at the head."""
    for q in range(n):
        x0 = q * 34 / n + rnd(q + seed) * 2
        y = ((i + int(rnd(q * 3 + seed) * period)) % period) / period * 20 - 3
        for s, k in enumerate((1, .7, .35)):
            x = (x0 - (y - s) * slant) % 34
            c.px(x, y - s, col, k * fade(x))


def snowfall(c, i, n=10, seed=0, front=False):
    for q in range(n):
        p = ((i + rnd(q + seed) * 40) % 40) / 40
        x = (q * 34 / n + 1.2 * math.sin(p * TAU + q)) % 34
        c.px(x, p * 17 - 1, WHITE, (1 if front else .55) * fade(x))


def drops(c, i, at, x, y, n, power, col=hexc("8AD8FF"), g=.16, seed=0, wide=1.0, life=60):
    """A splash: n drops thrown up from x, y at frame `at`."""
    t = i - at
    if t < 0 or t > life:
        return
    for q in range(n):
        a = (q + .5) / n * math.pi
        v = power * (.65 + .5 * rnd(q + seed))
        px, py = x + math.cos(a) * v * t * wide, y - math.sin(a) * v * t + g * t * t / 2
        if py < 15.5:
            c.px(px, py, WHITE if q % 4 == 0 else col)


def winter_sun(c):
    """Pale, low and still, in a washed-out sky."""
    sky(c, hexc("1C3C5E"), hexc("4C7896")); sun(c, 0, 4, 4, 2, "FFE9A8")


def aurora(c, i):
    """A clear night far below freezing, with northern lights."""
    sky(c, hexc("060C22"), hexc("122A4C")); stars(c, i)
    for x in range(EDGE):
        y = 3 + 1.6 * math.sin(x / 5 + i / 160 * TAU) + math.sin(x / 2.3 - i / 80 * TAU) * .7
        for q in range(4):
            c.px(x, y + q, mix(hexc("4CFFB0"), hexc("7A5CFF"), q / 3), (.5 - q * .1) * fade(x))


def ice(c):
    ground(c, 14, hexc("BFEAFF"), hexc("5FA8D0"))
    for q in range(4):
        c.px((q * 9 + 2), 15, WHITE, .7)
    for x, h in ((9, 2), (13, 3), (22, 2), (27, 3), (30, 2)):  # icicles
        for j in range(h):
            c.px(x, j, hexc("D8F4FF"), (1 - j / 5) * fade(x))


def puff(c, x, y, r, k, col=hexc("DDE8F2")):
    c.disc(x, y, r, col, k)


def glow(c, x, y, r, col, k=.6):
    for yy in range(16):
        for xx in range(int(x - r), int(x + r + 1)):
            d = math.hypot(xx - x, yy - y)
            if d < r and 0 <= xx < c.w and (c.a[yy, xx, 3] or k * (1 - d / r) > .12):
                c.px(xx, yy, col, k * (1 - d / r) ** 1.4)


# ---------------------------------------------------------------------------------------- the idle movement

def breath(i):
    return 1 if i % 40 >= 20 else 0


BLINKS = ((52, 55), (112, 115), (118, 121))


def idle_pose(i):
    eyes, look = "open", (None, 0)
    if any(a <= i < b for a, b in BLINKS):
        eyes = "blink"
    elif 62 <= i < 84:
        look = (1, 0)
    elif 130 <= i < 148:
        look = (0, -1)
    return dict(eyes=eyes, look=look, duck=breath(i))


HAND = ["...MMMMMML..", "..MMMMMMMLL.", ".LMMMMMMMLL.", "LM.MMSMSMSL.", "L..MMSMSMSL.", "....MSMSM.N.", "......N.N..."]
SKIN = dict(M=hexc("F6B98F"), L=hexc("FFDDC2"), S=hexc("C47A52"), N=hexc("FFEDE2"))


def hand(c, x, y):
    """Yours, reaching in from above the screen: a right hand, four fingers down, the thumb out to the left, a dark edge round it."""
    on = {(x + i, y + j) for j, row in enumerate(HAND) for i, ch in enumerate(row) if ch in SKIN}
    for a, b in {(a + q, b + r) for a, b in on for q, r in ((-1, 0), (1, 0), (0, 1))} - on:
        c.px(a, b, hexc("5A2A1C"), .75)
    c.art(x, y, HAND, SKIN)


class Scene:
    """One kind of weather at one step of temperature. `bg` and `fg` draw the place behind and before the frog."""
    pose: dict = {}
    place = ""
    acts: tuple = ()
    dressed = True          # its reactions include the one that goes with the clothes

    def __init__(self, step=MILD_, night=False, bright=False):
        self.step, self.night = step, night
        self.fit = Outfit(step, self.place, night, bright)
        self.pose = {**self.fit.pose, **self.pose}

    def bg(self, c, i): ...
    def fg(self, c, i): ...
    def move(self, i): return {}

    def wear(self, c, i, x, y, duck, mouth="none", off=()):
        self.fit.wear(c, i, x, y, duck, mouth, off)

    def put(self, c, i, x=FX, y=FY, wear=True, off=(), **pose):
        p = {**self.pose, **pose}
        frog(c, x, y, **p)
        if wear:
            self.wear(c, i, x, y, p.get("duck", 0), p.get("mouth", "smile"), off)

    def idle(self, c, i):
        self.bg(c, i)
        p = {**idle_pose(i), **self.fit.move(i, FX), **self.move(i)}
        self.put(c, i, **p); self.fit.fg(c, i, FX, FY); self.fg(c, i)

    def all_acts(self):
        """The reactions of the place, then those of the clothes."""
        if not self.dressed:
            return self.acts
        s, hat = self.step, self.fit.hat
        own = {PARKA_: ("freeze", "cocoa"), PUFFER_: ("cocoa",), JACKET_: ("tug",) if hat == "beanie" else ("cocoa",), BOMBER_: ("zip",), SWEATER_: ("tea",),
               MILD_: ("cool",) if self.fit.shades else (), WARM_: ("cool",) if self.fit.shades else ("bubble", "lolly") if self.place in ("cloudy", "wind") else (), SWIM_: ("lolly",)}[s]
        if self.fit.shades and s <= SWEATER_:
            own = (*own, "cool")
        return (*self.acts, *own)

    def pet(self, c, i):
        """A hand strokes its head, and hearts come up."""
        self.bg(c, i)
        on = 12 <= i < 58
        stroke = math.sin((i - 12) / 46 * TAU * 2) if on else 0
        duck = (2 + (1 if abs(stroke) < .5 else 0)) if on else 1 if 10 <= i < 60 else 0
        calm = 8 <= i < 72
        self.put(c, i, duck=duck, blush=calm, **(dict(eyes="happy", mouth="cat" if i < 58 else "grin") if calm else {}))
        self.fg(c, i)
        hand(c, FX + 2 + round(stroke * 4), round(-6 + 6 * ramp(i, 3, 12) - 7 * ramp(i, 58, 66)) + duck - 4)
        for q, (at, x) in enumerate(((16, 27), (28, 4), (40, 29), (50, 6), (56, 25))):
            t = i - at
            if 0 <= t < 24:
                heart(c, x + round(math.sin(t / 5 + q)), 9 - t // 2, 2 if q % 2 == 0 else 1)

    def cool(self, c, i):
        """Lifts its glasses, winks, and drops them with a flash."""
        self.bg(c, i)
        lift = round(4 * (ramp(i, 4, 12) - ramp(i, 44, 48)))
        up = 6 <= i < 46
        self.put(c, i, off=("shades",), eyes="wink" if 22 <= i < 38 else "open", mouth="cat" if i > 14 and i < 72 else "smile", duck=1 if 48 <= i < 54 else 0, arms="r" if 2 <= i < 50 else "", blush=up)
        shades(c, FX, FY + (1 if 48 <= i < 54 else 0) - lift, (i - 52) // 2)
        if 24 <= i < 36:
            sparkle(c, 29, 4, min(3, (i - 24) // 2, (36 - i) // 2))
        if 54 <= i < 74:
            t = i - 54
            sparkle(c, FX + 14, FY + 1, min(3, t // 2, (20 - t) // 3))

    PUFFS = (["WW", "WM"], [".WW.", "WWWM", ".MMD"], [".WW...", "WWWWW.", "WWWWMM", ".MMMD."], ["..WWW..", ".WWWWW.", "WWWWWMM", "MWWMMMD", ".MMDDD."])

    def steam(self, c, i):
        """Puffs from the cup, one after the other. Each swells into a little cloud beside the frog's head."""
        for q in range(3):
            t = ((i + q * 40 / 3) % 40) / 40
            rows = self.PUFFS[0 if t < .14 else 1 if t < .32 else 2 if t < .6 else 3]
            x = 18.5 + 10 * min(1, t / .5) ** .8 + .7 * math.sin(t * TAU * 1.5)
            y = 10.5 - 11 * t ** 1.1
            k = 1 if t < .62 else 1 - (t - .62) / .4
            c.art(round(x - len(rows[0]) / 2), round(y - len(rows) / 2), rows, dict(W=hexc("F6FAFF"), M=hexc("CBD7E4"), D=hexc("9FB0C4")), .92 * k)

    def tea(self, c, i):
        """It blows on its tea, and the steam turns into a heart."""
        self.bg(c, i)
        blow = 6 <= i < 26
        at = FY + 9 if self.place == "cloudy" else FY + 9 + round(6 - 6 * ramp(i, 0, 6) + 6 * ramp(i, 73, 79))
        self.put(c, i, eyes="half" if blow else "happy" if 34 <= i < 72 else "open", mouth="o" if blow else "cat" if i >= 34 and i < 74 else "smile", look=(1, 0), arms="h" if at < 13 else "", blush=34 <= i < 72)
        self.mug(c, FX + 5, at)
        if i < 8 or i >= 72:
            self.fg(c, i)
        if 10 <= i < 72:
            t = i - 10
            x, y = 23 + 5 * ramp(i, 10, 30) + 8 * ramp(i, 40, 72), 11 - 7 * ramp(i, 10, 34) + 1.2 * math.sin(i / 6)
            k = 1 if i < 60 else 1 - (i - 60) / 13
            if t < 14:
                puff(c, x, y, 1 + t / 9, .7)
            else:
                rows = [".WW.WW.", "WWWWWWW", "WWWWWWW", ".WWWWW.", "..WWW..", "...W..."]
                c.art(round(x) - 3, round(y) - 3, rows, dict(W=mix(hexc("E8EEF4"), hexc("FF8FA8"), ramp(i, 28, 44))), k)

    def mug(self, c, x, y):
        c.rect(x, y, 5, 3, hexc("FF7A4D")); c.rect(x + 4, y, 1, 3, hexc("FFA27F")); c.rect(x, y, 5, 1, hexc("5A2E18")); c.px(x + 5, y + 1, hexc("FF7A4D"))

    def cocoa(self, c, i):
        """Something hot. It warms up from the ears down."""
        self.bg(c, i)
        warm = i >= 34
        drink = 14 <= i < 34
        self.put(c, i, skin="green" if warm and i < 76 else self.pose["skin"], eyes="blink" if drink else "happy" if warm and i < 72 else "open", mouth="o" if drink else "cat" if warm and i < 74 else "flat", arms="h", duck=1 if drink else 0, blush=warm)
        y = round(18 - 7 * ramp(i, 2, 10) - 2 * ramp(i, 12, 16) + 2 * ramp(i, 32, 38) + 7 * ramp(i, 66, 76))
        c.rect(FX + 5, y, 6, 4, hexc("F5F0E6")); c.rect(FX + 5, y, 6, 1, hexc("6B3A1E")); c.px(FX + 7, y, WHITE); c.px(FX + 9, y, WHITE); c.rect(FX + 10, y + 1, 1, 3, WHITE); c.rect(FX + 11, y + 1, 1, 2, hexc("F5F0E6")); c.rect(FX + 7, y + 2, 2, 1, RED)
        if warm and i < 72:
            for q in range(6):
                t = (i - 34 + q * 7) % 24
                c.px(FX - 2 + q * 4 + math.sin(t / 3 + q), 12 - t * .55, hexc("FFB86A"), .8 * (1 - t / 24))
            glow(c, 17, 10, 12, hexc("FF9A3A"), .28 * (ramp(i, 34, 42) - ramp(i, 64, 72)))
        else:
            self.fg(c, i) if i >= 76 or i < 4 else None

    def freeze(self, c, i):
        """Frozen solid. For a moment."""
        self.bg(c, i)
        ice = ramp(i, 6, 22) if i < 54 else 0
        solid = 22 <= i < 54
        wob = (1 if (i // 2) % 2 else -1) if 42 <= i < 54 else 0
        self.put(c, i, x=FX + wob + ((i // 2) % 2 if i < 18 else 0), coat=None if solid else self.pose.get("coat"), skin="ice" if 14 <= i < 54 else "cold" if i < 14 or i >= 74 else "green", eyes="wide" if 10 <= i < 30 or 44 <= i < 54 else "open" if i < 54 else "happy" if i < 74 else "open", look=((0 if (i // 6) % 2 else 1), 0) if solid else (None, 0), mouth="wavy" if i < 54 else "open" if i < 60 else "grin" if i < 74 else "flat", arms="lr" if 54 <= i < 64 else "")
        x0, x1 = FX - 3 + wob, FX + 18 + wob
        top = round(14 - 14 * ice)
        if ice > 0:
            for y in range(top, 14):
                for x in range(x0, x1 + 1):
                    edge = x in (x0, x1) or y == top
                    c.px(x, y, hexc("E8FAFF") if edge else hexc("8FD8FF"), .85 if edge else .34)
            for q in range(4):
                if solid:
                    c.px(x0 + 3 + q, 5 - q, WHITE); c.px(x0 + 5 + q, 6 - q, WHITE, .7)
        if 40 <= i < 54:
            crack = [(FX + 12, 0), (FX + 9, 4), (FX + 13, 7), (FX + 8, 10), (FX + 11, 13)]
            n = min(4, (i - 40) // 3 + 1)
            for a, b in list(zip(crack, crack[1:]))[:n]:
                c.line(a[0] + wob, a[1], b[0] + wob, b[1], WHITE)
        for q in range(26):
            t = i - 54
            if 0 <= t < 22:
                a = q / 26 * TAU; v = .8 + rnd(q) * 1.3
                px, py = 17 + math.cos(a) * (6 + t * v * 1.5), 7 + math.sin(a) * (4 + t * v * .6) + t * t * .02
                c.px(px, py, WHITE if q % 3 == 0 else hexc("9FDCFF")); c.px(px + 1, py, hexc("9FDCFF")) if t < 10 else None
        if i < 6 or i >= 76:
            self.fg(c, i)

    def tug(self, c, i):
        """The beanie slips down over its eyes. Who turned off the light?"""
        self.bg(c, i)
        d = round(4 * ramp(i, 7, 16) - 4 * ramp(i, 54, 61))
        blind = 14 <= i < 56
        x = FX + (round(1.4 * math.sin((i - 18) / 26 * TAU)) if 18 <= i < 44 else (i // 2) % 2 if 46 <= i < 54 else 0)
        pop = leap(i, 57, 67, 2)
        self.put(c, i, x=x, off=("hat",), eyes="wide" if 58 <= i < 64 else "happy" if 64 <= i < 76 else "open", look=(None, -1) if i < 12 else (None, 0),
                 mouth="o" if 14 <= i < 30 else "wavy" if 30 <= i < 46 else "flat" if i < 56 else "grin" if i < 76 else "smile", arms="lr" if 46 <= i < 62 else "", blush=i >= 62)
        if d > 0:
            pulled(c, x, FY, d)
        else:
            beanie(c, x, FY - pop, col=REDKNIT)
        if 22 <= i < 46:
            c.art(28, 2 + (i // 8) % 2, ["QQ", ".Q", "Q.", "..", "Q."], dict(Q=hexc("FFE58A")))
        for q in range(2):
            if 62 + q * 4 <= i < 72 + q * 4:
                sparkle(c, (4, 29)[q], (9, 5)[q], max(0, 2 - abs(i - 67 - q * 4) // 2))
        self.fg(c, i)

    def zip(self, c, i):
        """The collar goes up, until only the eyes look out."""
        self.bg(c, i)
        k = round(6 * ramp(i, 6, 18) - 6 * ramp(i, 56, 64))
        cold = 26 <= i < 34 or 42 <= i < 50
        x = FX + ((i // 2) % 2 if cold else 0)
        eyes = "happy" if i >= 60 and i < 76 else "blink" if cold or i < 6 and i > 2 else "open"
        self.put(c, i, x=x, eyes=eyes, look=(0 if i < 40 else 1, 0) if 18 <= i < 56 else (None, 0), mouth="o" if 2 < i < 14 else "grin" if 60 <= i < 76 else "smile", blush=i >= 60, off=("scarf",) if k else ())
        if k:
            m, d, l = BOMBER
            y = FY + 11 - k
            c.rect(x + 1, y, 14, k, m); c.rect(x + 12, y, 3, k, l); c.rect(x + 1, y, 1, k, d)
            for q in range(1, 15):
                c.px(x + q, y - 1, FURD if q % 3 == 0 else FUR)
            for q in range(k):
                c.px(x + 8, y + q, hexc("FFE28A") if q % 2 else d)
            c.px(x + 8, y, WHITE)
        if 22 <= i < 56:
            t = (i - 22) % 17
            puff(c, FX + 12 + t / 2, 3 - t / 7, .6 + t / 12, .8 * (1 - t / 17))
        self.fg(c, i)

    def bubble(self, c, i):
        """Bubble gum. It gets bigger, and bigger, and."""
        self.bg(c, i)
        grow, gum = 14 <= i < 48, (hexc("FF7AB8"), hexc("FFC4E0"), hexc("D94A90"))
        burst = 48 <= i < 62
        self.put(c, i, eyes="wide" if 36 <= i < 52 else "x" if 52 <= i < 60 else "happy" if 62 <= i < 77 else "open", look=(1, 1) if grow else (None, 0),
                 mouth="none" if grow or burst else "flat" if i < 14 and (i // 3) % 2 else "grin" if 62 <= i < 77 else "smile", duck=1 if burst and i < 52 else 0, blush=i >= 62)
        if grow:
            r = .6 + 6.2 * ramp(i, 14, 46) + (.25 if i % 6 < 3 else -.15)
            cy = min(9.5, 14.5 - r)
            c.disc(17, cy, r, gum[0]); c.disc(17 + r * .3, cy - r * .3, r * .55, mix(gum[0], gum[1], .45))
            if r > 2:
                c.px(17 + r * .45, cy - r * .5, WHITE); c.px(17 + r * .45 - 1, cy - r * .5, WHITE)
        if burst:
            t = i - 48
            for q in range(14):
                a = q / 14 * TAU
                if t < 9:
                    c.px(17 + math.cos(a) * (7 + t * 1.5), 8 + math.sin(a) * (5 + t), gum[q % 2])
            w = 6 - max(0, t - 6) // 2
            for q in range(-w, w + 1):
                h = 2 if q % 3 else 1
                c.rect(17 + q, 9 - (h - 1), 1, h + 1, gum[1] if q > w - 3 else gum[0])
        self.fg(c, i)

    def lolly(self, c, i):
        """An ice lolly. Slowly, slowly! Too late."""
        self.bg(c, i)
        ache = 36 <= i < 56
        lick = 12 <= i < 34 and (i // 4) % 2 == 0
        self.put(c, i, x=FX + ((i // 2) % 2 if ache else 0), skin="ice" if 38 <= i < 54 else self.pose["skin"], eyes="x" if ache else "happy" if 58 <= i < 76 or 12 <= i < 34 else "open", look=(1, 0),
                 mouth=("wavy" if (i // 2) % 2 else "wavy2") if ache else "open" if 10 <= i < 34 else "grin" if 58 <= i < 76 else "smile", blush=i >= 56 or i < 34 and i > 12, arms="r" if 6 <= i < 70 else "")
        x = round(40 - 13 * ramp(i, 0, 9) - 2 * ramp(i, 9, 13) + 2 * ramp(i, 34, 38) + 13 * ramp(i, 66, 78))
        left = 7 - round(3 * ramp(i, 14, 34))
        if i < 78:
            for j in range(left):
                y = 9 - j
                col = hexc("FF4D6E") if j < 2 else hexc("FFB02E") if j < 4 else hexc("FFF3C4")
                c.rect(x + (1 if j == 6 else 0), y, 3 if j == 6 else 5, 1, col); c.px(x + 3, y, mix(col, WHITE, .55))
            c.rect(x + 2, 10, 1, 3, hexc("E2B878"))
        if lick:
            c.rect(FX + 11, 9, x - FX - 11, 1, hexc("FF5470")); c.px(x - 1, 8, hexc("FF8FA3"))
        if ache:
            for q in range(3):
                c.art((3, 27, 15)[q], (3, 1, 0)[q] + (i // 4 + q) % 2, ["F.F", ".F.", "F.F"], dict(F=hexc("DDF4FF")))
        self.fg(c, i)

    def skim(self, c, i):
        """A flat stone, a flick, and it skips the length of the bar."""
        self.bg(c, i)
        go = 14 <= i < 50
        self.put(c, i, eyes="happy" if 54 <= i < 76 else "wide" if go and i > 20 else "open", look=(1, 0), mouth="cat" if i < 14 else "o" if go else "grin" if i < 76 else "smile", arms="r" if 3 <= i < 18 else "lr" if 52 <= i < 70 else "", duck=1 if 8 <= i < 13 else 0, blush=i >= 52)
        hops = ((26, 6, 14, 21), (37, 14, 21, 28), (48, 14, 28, 34), (57, 14, 34, 39), (64, 14, 39, 43), (69, 14, 43, 46), (72, 14, 99, 99))
        if i < 14:
            c.rect(FX + 17, 4 if i >= 3 else 11, 3, 1, hexc("B9C4D0"))
        for q, (a, b) in enumerate(zip(hops, hops[1:])):
            t0, t1 = a[2], a[3]
            if t0 <= i < t1:
                t = (i - t0) / (t1 - t0)
                y = a[1] + (b[1] - a[1]) * t - (9 - q * 1.6) * 4 * t * (1 - t) * (.35 if q == 0 else 1)
                x = a[0] + (b[0] - a[0]) * t
                c.rect(round(x), round(y) - 1, 3, 1, hexc("E3EAF2")); c.rect(round(x), round(y), 3, 1, hexc("8C98A8"))
            if i >= t1:  # the ring it leaves
                t = i - t1
                if t < 16:
                    for d in (-1, 1):
                        c.rect(round(b[0] + d * (1 + t * .5)) - (1 if d < 0 else 0), 15, 2, 1, hexc("8AD8FF"), 1 - t / 18)
                    if t < 7:
                        for d in (-1.2, 0, 1.2):
                            c.px(b[0] + d * t * .5, 14 - (5 - q * .6) * 4 * (t / 7) * (1 - t / 7), WHITE)
        for q in range(3):
            if 54 + q * 4 <= i < 64 + q * 4:
                sparkle(c, (4, 30, 27)[q], (10, 4, 11)[q], max(0, 2 - abs(i - 59 - q * 4) // 2))
        self.fg(c, i)

    def skate(self, c, i):
        """The ground is ice: out over the numbers, a pirouette, and home again."""
        self.bg(c, i)
        t = ramp(i, 6, 34) - ramp(i, 46, 74)
        spin = 30 <= i < 50
        x = FX + round(43 * t)
        for q in range(FX, x + 18):  # the ice it needs under its feet
            if q >= EDGE - 6:
                c.px(q, 14, hexc("BFEAFF")); c.px(q, 15, hexc("5FA8D0"))
        turn = (i // 3) % 4 if spin else 0
        out = i < 40
        look = ((1, 0), (0, 0), (0, 0), (1, 0))[turn] if spin else (1 if out else 0, 0)
        self.put(c, i, x=x, y=FY - leap(i, 34, 46, 2), eyes="happy" if turn in (1, 2) else "wide" if 10 <= i < 30 else "happy" if 50 <= i < 77 else "open", look=look,
                 mouth="open" if 8 <= i < 50 else "grin" if i < 77 else "none", arms="" if i < 6 or i >= 74 else ("r", "", "l", "")[turn] if spin else "lr")
        if 6 < i < 74 and not spin:
            for q in range(5):
                c.px(x + (-2 - q * 2 - i % 2 if out else 18 + q * 2 + i % 2), 13 - (i + q * 3) % 4, WHITE, 1 - q * .16)
        if spin:
            for q in range(6):
                a = q / 6 * TAU + i / 2
                c.px(x + 7.5 + math.cos(a) * 12, 9 + math.sin(a) * 4, hexc("DDF4FF"))
        self.fg(c, i) if i < 3 or i >= 77 else None


def leap(i, a, b, top):
    """The height of a leap from frame a to b."""
    if not a <= i <= b:
        return 0
    t = (i - a) / (b - a); return round(4 * top * t * (1 - t))


# --------------------------------------------------------------------------------------------------- scenes

class Sunny(Scene):
    place = "sunny"

    def bg(self, c, i):
        if self.step <= JACKET_:
            winter_sun(c)
        else:
            sky(c, hexc("0A3A6B"), hexc("1A6A9C")); sun(c, i)
        pond(c, i); pad(c)

    def cannonball(self, c, i):
        """Leaps out of the picture and comes down in the pond."""
        self.bg(c, i)
        if i < 8:
            self.put(c, i, duck=min(3, i // 2))
        elif i < 17:
            t = i - 8
            self.put(c, i, y=FY - t * 2, legs=3 if t < 7 else 0, arms="lr", mouth="open")
        elif 23 <= i < 29:
            self.put(c, i, y=-22 + (i - 23) * 6, mouth="open", arms="lr")
        elif i >= 46:
            # First the eyes, then the rest, with a pad for a hat.
            rise = 12 - round(4 * ramp(i, 46, 52) + 8 * ramp(i, 60, 67))
            y = FY + rise
            self.put(c, i, y=y - leap(i, 60, 70, 2), wear=False, eyes="blink" if 54 <= i < 57 else "open", mouth="grin" if i > 60 else "smile")
            if i < 74:
                c.rect(FX + 3, y - 1 - leap(i, 60, 70, 2), 10, 1, hexc("58C64B")); c.rect(FX + 4, y - 2 - leap(i, 60, 70, 2), 7, 1, hexc("2E9B3C")); c.px(FX + 8, y - 3 - leap(i, 60, 70, 2), PINK)
            if i < 62:
                pond(c, i); c.px(FX - 2 - (i - 46) // 4, 14, WHITE); c.px(FX + 17 + (i - 46) // 4, 14, WHITE)
            if i >= 68:
                self.wear(c, i, FX, FY - 8 + round(8 * ramp(i, 68, 76)), 0)
        drops(c, i, 28, 17, 13, 34, 1.25, wide=1.6); drops(c, i, 30, 17, 13, 20, .8, seed=50)
        if 28 <= i < 34:
            h = (i - 27) * 2.2
            for x in range(8, 27):
                k = 1 - abs(x - 17) / 10
                top = 14 - h * (.35 + .65 * k) - (2 if x % 4 == 1 else 0)
                for y in range(max(0, round(top)), 15):
                    c.px(x, y, WHITE if y < top + 1.5 or abs(x - 17) < 3 else hexc("9FDCFF"))

    def all_acts(self):
        # Nobody jumps into a cold pond.
        self.acts = ("cannonball",) if self.step >= MILD_ else ("skim",)
        return super().all_acts()


class Hot(Scene):
    place = "hot"
    pose = dict(mouth="open")
    dressed = False

    def bob(self, i):
        return round(.5 + .5 * math.sin(i / 40 * TAU))

    def bg(self, c, i):
        sky(c, hexc("6B2A08"), hexc("8A4A10")); sun(c, i, 3, 3, 3.2, "FFB01F")

    def ring(self, c, y):
        for x in range(20):
            r = hexc("FF4D5E") if (x // 3) % 2 == 0 else WHITE
            for j in range(3):
                if not (j != 1 and x in (0, 19)):
                    c.px(FX - 2 + x, y + 9 + j, mix((0, 0, 0), r, (1, .92, .7)[j]))

    def fg(self, c, i, dy=None):
        self.ring(c, FY + (self.bob(i) if dy is None else dy))
        pond(c, i, y=13)

    def idle(self, c, i):
        self.bg(c, i)
        p = idle_pose(i)
        p["duck"] = 0
        self.put(c, i, y=FY + self.bob(i), **{**p, "mouth": "open" if i % 40 < 24 else "flat"})
        self.fit.fg(c, i, FX, FY); self.fg(c, i)

    def sip(self, c, i):
        """An ice-cold drink: it cools from the feet up."""
        self.bg(c, i)
        cool = ramp(i, 24, 46)
        drink = 14 <= i < 46
        self.put(c, i, skin="green" if cool > .5 else "warm", eyes="happy" if i >= 48 and i < 74 else "blink" if drink and i % 12 < 6 else "open", look=(1, 0), mouth="o" if drink else "grin" if i >= 48 else "open", blush=i >= 48)
        self.fg(c, i, 0)
        x = 36 - round(11 * ramp(i, 2, 12) - 11 * ramp(i, 62, 72))
        if i < 74:
            full = 1 - ramp(i, 16, 46)
            for j in range(6):
                c.rect(x, 7 + j, 6, 1, hexc("E8FBFF"), .9)
                if j >= 1 and j / 6 >= 1 - full:
                    c.rect(x + 1, 7 + j, 4, 1, hexc("FF9A2E") if j < 4 else hexc("FF5470"))
            c.line(x + 1, 7, x - 1, 5, hexc("FF4D8D")); c.line(x - 1, 5, x - 3, 5, hexc("FF4D8D"))
            if drink:
                c.line(x - 3, 5, FX + 9, 8, hexc("FF4D8D"))
            c.rect(x + 4, 5, 2, 2, hexc("FFE14D"))
        if 48 <= i < 70:
            for q in range(4):
                sparkle(c, (6, 30, 4, 28)[q], (6, 3, 11, 9)[q], max(0, 2 - abs((i - 48 - q * 4) - 4) // 2)) if q * 4 <= i - 48 < q * 4 + 9 else None

    def melt(self, c, i):
        """Too hot: it melts into a puddle, looks up from it, and springs back."""
        self.bg(c, i)
        t = Canvas(); frog(t, FX, FY, skin="warm", eyes="open" if i < 4 or i >= 74 else "half" if i < 40 else "wide" if i < 64 else "happy", mouth="open" if i < 4 or i >= 74 else "wavy" if i < 58 else "grin")
        sy = 1 - .72 * ramp(i, 6, 34)
        if i >= 48:
            u = i - 48
            sy = .28 + .72 * ramp(i, 48, 54) + (.4 * math.exp(-u / 8) * math.sin(u / 2.6) if 3 < u < 26 else 0)
        sx = 1 + (1 - sy) * .75
        for y in range(14):
            for x in range(EDGE + 2):
                u, v = int(round((x - 17) / sx + 17)), int(round(13 - (13 - y) / sy))
                if 0 <= u < 72 and 0 <= v < 16 and t.a[v, u, 3]:
                    c.px(x, y, tuple(t.a[v, u, :3].tolist()))
        # The hat rides down with the head, and is thrown up when it springs back.
        sunhat(c, FX, round(13 - 11 * sy) - leap(i, 50, 66, 5))
        if 32 <= i < 49:
            for ex in (7, 24):
                c.rect(ex - 1, 9, 5, 4, SKINS["warm"]["G"]); c.rect(ex, 8, 3, 1, SKINS["warm"]["L"])
                if 38 <= i < 41 or 43 <= i < 46:
                    c.rect(ex, 10, 3, 1, INK)
                else:
                    c.rect(ex, 9, 3, 3, WHITE); c.rect(ex + (1 if ex < 17 else 0), 10, 2, 2, INK)
        for q in range(3):
            if 8 <= i < 32:
                c.px(FX + 1 + q * 7, 4 + (i * .5 + q * 5) % 10, hexc("B9EF4E"))
        pond(c, i, y=13)
        away = ramp(i, 0, 8) - ramp(i, 66, 76)
        if away < .9:
            self.ring(c, FY + round(6 * away)); pond(c, i, y=13)

    acts = ("sip", "melt")


class Night(Scene):
    """Asleep: under a quilt when it freezes, in pyjamas when it is cool, on top of everything when it is warm."""
    place = "night"
    pose = dict(eyes="sleep", mouth="smile")
    dressed = False

    def __init__(self, step=MILD_, night=True, bright=False):
        super().__init__(step, True)
        self.pose.pop("coat", None)
        self.pose["skin"] = "green"
        if step == BOMBER_:
            self.pose["coat"] = PYJAMAS


    def bg(self, c, i):
        if self.step <= PUFFER_:
            aurora(c, i); ice(c); return
        sky(c, hexc("050A24"), hexc("0C1C44")); stars(c, i); moon(c); pond(c, i, True); pad(c)
        c.rect(3, 15, 3, 1, hexc("8F8A6A"))

    def wear(self, c, i, x, y, duck, mouth="none", off=()):
        if self.step <= PUFFER_:
            quilt(c, x, y, i)
        elif self.step == BOMBER_:
            for q in range(3, 13, 3):
                c.px(x + q, y + 9, PYJAMAS[2]); c.px(x + q, y + 10, PYJAMAS[2])
        if self.step <= MILD_:
            nightcap(c, x, y + duck, 1 if i % 40 in range(24, 36) else 0)
        elif self.step >= WARM_ and mouth == "smile" and i % 80 < 60:  # a bubble at its nose
            r = 1 + 1.7 * math.sin((i % 80) / 60 * math.pi)
            c.disc(x + 9 + r, y + duck + 6, r, hexc("BFEAFF"), .8); c.px(x + 9 + r * 1.4, y + duck + 6 - r * .5, WHITE)

    def flies(self, c, i, skip=False):
        for q in range(3):
            if skip and q == 0:
                continue
            a = i / 160 * TAU
            x, y = (29, 3, 27)[q] + 2 * math.sin(a * (1 + q % 2) + q), (8, 11, 12)[q] + 1.5 * math.cos(a * 2 + q * 2)
            k = .5 + .5 * math.sin(i / 20 * TAU / 2 + q * 2)
            c.px(x, y, hexc("E9FF5A"), .25 + .75 * k)

    def fg(self, c, i):
        self.flies(c, i)

    def idle(self, c, i):
        self.bg(c, i)
        self.put(c, i, duck=breath(i))
        t = i % 80
        for q in range(3):
            u = t - q * 14
            if 0 <= u < 36:
                x, y = 26 + u // 7 + q % 2, 7 - u // 5
                c.art(x, y, ["ZZZ", ".Z.", "ZZZ"] if q else ["ZZ", "ZZ"][:0] or ["ZZZ", ".Z.", "ZZZ"], dict(Z=hexc("9DB4FF")), 1 - u / 44)
        self.fg(c, i)

    def firefly(self, c, i):
        """A firefly lands on its nose. It opens one eye, and lets it stay a while."""
        self.bg(c, i)
        land = 18 <= i < 56
        self.put(c, i, eyes="half" if 24 <= i < 34 or 50 <= i < 60 else "open" if 34 <= i < 50 else "sleep", mouth="cat" if 30 <= i < 66 else "smile", look=(None, 0), blush=30 <= i < 66)
        self.flies(c, i, True)
        a, b = ramp(i, 0, 18), ramp(i, 56, 79)
        x = 29 + (17 - 29) * a + 12 * b + (0 if land else 2 * math.sin(i / 3))
        y = 8 + (6.4 - 8) * a + 1.6 * b + (0 if land else 1.5 * math.cos(i / 4))
        k = .55 + .45 * math.sin(i / 2.2)
        glow(c, x, y, 7 if land else 4, hexc("E9FF5A"), .7 * k if land else .4)
        c.px(x, y, hexc("FBFFC0"))

    def wish(self, c, i):
        """A shooting star crosses the whole bar, and the frog makes a wish."""
        self.bg(c, i)
        eyes = "sleep" if i < 8 or i >= 70 else "half" if i < 12 or i >= 64 else "wide" if i < 30 else "star" if i < 56 else "happy"
        self.put(c, i, eyes=eyes, mouth="o" if 12 <= i < 30 else "grin" if 30 <= i < 60 else "smile", blush=30 <= i < 64, duck=1 if i >= 72 and i < 76 else 0)
        self.fg(c, i)
        t = (i - 6) / 26
        if 0 <= t < 1.4:
            for q in range(16):
                u = t - q * .018
                if 0 <= u <= 1:
                    c.px(74 - 78 * u, 1 + 5 * math.sin(u * math.pi * .55), WHITE if q < 2 else mix(hexc("9DB4FF"), hexc("FFE58A"), 1 - q / 16), 1 - q / 17)
        for q in range(9):
            u = i - 12 - q * 3
            if 0 <= u < 18:
                sparkle(c, 70 - q * 8, 3 + int(rnd(q) * 6) + u // 5, max(0, 1 - abs(u - 6) // 5), hexc("FFE58A"))

    acts = ("firefly", "wish")


def butterfly(c, x, y, i, col="FF8AD8"):
    m = hexc(col)
    x, y = round(x), round(y)
    c.px(x, y, WHITE); c.px(x, y + 1, hexc("6A4A8A"))
    if (i // 3) % 2:
        for d in (-1, 1):
            c.px(x + d, y - 1, m); c.px(x + d, y, m); c.px(x + 2 * d, y - 1, m)
    else:
        for d in (-1, 1):
            c.px(x + d, y - 1, m)


class Partly(Scene):
    place = "partly"

    def bg(self, c, i):
        if self.night:
            sky(c, hexc("060D2A"), hexc("10264E")); stars(c, i); moon(c, 4, 3)
        elif self.step <= JACKET_:
            winter_sun(c)
        else:
            sky(c, hexc("0B3866"), hexc("1D6A96")); sun(c, i, 4, 3)
        s = round(math.sin(i / 160 * TAU) * 1.4)
        a = ("5C6E92", "8FA0C4", "3F4E70") if self.night else ("D5E2EE", "FFFFFF", "9DB4C8")
        cloud(c, -2 + s, 3, *a); cloud(c, 25 - s, 0, *a)
        grass(c, i, self.night)

    def path(self, i):
        a = i / 160 * TAU
        return 28 + 3 * math.sin(a), 8 + 2.4 * math.sin(a * 3)

    def fg(self, c, i):
        if self.step >= SWEATER_:  # too cold for butterflies below that
            butterfly(c, *self.path(i), i)

    def move(self, i):
        if self.step >= SWEATER_ and idle_pose(i)["eyes"] == "open" and "eyes" not in self.fit.move(i, FX):
            return dict(look=(1, 0 if i % 80 < 40 else -1))
        return {}

    def tongue(self, c, i):
        """A fly comes over the numbers. It does not get far."""
        self.bg(c, i)
        fx, fy = 74 - 24 * ramp(i, 0, 26), 6 + 2.5 * math.sin(i / 3.2)
        out = ramp(i, 27, 31) - ramp(i, 34, 41)
        caught = i >= 31
        gulp = 42 <= i < 50
        self.put(c, i, eyes="open" if i < 27 else "wide" if i < 41 else "happy" if i < 72 else "open", look=(1, 0), mouth="open" if 26 <= i < 42 else "flat" if gulp else "grin" if i < 74 and i >= 50 else "smile", duck=(1 if gulp and i % 4 < 2 else 0), blush=i >= 50)
        x0, y0 = FX + 9, FY + 7
        if out > 0:
            x1, y1 = x0 + (50 - x0) * out, y0 + (6 - y0) * out
            c.line(x0, y0, x1, y1, hexc("FF5470")); c.line(x0, y0 + 1, x1 - 1, y1 + 1, hexc("C22B4A")); c.rect(round(x1), round(y1) - 1, 2, 3, hexc("FF8FA3"))
            if caught:
                fx, fy = x1 + 1, y1
        if out > 0 or not caught:
            c.rect(round(fx), round(fy), 2, 1, hexc("B7C0CC")); c.px(fx + (0 if i % 2 else 1), fy - 1, WHITE)
        if 54 <= i < 72:
            t = i - 54
            for q in range(3):
                y = 10 - q * 3 - t // 4
                if t > q * 3:
                    c.ring(28 + q * 4, y, 1.4 - q * .4, hexc("BFEAFF"), 1 - t / 24)
        self.fg(c, i) if i >= 78 or i < 2 else butterfly(c, 28 + 10 * (ramp(i, 0, 12) - ramp(i, 64, 79)), self.path(i)[1] - 14 * (ramp(i, 0, 12) - ramp(i, 64, 79)), i)

    def friend(self, c, i):
        """The butterfly sits down on its head."""
        self.bg(c, i)
        a, b = ramp(i, 2, 22), ramp(i, 60, 79)
        sit = 22 <= i < 60
        px, py = self.path(0 if i < 40 else 0)
        x = px + (FX + 7.5 - px) * a + (px - FX - 7.5) * b
        y = py + (1 - py) * a + (py - 1) * b + (0 if sit else math.sin(i / 3) * 1.2 * (0 if i < 2 or i > 77 else 1))
        self.put(c, i, eyes="heart" if 38 <= i < 60 else "blink" if 30 <= i < 32 else "open", look=(None, -1), mouth="o" if 14 <= i < 30 else "grin" if 30 <= i < 66 else "smile", blush=sit)
        butterfly(c, x, y, i // 4 if sit else i)
        for q in range(4):
            t = i - 36 - q * 6
            if 0 <= t < 20:
                heart(c, (27, 3, 30, 5)[q], 9 - t // 2, 1)

    def all_acts(self):
        # Flies and butterflies are about when it is mild.
        self.acts = ("tongue", "friend") if self.step >= SWEATER_ else ("cloudhat",)
        return super().all_acts()


class Cloudy(Scene):
    place = "cloudy"

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.tea_time = self.step == SWEATER_
        if self.tea_time:
            self.pose["arms"] = "h"


    def bg(self, c, i):
        a, b = (hexc("0C1220"), hexc("1A2436")) if self.night else (hexc("26313F"), hexc("3B4A5C"))
        sky(c, a, b)
        k = ("4A566B", "6C7A92", "333D50") if self.night else ("93A1B3", "C9D3DF", "6B788A")
        for q, (x, y) in enumerate(((0, 0), (14, -2), (26, 1))):
            cloud(c, round(x + 2 * math.sin(i / 160 * TAU + q * 2)) - 1, y, *k)
        grass(c, i, self.night)

    def wear(self, c, i, x, y, duck, mouth="none", off=()):
        super().wear(c, i, x, y, duck, mouth, off)
        if self.tea_time:
            self.mug(c, x + 5, y + 9)

    def fg(self, c, i):
        if self.tea_time:
            self.steam(c, i)

    def move(self, i):
        return dict(eyes="blink", duck=2) if self.tea_time and 84 <= i < 104 else {}  # a sip

    def idle(self, c, i):
        if self.step == SWIM_:
            self.whew(c, i)
        else:
            super().idle(c, i)

    def whew(self, c, i):
        """Muggy: it pants with its tongue out, then wipes its brow and lets out a long breath."""
        self.bg(c, i)
        t = i % 80
        wipe = 42 <= t < 72
        blow = 52 <= t < 72
        duck = 1 if wipe else (t // 5) % 2
        self.put(c, i, duck=duck, blush=True, eyes="blink" if wipe else "weary", mouth="o" if blow else "flat" if wipe else "open")
        y = FY + duck
        red = hexc("FF6A3C")
        for q in (0, 1, 12, 13):  # flushed cheeks
            c.px(FX + 1 + q, y + 7, red)
        tongue = hexc("FF6B8A")
        if not wipe:
            c.rect(FX + 6, y + 8, 4, 2, tongue); c.rect(FX + 7, y + 10, 2, 1, tongue); c.px(FX + 8, y + 8, hexc("D43D62"))
        drop, shine = hexc("6FC8FF"), hexc("E4F8FF")
        for x, off in ((FX - 1, 0), (FX + 16, 20)):  # beads run down both sides
            s = (i + off) % 40
            if s < 28:
                c.px(x, y + 2 + s // 4, shine); c.px(x, y + 3 + s // 4, drop)
        if 42 <= t < 54:  # the back of a hand across the brow
            hx = FX + 13 - round(11 * ramp(t, 42, 53))
            c.line(FX + 16, FY + 9, FX + 17, y + 3, SKINS["warm"]["G"]); c.line(FX + 17, y + 2, hx + 3, y + 1, SKINS["warm"]["G"])
            c.rect(hx, y, 3, 2, SKINS["warm"]["L"])
        if 50 <= t < 64:  # and off it goes
            for q in range(4):
                s = t - 50 - q
                if s >= 0:
                    c.px(FX + 1 - s * (.6 + q * .15), y - 1 + q * .7 + s * s * .06, drop if q % 2 else shine)
        if blow:
            for q in range(3):
                s = t - 52 - q * 4
                if 0 <= s < 16:
                    puff(c, FX + 11 + s * .9, y + 7.5 - s * .1, .7 + s / 11, .85 * (1 - s / 17))
        self.fg(c, i)

    def cloudhat(self, c, i):
        """A cloud comes down on its head. It suits it, until it tickles."""
        self.bg(c, i)
        down = ramp(i, 4, 18)
        on = 18 <= i < 56
        sneeze = 56 <= i < 62
        self.put(c, i, eyes="open" if i < 34 else "happy" if i < 46 else "half" if i < 56 else "x" if sneeze else "open", look=(None, -1), mouth="o" if 10 <= i < 24 or 46 <= i < 56 else "cat" if i < 46 and i >= 24 else "open" if sneeze else "smile", duck=2 if sneeze else 1 if 18 <= i < 22 else 0, blush=24 <= i < 46)
        rows = ["....LLLLL....", "..MMMMMLLLL..", ".MMMMMMMMLLL.", "MMMMMMMMMMMML", "DMMMMDDDMMMMM"]
        if i < 56:
            y = round(-6 + 5 * down) + (1 if on and i % 20 < 10 else 0) - (0 if not on else 0)
            c.art(FX + 1, y, rows, dict(M=hexc("DCE6F0"), L=WHITE, D=hexc("9FB0C4")))
        else:
            for q in range(14):
                t = i - 56
                a = -math.pi * (q + .5) / 14
                puff(c, 17 + math.cos(a) * t * 1.3, 5 + math.sin(a) * t * .5 + t * .05, 1.2 if t < 10 else .4, max(0, 1 - t / 22))
        self.fg(c, i)

    acts = ("cloudhat",)


COAT = (hexc("B98445"), hexc("7E5526"), hexc("E2B878"))


class Fog(Scene):
    """Three steps: coat and scarf, coat, and nothing but the lantern."""
    place = "fog"
    dressed = False

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.pose["coat"] = COAT if self.step <= SWEATER_ else None


    def bg(self, c, i):
        a, b = (hexc("0A0F18"), hexc("16202A")) if self.night else (hexc("28323A"), hexc("3E4C50"))
        sky(c, a, b)
        for x, h in ((2, 9), (5, 6), (29, 8), (32, 5)):
            c.rect(x, 14 - h, 1, h, mix(b, (0, 0, 0), .5)); c.px(x + 1, 14 - h + 2, mix(b, (0, 0, 0), .5))
        ground(c, 14, hexc("27402F") if not self.night else hexc("12241A"), hexc("16261C"))

    def wear(self, c, i, x, y, duck, mouth="none", off=()):
        if self.step <= SWEATER_:
            c.rect(x + 7, y + 9, 2, 3, COAT[1]); c.px(x + 6, y + 10, hexc("FFE28A")); c.px(x + 9, y + 10, hexc("FFE28A"))
        if self.step <= PUFFER_:
            scarf(c, x, y, col=REDKNIT)

    def lamp(self, c, i, power=1.0, x=28, lift=0):
        sway = round(math.sin(i / 40 * TAU) * .8)
        glow(c, x + sway, 9 - lift, 7.5 * power, hexc("FFB53A"), .75)
        c.line(x - 4, 11 - lift, x - 1, 6 - lift, COAT[0]); c.rect(x - 1, 5 - lift, 2, 1, hexc("9BEF4E"))
        c.rect(x - 1 + sway, 7 - lift, 3, 1, hexc("8A6A3A")); c.rect(x - 1 + sway, 8 - lift, 3, 3, hexc("FFE79A")); c.px(x + sway, 9 - lift, WHITE); c.rect(x - 1 + sway, 11 - lift, 3, 1, hexc("8A6A3A"))

    def mist(self, c, i, k=.42, hole=None):
        col = hexc("8FA0B4") if self.night else hexc("C3CED6")
        for y in range(16):
            for x in range(EDGE):
                v = math.sin(x * .28 + i / 160 * TAU * (1 if y % 6 < 3 else -1) + y * 1.3) * .5 + .5
                v *= .35 + .65 * (math.sin(y * 1.05 + 1 + math.sin(i / 80 * TAU) * .5) * .5 + .5)
                if hole:
                    v *= min(1, max(0, (math.hypot(x - hole[0], y - hole[1]) - hole[2]) / 5))
                if v > .3:
                    c.px(x, y, col, round(k * v * 6) / 6 * fade(x))

    def fg(self, c, i):
        self.mist(c, i); self.lamp(c, i)

    def light(self, c, i):
        """It holds the lantern up, the fog draws back, and there is company."""
        self.bg(c, i)
        up = ramp(i, 4, 18) - ramp(i, 58, 74)
        self.put(c, i, eyes="wide" if 16 <= i < 30 else "happy" if 30 <= i < 58 else "open", mouth="o" if 16 <= i < 30 else "grin" if i < 60 and i >= 30 else "smile", look=(1, -1))
        self.mist(c, i, .42, (22, 7, 30 * up - 4) if up > .15 else None)
        self.lamp(c, i, 1 + 1.0 * up, 28, round(4 * up))
        for q in range(10):
            a = up * (.5 + .5 * math.sin(i / 3 + q * 1.7))
            if up > .3:
                c.px((2 + q * 7.3) % 70 + 2 * math.sin(i / 14 + q), 3 + (q * 5) % 11 + math.cos(i / 11 + q), hexc("E9FF5A"), a) if a > .2 else None

    def boo(self, c, i):
        """The fog closes until only two eyes are left. Then: boo!"""
        self.bg(c, i)
        thick = ramp(i, 2, 20) - ramp(i, 48, 52)
        jump = leap(i, 48, 58, 2)
        self.put(c, i, y=FY - jump, eyes="open" if i < 48 else "wide" if i < 60 else "happy", mouth="smile" if i < 48 else "open" if i < 62 else "grin", arms="lr" if 48 <= i < 64 else "", blush=i >= 60)
        self.mist(c, i)
        if thick > 0:
            for y in range(16):
                for x in range(EDGE):
                    c.px(x, y, mix(hexc("4A5862"), hexc("93A3AF"), .5 + .5 * math.sin(x * .35 + y + i / 9)), min(.97, thick * 1.05) * fade(x))
            if 14 <= i < 48:
                shut = 26 <= i < 29 or 40 <= i < 42
                lx = 0 if 30 <= i < 38 else 1
                for ex in (FX + 2, FX + 11):
                    if shut:
                        c.rect(ex, 4, 3, 1, INK)
                    else:
                        c.rect(ex, 3, 3, 3, WHITE); c.rect(ex + lx, 4, 2, 2, INK)
        else:
            self.lamp(c, i)
        if 48 <= i < 60:
            for q in range(10):
                a = q / 10 * TAU; t = i - 46
                puff(c, 17 + math.cos(a) * t * 1.9, 8 + math.sin(a) * t, 1, 1 - t / 15)

    acts = ("light", "boo")


LEAF = hexc("F08A24")


class Wind(Scene):
    place = "wind"
    pose = dict(mouth="flat")

    def bg(self, c, i):
        if self.night:
            sky(c, hexc("070E24"), hexc("142A44")); stars(c, i); moon(c, 4, 3)
        else:
            sky(c, hexc("12455F"), hexc("2A7486"))
        for q in range(5):
            t = (i + q * 8) % 40
            x, y = -10 + t * 1.5, (2, 5, 8, 11, 6)[q]
            for s in range(7):
                if 0 <= x - s < EDGE:
                    c.px(x - s, y, hexc("BFE6EE"), .5 * (1 - s / 7) * fade(x - s))
        grass(c, i, self.night, 1 + (i // 5) % 2)

    def leaves(self, c, i, n=3):
        for q in range(n):
            t = (i + q * 27) % 80
            x, y = -4 + t * .95 * (1 + q * .1), 3 + q * 4 + 2 * math.sin(t / 5 + q)
            if x < EDGE:
                col = (LEAF, hexc("E8C33A"), hexc("D8502E"))[q % 3]
                c.px(x, y, col, max(.2, fade(x))); c.px(x + 1, y + (1 if (t // 4) % 2 else 0), col, max(.2, fade(x)))

    def fg(self, c, i):
        self.leaves(c, i)

    def move(self, i):
        e = dict(x=FX + (1 if (i // 4) % 5 == 0 else 0), mouth="flat")
        if 20 <= i < 40 or 90 <= i < 110:
            e.update(eyes="blink", mouth="wavy")
        return e

    def smack(self, c, i):
        """A big leaf, right in the face."""
        self.bg(c, i)
        hit = 14 <= i < 46
        blow = 46 <= i < 54
        self.put(c, i, x=FX + (1 if 14 <= i < 18 else 0), eyes="wide" if i < 14 and i > 5 else "x" if 54 <= i < 62 else "happy" if 62 <= i < 76 else "open", look=(0, 0), mouth="open" if blow else "o" if i < 14 and i > 5 else "grin" if i >= 62 and i < 76 else "flat", duck=1 if 14 <= i < 18 or 40 <= i < 46 else 0)
        self.fg(c, i)
        rows = ["......LL....", "...LLMMMLL..", ".LMMMSMMMML.", "MMMSSMMSSMMM", ".DMMMSMMMMD.", "...DDSMDD...", ".....S......"]
        pal = dict(L=hexc("FFB650"), M=LEAF, S=hexc("9A4A12"), D=hexc("C2620F"))
        if i < 14:
            c.art(round(-14 + (FX + 16) * (i / 14)), 5 + round(2 * math.sin(i / 2)), rows, pal)
        elif hit:
            c.art(FX + 2 + (1 if 26 <= i < 40 and i % 4 < 2 else 0), 4, rows, pal)
        elif i < 72:
            t = i - 46
            c.art(round(FX + 2 + t * 2.4), round(4 - 3 * math.sin(t / 5) + t * .1), rows, pal)

    def glide(self, c, i):
        """It grabs a leaf and takes off, out over the numbers and back."""
        self.bg(c, i)
        t = ramp(i, 10, 74)
        a = t * TAU
        x = FX + 22 * (1 - math.cos(a))
        y = FY - 0 * a
        up = ramp(i, 8, 20) - ramp(i, 64, 74)
        y = FY + round(up * (2 + 1.5 * math.sin(i / 5)))
        self.leaves(c, i)
        if up > .05:
            self.put(c, i, x=round(x), y=y + 1, eyes="wide" if i < 26 else "happy" if i < 64 else "open", mouth="open" if i < 64 else "grin", arms="lr")
            lx = round(x) - 3
            c.rect(lx + 3, 0, 16, 1, hexc("7BD84A")); c.rect(lx, 1, 22, 1, hexc("3FA83A")); c.rect(lx + 11, 1, 11, 1, hexc("58C64B")); c.rect(lx, 2, 3, 1, hexc("1B8234")); c.rect(lx + 19, 2, 3, 1, hexc("3FA83A"))
            c.line(lx + 1, 3, lx + 1, 4, hexc("1B8234")); c.line(lx + 20, 3, lx + 20, 4, hexc("1B8234"))
        else:
            self.put(c, i, eyes="open" if i < 74 else "open", mouth="flat" if i < 6 else "grin" if i >= 72 else "o", duck=1 if i in range(4, 8) or i in range(74, 77) else 0)

    acts = ("smack", "glide")


RAINCOAT = (hexc("FFC21A"), hexc("C98500"), hexc("FFE878"))


def ripple(c, i, x, y, off, col=hexc("8AD8FF")):
    t = (i + off) % 20
    if t < 9:
        for d in (-1, 1):
            c.px(x + d * (t // 2), y, col, (1 - t / 10) * fade(x))


class Rain(Scene):
    """Three steps: raincoat and scarf, raincoat, and a rain hat with nothing else."""
    place = "rain"
    dressed = False

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.coat = self.pose["coat"] = RAINCOAT if self.step <= MILD_ else None
        self.pose["skin"] = "green"


    def bg(self, c, i):
        a, b = (hexc("060C1C"), hexc("0E1C34")) if self.night else (hexc("142438"), hexc("243C56"))
        sky(c, a, b)
        k = ("36425A", "4E5C78", "252F44") if self.night else ("5E6E84", "8696AC", "434F62")
        for q, x in enumerate((-1, 9, 19, 27)):
            cloud(c, x, -2 + q % 2 * -1, *k)
        ground(c, 14, hexc("1B4F7C") if not self.night else hexc("10304E"), hexc("0F3454"))
        rain(c, i, 12)
        for q, x in enumerate((3, 29, 7, 25)):
            ripple(c, i, x, 14 + q % 2, q * 6)

    def wear(self, c, i, x, y, duck, mouth="none", off=()):
        if not self.coat:
            wester(c, x, y + duck); return
        hood(c, x, y + duck)
        for q in range(3, 13, 9):
            c.px(x + q, y + 10, RAINCOAT[1])
        c.rect(x + 7, y + 9, 1, 2, RAINCOAT[1])
        if self.step <= BOMBER_:
            scarf(c, x, y, col=REDKNIT)

    def fg(self, c, i):
        for q, x in enumerate((FX + 3, FX + 8, FX + 13)):
            t = (i + q * 7) % 20
            if t < 5:
                c.px(x - t // 2 - 1, 0 if t < 3 else 1, hexc("BFEAFF")); c.px(x + t // 2 + 1, 0 if t < 3 else 1, hexc("BFEAFF"))
        rain(c, i, 4, seed=20, col=hexc("9AD4FF"))

    def umbrella(self, c, i):
        """Out comes a leaf umbrella; it spins, and rains on everyone else."""
        self.bg(c, i)
        up = ramp(i, 4, 12) - ramp(i, 66, 74)
        spin = 22 <= i < 60
        dy = round(4 * up)
        self.put(c, i, y=FY + dy, wear=False, eyes="happy" if spin else "open", look=(None, -1), mouth="grin" if spin else "smile", arms="r" if up > .5 else "")
        if up < .5:
            self.wear(c, i, FX, FY + dy, 0)
        w = round(12 * up)
        if w > 1:
            cx = FX + 8
            p = (i // 2) % 6
            for x in range(-w, w + 1):
                top = 0 if abs(x) < w * .55 else 1 if abs(x) < w * .85 else 2
                for yy in range(top, 4 if abs(x) > w - 2 else 3):
                    rib = (x + (p if spin else 0) * 1) % 6 == 0
                    c.px(cx + x, yy, hexc("1B8234") if rib else hexc("9BEF4E") if yy == top else hexc("45C43C"))
            c.line(FX + 18, 4, FX + 18, 6 + dy, hexc("1B8234"))
        if spin:
            for q in range(18):
                t = (i - 22 - q * 2)
                if 0 <= t < 26:
                    s = 1 if q % 2 else -1
                    c.px(17 + s * (11 + t * (1.0 + rnd(q) * 1.1)), 3 - t * .22 + t * t * .025, hexc("BFEAFF") if q % 3 else WHITE)

    def stomp(self, c, i):
        """Two jumps in the puddle, the second a big one."""
        self.bg(c, i)
        y = FY - leap(i, 6, 18, 4) - leap(i, 26, 42, 9)
        air = 6 < i < 18 or 26 < i < 42
        self.put(c, i, y=y, legs=2 if 8 < i < 15 or 28 < i < 38 else 0, arms="lr" if air else "", eyes="happy" if air or i >= 44 and i < 72 else "open", mouth="open" if air else "grin" if i >= 18 and i < 74 else "smile", duck=2 if 2 <= i <= 6 or 18 <= i < 22 or 23 <= i < 26 or 42 <= i < 46 else 0, blush=i >= 42)
        drops(c, i, 18, 17, 13, 14, .8, wide=1.2)
        drops(c, i, 42, 17, 13, 40, 1.2, wide=1.9, seed=9); drops(c, i, 43, 17, 13, 16, .8, seed=77)
        self.fg(c, i)

    acts = ("umbrella", "stomp")


class Storm(Scene):
    """Three steps under the mushroom: jacket and scarf, sweater, nothing."""
    place = "storm"
    pose = dict(mouth="wavy")
    dressed = False

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.pose["skin"] = "green"

    def wear(self, c, i, x, y, duck, mouth="none", off=()):
        if self.step <= SWEATER_:
            self.fit.wear(c, i, x, y, duck, mouth, ("hat",))
        if self.step <= BOMBER_:
            scarf(c, x, y, col=REDKNIT)

    STRIKES = ((36, 4), (116, 30))

    def flash(self, i):
        for at, _ in self.STRIKES:
            if at <= i < at + 3 or at + 5 <= i < at + 8:
                return 1
        return 0

    def bolt(self, c, x, y1=13, k=1.0):
        pts = [(x, -1), (x + 2, 3), (x - 1, 5), (x + 2, 9), (x, y1)]
        for a, b in zip(pts, pts[1:]):
            c.line(a[0] + 1, a[1], b[0] + 1, b[1], hexc("FFD23C"), k); c.line(*a, *b, WHITE, k)

    def sky(self, c, i, lit):
        a, b = (hexc("3C3470"), hexc("6A62A8")) if lit else ((hexc("08061A"), hexc("140F30")) if self.night else (hexc("171232"), hexc("2A2350")))
        sky(c, a, b)
        for q, x in enumerate((-2, 8, 18, 27)):
            cloud(c, x, -1 - q % 2, *(("8A84C0", "C8C4F0", "5C5690") if lit else ("3D3860", "5A5484", "2A2646")))
        ground(c, 14, hexc("22304E"), hexc("151E36"))

    def bg(self, c, i, strikes=True):
        lit = strikes and self.flash(i)
        self.sky(c, i, lit)
        if lit:
            for at, x in self.STRIKES:
                if at <= i < at + 8:
                    self.bolt(c, x)
        rain(c, i, 15, slant=.3, col=hexc("6F9CE8"))

    def cap(self, c, y=0, x=FX):
        """The mushroom it hides under."""
        m, l, d = hexc("E23B3B"), hexc("FF7C6E"), hexc("9C1F2C")
        for j, (a, b) in enumerate(((5, 11), (2, 14), (0, 16), (-2, 18), (-3, 19))):
            for q in range(a, b):
                c.px(x + q, y + j, l if q > b - 4 and j < 4 else d if j == 4 or q < a + 1 else m)
        for q, j in ((4, 1), (5, 1), (10, 2), (11, 2), (0, 3), (1, 3), (14, 3), (7, 0)):
            c.px(x + q, y + j, hexc("FFF1E0"))

    def idle(self, c, i):
        self.bg(c, i)
        fl = any(at <= i < at + 26 for at, _ in self.STRIKES)
        tremble = (i // 2) % 2 if fl else 0
        p = idle_pose(i)
        self.put(c, i, x=FX + tremble, y=FY + 2, eyes="wide" if fl else p["eyes"], look=(p["look"][0], -1), mouth=("wavy" if (i // 3) % 2 else "wavy2") if fl else "frown", duck=0)
        self.cap(c, 0 if not fl else 1)
        self.fg(c, i)

    def fg(self, c, i):
        for q, x in enumerate((FX - 3, FX + 18)):
            t = (i + q * 10) % 20
            c.px(x, 5 + t * .6, hexc("9AC4FF")) if t < 15 else None

    def put(self, c, i, x=FX, y=FY + 2, **p):
        super().put(c, i, x, y, **p)

    def pet(self, c, i):
        """The hand can only reach the mushroom. It helps all the same."""
        self.bg(c, i, False)
        calm = 14 <= i < 72
        self.put(c, i, eyes="blink" if 8 <= i < 14 else "happy" if calm else "open", mouth="cat" if calm else "frown", blush=calm)
        s = round(2 * math.sin(max(0, i - 14) / 46 * TAU * 2)) if 14 <= i < 60 else 0
        self.cap(c, (2 if abs(s) < 1 else 1) if 14 <= i < 60 else 0)
        hand(c, FX + 2 + s * 2, round(-8 + 6 * ramp(i, 3, 14) - 6 * ramp(i, 60, 68)))
        self.fg(c, i)
        for q, (at, x) in enumerate(((18, 29), (30, 1), (42, 30), (52, 2))):
            t = i - at
            if 0 <= t < 24:
                heart(c, x + round(math.sin(t / 5 + q)), 10 - t // 2, 2 if q % 2 == 0 else 1)

    def zap(self, c, i):
        """It should not have stuck a finger out."""
        shock = 14 <= i < 34
        x = FX + ((i // 2) % 2 if shock else 0)
        lit = shock and (i // 2) % 2 == 0
        self.sky(c, i, lit)
        if shock:
            self.bolt(c, 16 + (i // 3) % 3, 6)
            t = Canvas(); frog(t, 0, 0, eyes="wide", mouth="none", arms="")
            for yy in range(12):
                for xx in range(16):
                    if t.a[yy, xx, 3]:
                        c.px(x + xx, FY + 2 + yy, hexc("0A0A1C") if lit else hexc("FFF9C4"))
            bone, y = (WHITE if lit else hexc("2A2350")), FY + 2
            for ex in (x + 1, x + 10):
                c.ring(ex + 2, y + 2, 1.6, bone)
            c.rect(x + 3, y + 5, 10, 1, bone)
            for q in range(3, 13, 2):
                c.px(x + q, y + 6, bone); c.px(x + q, y + 7, bone)
            c.rect(x + 7, y + 8, 2, 4, bone); c.rect(x + 4, y + 9, 8, 1, bone); c.rect(x + 5, y + 11, 6, 1, bone)
            for q in range(8):
                a = q / 8 * TAU + i; c.px(17 + math.cos(a) * (13 + i % 3), 8 + math.sin(a) * 8, hexc("FFE14D"))
        else:
            rain(c, i, 15, slant=.3, col=hexc("6F9CE8"))
            sooty = 34 <= i < 62
            shake = (i // 2) % 2 if 58 <= i < 66 else 0
            self.put(c, i, x=FX + shake, coat=None if sooty else self.pose.get("coat"), wear=not sooty, skin="soot" if sooty else "green", eyes="x" if 34 <= i < 46 else "blink" if 46 <= i < 49 or 52 <= i < 55 else "wide" if sooty else "open", look=(None, -1), mouth="o" if sooty else "frown" if i < 8 else "flat" if i < 14 else "grin" if i < 74 else "frown", arms="r" if 4 <= i < 14 else "")
            if sooty:
                for q in range(4):
                    t = (i - 34 + q * 6) % 24
                    puff(c, FX + 3 + q * 3 + math.sin(t / 4), 3 - t / 5, .9, .8 * (1 - t / 24), hexc("8C8C96"))
            if 60 <= i < 72:
                for q in range(10):
                    t = i - 60; a = q / 10 * TAU
                    c.px(17 + math.cos(a) * (8 + t), 9 + math.sin(a) * (4 + t * .6), hexc("4B4B4B"))
        lift = round(9 * (ramp(i, 13, 16) - ramp(i, 66, 74)))
        if lift < 7:
            self.cap(c, -lift)

    def peek(self, c, i):
        """All the way in; then one eye, the other, and out again."""
        self.bg(c, i, False)
        inn = ramp(i, 2, 10) - ramp(i, 60, 66)
        dy = round(9 * inn)
        if dy < 6:
            self.put(c, i, y=FY + 2, duck=min(3, dy), eyes="wide" if i < 30 else "happy" if i < 74 else "open", mouth="wavy" if i < 30 else "grin" if i < 74 else "frown")
        jig = (i // 2) % 2 if 12 <= i < 20 else 0
        if dy < 6:
            self.cap(c, dy, FX + jig)
        else:
            # The whole head slides out from under the brim, which it lifts a little on the way.
            for a, b, side in ((20, 40, -1), (40, 60, 1)):
                if a <= i < b:
                    break
            e = ramp(i, a, a + 5) - ramp(i, b - 5, b)
            top = dy - round(2 * e)
            c.rect(FX + 5, top + 5, 6, 11 - top, hexc("F3E3C8"))
            if e > 0:
                frog(c, FX + round(9 * side * e), 11 - round(2 * e), eyes="blink" if a + 10 <= i < a + 12 else "open", look=(max(0, side), 0), mouth="none")
                for x in range(FX - 2, FX + 18):  # the brim's shadow, over the eye that stays inside
                    if tuple(c.a[top + 5, x, :3].tolist()) in (WHITE, INK, SKINS["green"]["G"], SKINS["green"]["L"]):
                        c.px(x, top + 5, SKINS["green"]["D"])
            self.cap(c, top, FX + jig)
        if 60 <= i < 68:
            for q in range(3):
                c.px(FX - 4 - (i - 60) // 3, 5 + q * 4, WHITE); c.px(FX + 19 + (i - 60) // 3, 5 + q * 4, WHITE)
        self.fg(c, i) if dy < 2 else None

    acts = ("zap", "peek")


class Snow(Scene):
    place = "snow"
    pose = dict(mouth="smile")
    BUMPS = [0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 0, 0]

    def bg(self, c, i):
        a, b = (hexc("0A1230"), hexc("1B2A54")) if self.night else (hexc("2A3E5E"), hexc("4A6688"))
        sky(c, a, b); snowfall(c, i, 11)
        for x, h in ((3, 8), (30, 7)):  # firs, white on top
            for j in range(h):
                w = j // 2 % 3 + j // 4
                for q in range(-w, w + 1):
                    c.px(x + q, 13 - h + j, hexc("DCEBFA") if j % 2 == 0 and q > 0 or j == 0 else hexc("1F5A48"), fade(x + q))
        ground(c, 14, hexc("C9DCF0") if self.night else WHITE, hexc("7E9CC4") if self.night else hexc("B9D2EC"), self.BUMPS)

    def fg(self, c, i):
        snowfall(c, i, 5, 30, True)

    def move(self, i):
        return dict(look=(None, -1)) if 20 <= i < 48 and self.step >= PUFFER_ else {}

    def snowball(self, c, i):
        """It rolls one, winds up, and it is for you."""
        self.bg(c, i)
        roll = i < 16
        throw = 24 <= i < 30
        self.put(c, i, eyes="open" if i < 16 else "wink" if i < 30 else "wide" if i < 40 else "happy" if i < 74 else "open", look=(None, 0), mouth="cat" if i < 30 else "o" if i < 38 else "grin" if i < 74 else "smile", arms="h" if roll else "r" if i < 26 else "", duck=2 if 16 <= i < 24 else 0)
        if roll:
            c.disc(FX + 7.5, 12, .5 + i / 8, WHITE)
        elif i < 24:
            c.disc(FX + 19, 3 + 1, 2, WHITE)
        self.fg(c, i)
        if 24 <= i < 32:
            t = (i - 24) / 8
            c.disc(FX + 19 + (36 - FX - 19) * t, 4 + 4 * t - 4 * math.sin(t * math.pi), 2 + 7 * t * t, WHITE)
        if i >= 32:
            t = i - 32
            size = min(1.0, .55 + t * .2)
            for x in range(72):
                slip = max(0, t - 9) * (.22 + .34 * rnd(x // 4 + 5)) + max(0, t - 9) ** 2 * .008
                for y in range(16):
                    a = math.atan2((y - slip - 7) * 2.2, x - 36)
                    r = (30 + 4 * math.sin(a * 7 + 1) + 3 * math.sin(a * 12)) * size
                    d = math.hypot(x - 36, (y - slip - 7) * 2.2)
                    if y >= slip - 1 and d < r:
                        c.px(x, y, hexc("A9CBEA") if d > r - 3 and y > 7 or y < slip else hexc("DCEBFA") if rnd(x * 31 + y * 17) > .86 else WHITE)
            for q in range(12):
                a = q / 12 * TAU
                if t < 10:
                    c.px(36 + math.cos(a) * (18 + t * 3), 7 + math.sin(a) * (6 + t), WHITE)

    def flake(self, c, i):
        """One perfect snowflake, on the tongue."""
        self.bg(c, i)
        t = ramp(i, 2, 30)
        y = -4 + 11 * t
        x = 17 + 5 * math.sin(i / 7) * (1 - t)
        got = i >= 30
        cold = 32 <= i < 48
        self.put(c, i, x=FX + ((i // 2) % 2 if cold else 0), skin="ice" if cold else self.pose["skin"], eyes="open" if i < 30 else "x" if cold else "happy" if i < 74 else "open", look=(None, -1), mouth="open" if i < 32 else ("wavy" if (i // 2) % 2 else "wavy2") if cold else "grin" if i < 74 else "smile", blush=i >= 48)
        if 6 <= i < 34:
            c.rect(FX + 6, FY + 7, 4, 3, hexc("FF5470")); c.rect(FX + 6, FY + 9, 4, 1, hexc("FF8FA3"))
        if not got:
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                c.px(x + dx, y + dy, WHITE if (dx + dy) % 2 == 0 else hexc("9FD4FF"))
        self.fg(c, i)
        for q in range(4):
            u = i - 48 - q * 4
            if 0 <= u < 18:
                heart(c, (27, 3, 29, 5)[q], 8 - u // 2, 1)

    acts = ("snowball", "flake")


class Blizzard(Snow):
    """A storm at the two coldest steps: the snow comes sideways, and the frog holds on to its scarf."""

    def bg(self, c, i):
        a, b = (hexc("0B1228"), hexc("2A3858")) if self.night else (hexc("3A4A62"), hexc("8296B0"))
        sky(c, a, b)
        for q, x in enumerate((-2, 8, 18, 27)):
            cloud(c, x, -2 + q % 2, *(("2C3856", "42507A", "1E2840") if self.night else ("66768E", "8494AC", "4C5A72")))
        for x, h in ((3, 8), (30, 7)):  # the firs lean away from the wind
            for j in range(h):
                w = j // 2 % 3 + j // 4
                lean = round((h - j) * .3 * (1 + .4 * math.sin(i / 20 * TAU)))
                for q in range(-w, w + 1):
                    c.px(x + q + lean, 13 - h + j, hexc("DCEBFA") if q < 0 or j == 0 else hexc("1F5A48"), fade(x + q + lean))
        ground(c, 14, hexc("C9DCF0") if self.night else WHITE, hexc("7E9CC4") if self.night else hexc("B9D2EC"), self.BUMPS)
        self.gale(c, i, 22, 0, .75)

    def gale(self, c, i, n, seed, k):
        """Flakes with a tail, nearly level; each crosses in a second."""
        for q in range(n):
            p = (i / 20 + rnd(q * 5 + seed)) % 1
            x, y = -6 + 46 * p, rnd(q * 3 + seed) * 17 - 4 + 6 * p + .8 * math.sin(p * TAU + q)
            for s in range(3):
                if y < 15:
                    c.px(x - s, y - s * .25, WHITE, k * (1, .55, .25)[s] * fade(min(EDGE - 1, max(0, x - s))) if x - s < EDGE else 0)

    def wear(self, c, i, x, y, duck, mouth="none", off=()):
        super().wear(c, i, x, y, duck, mouth, off)
        if "hat" not in off and self.step == PARKA_:
            for q in (5, 6, 7, 8):  # snow that stays on the hood
                c.px(x + q, y + duck - 2, WHITE)
        for q in range(7):  # the loose end of the scarf
            yy = y + 9 + math.sin(i / 20 * TAU * 2 - q * .9) * min(q, 3) * .55
            c.px(x + 14 + q, yy, hexc(REDKNIT[1] if q % 3 == 2 else REDKNIT[0])); c.px(x + 14 + q, yy + 1, hexc(REDKNIT[2]))

    def fg(self, c, i):
        self.gale(c, i, 16, 40, 1)

    def move(self, i):
        gust = 30 <= i % 80 < 64
        return dict(eyes="blink", x=FX + 1 + (i // 2) % 2) if gust else {}

    def buried(self, c, i):
        """It snows in, up to the eyes. Then it shakes itself."""
        self.bg(c, i)
        up = ramp(i, 4, 34) if i < 54 else 0
        shake = 48 <= i < 60
        x = FX + ((i // 2) % 2 * 2 - 1 if shake else 0)
        self.put(c, i, x=x, eyes="x" if 54 <= i < 60 else "blink" if 24 <= i < 27 or 48 <= i < 54 else "happy" if 60 <= i < 77 else "open", look=((i // 8) % 2, 0) if 28 <= i < 48 else (None, 0),
                 mouth="grin" if 58 <= i < 77 else "none", blush=i >= 60, arms="lr" if 58 <= i < 68 else "")
        if up:
            for q in range(EDGE):
                hump = math.exp(-((q - 17) / 9.5) ** 2)
                top = 14 - up * (2 + 6.4 * hump) + .5 * math.sin(q * 1.7)
                for y in range(max(0, round(top)), 16):
                    c.px(q, y, mix((0, 0, 0), WHITE if y < top + 1.6 else hexc("D3E3F5") if y < top + 4 else hexc("B9D2EC"), fade(q)))
        for q in range(30):
            t = i - 54
            if 0 <= t < 20:
                a = q / 30 * TAU; v = .9 + rnd(q) * 1.5
                px, py = 17 + math.cos(a) * (8 + t * v * 1.5), 8 + math.sin(a) * (4 + t * v * .5) + t * t * .03
                c.px(px, py, WHITE); c.px(px + 1, py, hexc("D3E3F5")) if t < 9 else None
        self.fg(c, i)

    acts = ("buried", "snowball")


class Cold(Scene):
    """Sun on ice: a clear day at the two coldest steps."""
    place = "cold"
    pose = dict(mouth="flat")

    def bg(self, c, i):
        winter_sun(c); ice(c)

    acts = ("skate",)


class Lost(Scene):
    """No forecast: the frog has a map and no idea."""
    pose = dict(mouth="flat")
    dressed = False

    def __init__(self):
        super().__init__(WARM_)

    def bg(self, c, i):
        sky(c, hexc("12182A"), hexc("222C44")); grass(c, i, True)

    def fg(self, c, i, dy=0):
        for x, h in ((3, 0), (29, 10)):
            y = 4 + round(math.sin((i + h * 4) / 40 * TAU)) + dy
            c.art(x - 1, y, ["QQQ", "..Q", ".Q.", "...", ".Q."], dict(Q=hexc("FFC928")), .95 * max(.7, fade(x)))

    def move(self, i):
        return dict(look=((i // 40) % 2, 0), arms="r" if 90 <= i < 130 else "")

    def shrug(self, c, i):
        self.bg(c, i)
        up = 10 <= i < 50
        self.put(c, i, eyes="blink" if 16 <= i < 30 else "happy" if 50 <= i < 74 else "open", mouth="wavy" if i < 50 else "grin" if i < 74 else "flat", arms="lr" if up else "", duck=1 if up else 0)
        self.fg(c, i, 0)

    acts = ("shrug",)


class Load(Scene):
    """The forecast is on its way, and so is the frog."""

    def idle(self, c, i):
        for y in range(16):
            for x in range(EDGE):
                c.px(x, y, mix((0, 0, 0), mix(hexc("0F5590"), hexc("06263F"), y / 15), fade(x)))
        for x in range(EDGE):
            c.px(x, 0 if (x + i // 5) % 8 < 4 else 1, hexc("8AD8FF"), .8 * fade(x))
        for q, x in enumerate((3, 6, 28)):
            for j in range(5 + q):
                c.px(x + round(math.sin(i / 40 * TAU + j * .8)), 15 - j, hexc("2E9B3C"), fade(x))
        a = i / 80 * TAU
        x, y = 17 + 5 * math.sin(a), 8 + 1.5 * math.sin(2 * a)
        d = 1 if math.cos(a) > 0 else -1
        for s in range(3, 10):
            c.px(x - d * s, y + math.sin(i / 10 * TAU - s * .8) * min(1.6, (s - 2) * .4), hexc("45C43C") if s < 7 else hexc("1B8234"))
            if s < 6:
                c.px(x - d * s, y + 1, hexc("1B8234"))
        c.disc(x, y, 3, hexc("45C43C")); c.px(x + 1, y - 2, hexc("9BEF4E")); c.px(x, y - 2, hexc("9BEF4E"))
        c.rect(round(x + (0 if d > 0 else -1)), round(y - 1), 2, 2, WHITE); c.px(round(x + (1 if d > 0 else -1)), round(y), INK)
        c.px(x + d * 2, y + 1, PINK)
        for q in range(3):
            t = (i + q * 27) % 80
            c.px(24 + q * 3 + math.sin(t / 6), 14 - t / 6, hexc("BFEAFF"), .8 * max(.3, fade(24 + q * 3)))


Partly.cloudhat = Cloudy.cloudhat   # below the step of the flies, a cloud drops by instead


def every():
    """Every scene the app can show, by the name of its file: the place, the step, s for bright sun, _n for night.
    Where the clothes hide under something else, a few steps share a scene; src/screen.ts knows which."""
    out = {}
    for step in range(8):
        for place, kind, steps in (("cold", Cold, (0, 1)), ("sunny", Sunny, range(2, 6)), ("hot", Hot, (7,))):
            if step in steps:
                out[f"{place}{step}"] = kind(step)
                if place == "sunny" and step <= SWEATER_:  # above that it always wears sunglasses
                    out[f"{place}{step}s"] = kind(step, bright=True)
    for place, kind, steps in (("partly", Partly, range(6)), ("cloudy", Cloudy, (0, 1, 2, 3, 4, 6, 7)), ("wind", Wind, range(7)), ("snow", Snow, (0, 1, 2)),
                               ("rain", Rain, (3, 5, 6)), ("storm", Blizzard, (0, 1)), ("storm", Storm, (3, 4, 6)), ("fog", Fog, (1, 3, 6))):
        for step in steps:
            out[f"{place}{step}"] = kind(step); out[f"{place}{step}_n"] = kind(step, night=True)
    for step in (1, 3, 5, 6):
        out[f"night{step}"] = Night(step)
    return out


ALL = {**every(), "lost": Lost(), "load": Load()}


def hop(c, i):
    """Over the forecast: three hops, one for each day, and out."""
    n = 14
    k, t = divmod(i, n)
    x0 = -20 + 24 * (k + t / n)
    y = 4 - round(4 * 6 * (t / n) * (1 - t / n) / 1.5)
    if t < 2:
        frog(c, round(x0), 4, duck=2, eyes="happy", mouth="grin")
    else:
        frog(c, round(x0), y, legs=2 if 2 < t < 9 else 0, eyes="happy" if k % 2 else "open", look=(1, 0), mouth="open")
    for q in range(1, 5):
        for d in range(6):
            s = i - q * n
            if 0 <= s < 8:
                c.px(-12 + 24 * q + (d - 2.5) * (1 + s * .5), 15 - (s * .5 if d % 2 else s * .25), hexc("9BEF4E"), 1 - s / 9)
