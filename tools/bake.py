"""Draws every animation and icon of the app into src/. Needs numpy and pillow, and a checkout of
github.com/busy-app/busybar-firmware for BUSY's own .anim converter, a program of its own that is run once for every
file (it needs colorlog and requests).
Usage: python3 tools/bake.py <busybar-firmware checkout> [name ...]"""
import json, pathlib, subprocess, sys, tempfile, zipfile
from PIL import Image
root = pathlib.Path(__file__).resolve().parent.parent
CONVERTER = pathlib.Path(sys.argv[1]) / "scripts/seq2anim.py"
from frog import Canvas, SKINS, INK, WHITE
import icons, scenes, slides
only = set(sys.argv[2:])
out = root / "src/animations"
total = 0


def bake(name, parts, fps):
    """parts: [(section, frames)]; every section starts with a whole frame, so the bar can jump to it."""
    global total
    if only and name not in only:
        return
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t); n = 0; sections = []; pack = zipfile.ZipFile(t / "in.zip", "w")
        for section, frames in parts:
            start = n
            for c in frames:
                Image.fromarray(c.a, "RGBA").save(t / f"{n}.png"); pack.write(t / f"{n}.png", f"in/{n}.png"); n += 1
            sections.append(dict(name=section, start=start, end=n - 1))
        pack.writestr("in/meta.json", json.dumps(dict(fps=fps, color_mode="argb8888", sections=sections))); pack.close()
        subprocess.run([sys.executable, CONVERTER, "-o", out / f"{name}.anim", t / "in.zip"], check=True)
    size = (out / f"{name}.anim").stat().st_size; total += size
    print(name, n, "frames", size)
    return out / f"{name}.anim"


def play(fn, n):
    for i in range(n):
        c = Canvas(); fn(c, i); yield c


acts = {}
for name, s in scenes.ALL.items():
    parts = [("idle", play(s.idle, scenes.IDLE))]
    if name != "load":
        parts += [(f"act{q}", play(getattr(s, a), scenes.ACT)) for q, a in enumerate(("pet", *s.all_acts()))]
        acts[name] = len(parts) - 1
    bake(name, parts, scenes.FPS)
# How many reactions each file has. The app reads its list of scenes from here.
(root / "src/scenes.json").write_text(json.dumps(acts, indent=2) + "\n")


def mirrored(c, i):
    scenes.hop(c, i); c.a = c.a[:, ::-1].copy()


bake("hop", [("right", play(scenes.hop, 64)), ("left", play(mirrored, 64))], scenes.FPS)
for prefix, names, fn in (("i_", icons.BIGS, icons.big), ("s_", icons.SMALLS + icons.NIGHTS, icons.small), ("p_", icons.FALLS, icons.fall)):
    for name in names:
        bake(prefix + name, [("idle", (fn(name, i) for i in range(icons.N)))], 10)

slides.bake_all(bake)

# The menu icons: the frog's face, with the sun behind it on the front.
front = Canvas(8, 8)
g = SKINS["green"]
front.art(0, 0, [".LL..LL.", "GWKLGWKL", "GKKGGKKL", "GGGGGGGL", "GGGGGGGL", "PKGGGGKP", "DGKKKKGG", ".DDGGGG."], dict(g, K=INK, W=WHITE))
Image.fromarray(front.a, "RGBA").save(root / "src/appmeta/icon_front_8x8.png")
back = Canvas(11, 11)
back.art(0, 1, [".XXX...XXX.", "XX.XX.XX.XX", "X...X.X...X", "XXXXXXXXXXX", "XXXXXXXXXXX", "X.XXXXXXX.X", "XX.......XX", "XXXXXXXXXXX", ".XXXXXXXXX."], dict(X=(136, 136, 136)))
Image.fromarray(back.a, "RGBA").save(root / "src/appmeta/icon_back_11x11.png")
# A degree sign: the bar's fonts have none.
deg = Canvas(3, 3); deg.art(0, 0, [".W.", "W.W", ".W."], dict(W=WHITE)); Image.fromarray(deg.a, "RGBA").save(root / "src/images/deg.png")
print("total", total)
