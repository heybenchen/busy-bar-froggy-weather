"""Reads the glyphs that the app uses off the display of BUSY Bar Emulator, into glyphs.json: the slides draw the bar's
own fonts. Needs pillow and a running emulator that shows its menu. Usage: python3 tools/glyphs.py [address]"""
import base64, json, pathlib, sys, time, urllib.request
BASE = f"http://{sys.argv[1] if len(sys.argv) > 1 else '127.0.0.1:8640'}/api/"
FONTS = {"tiny": "0123456789APMOTUWEHFRS", "small": "0123456789-%", "extra_large": "0123456789-", "large": "0123456789-"}
X, Y = 2, 1


def call(method, path, body=None):
    request = urllib.request.Request(BASE + path, method=method, data=json.dumps(body).encode() if body else None, headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(request).read()


def lit(text, font):
    call("POST", "display/draw", dict(application_name="glyphs", priority=90, elements=[
        dict(id="t", type="text", text=text, font=font, color="#FFFFFFFF", x=X, y=Y)]))
    time.sleep(.2)
    screen = base64.b64decode(call("GET", "screen?display=0"))
    return {(i % 72 - X, i // 72 - Y) for i in range(72 * 16) if screen[i * 3] > 127}


out = {}
for font, chars in FONTS.items():
    last = lit("8", font)
    points = {c: lit(c, font) for c in chars}
    # How far the next glyph is moved on: where an 8 after this one stands.
    width = {c: next(n for n in range(1, 14) if both == points[c] | {(x + n, y) for x, y in last}) for c in chars for both in [lit(c + "8", font)]}
    rows = [y for p in points.values() for _, y in p]
    top, end = min(rows), max(rows) + 1
    out[font] = dict(top=top, height=end - top, glyphs={
        c: [width[c], ["".join(".#"[(x, y) in points[c]] for x in range(width[c])) for y in range(top, end)]] for c in chars})
call("DELETE", "display/draw", dict(application_name="glyphs"))
(pathlib.Path(__file__).parent / "glyphs.json").write_text(json.dumps(out, indent=1) + "\n")
