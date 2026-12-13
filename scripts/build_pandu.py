"""Bangun sprite Pandu (SVG) dari mesin pixel-art.

Port dari docs/superpowers/specs/pandu32-mockup.js.
  python scripts/build_pandu.py          tulis SVG ke app/static/brand/pandu
  python scripts/build_pandu.py --check  bangun di memori, validasi, bandingkan dengan berkas
  python scripts/build_pandu.py --dump kenyang   cetak grid ASCII
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.pandu import MOODS, PANDU_DIR  # noqa: E402

OUT_DIR = ROOT / "app" / "static" / PANDU_DIR

K = '#141414'
W = '#F8F8F5'
WH = '#FFFFFF'
G = '#DCDCD6'
B = '#1F1F1F'
BH = '#3C3C3C'
Y = '#FFD23F'
YH = '#FFE57D'
YD = '#E0A106'
YDD = '#B07A00'
U = '#1E40AF'
R = '#DC2626'
P = '#F7A8B8'
PD = '#E0748F'
D = '#7CC8F2'
DL = '#BFE6FA'
SH = '#E9D896'
BR = '#8B4A2B'
BRD = '#5E2F18'
N = 34

FRAMES = {
    "lapar": [0, 3, 6],
    "semangat": [0, 3],
    "menghitung": [0, 2, 4, 6],
    "bangga": [0, 4],
    "sedih": [0, 4],
    "melambai": [0, 3],
    "ngemil": [0, 2],
    "pusing": [0, 3, 6, 9],
    "tidur": [0, 4, 8, 12],
    "joget": [0, 3, 6, 9],
    "nyanyi": [0, 4],
    "makan": [0, 2, 4],
}

# pose, eyes, mouth, prop, blush
SPEC = {
    "lapar": dict(pose="idle", eyes="normal", mouth="drool"),
    "semangat": dict(pose="up", eyes="sparkle", mouth="grin", prop="sparkle"),
    "menghitung": dict(pose="coin", eyes="up", mouth="tongue", prop="coinflip"),
    "kenyang": dict(pose="belly", eyes="happy", mouth="smile", blush=1),
    "bangga": dict(pose="coin", eyes="wink", mouth="smirk", prop="coin", blush=1),
    "bingung": dict(pose="idle", eyes="odd", mouth="wavy", prop="sweat"),
    "sedih": dict(pose="idle", eyes="sad", mouth="frown"),
    "kaget": dict(pose="up", eyes="big", mouth="o"),
    "menunjuk": dict(pose="point", eyes="right", mouth="smile"),
    "melambai": dict(pose="wave", eyes="happy", mouth="grin", blush=1),
    "ngemil": dict(pose="bowl", eyes="happy", mouth="chew", prop="bowl", blush=1),
    "pusing": dict(pose="idle", eyes="x", mouth="wavy", prop="stars"),
    "tidur": dict(pose="idle", eyes="closed", mouth="tiny", prop="bubble"),
    "joget": dict(pose="dance", eyes="happy", mouth="grin", prop="notes", blush=1),
    "nyanyi": dict(pose="mic", eyes="closed", mouth="sing", prop="notes"),
    "makan": dict(pose="bowl", eyes="normal", mouth="chew", prop="bowl", sticks=1, blush=1),
}


def jround(v):
    return math.floor(v + 0.5)


def ell(cx, cy, rx, ry, rot=0):
    def test(x, y):
        dx, dy = x - cx, y - cy
        if rot:
            c, s = math.cos(rot), math.sin(rot)
            dx, dy = dx * c + dy * s, -dx * s + dy * c
        return dx * dx / (rx * rx) + dy * dy / (ry * ry) <= 1
    return test


def paint(g, test, fill, border, shade=None):
    m = [[bool(test(x - 1, y - 1)) for x in range(N)] for y in range(N)]

    def at(x, y):
        return 0 <= y < N and 0 <= x < N and m[y][x]

    for y in range(N):
        for x in range(N):
            if m[y][x]:
                edge = border and (not at(x - 1, y) or not at(x + 1, y)
                                   or not at(x, y - 1) or not at(x, y + 1))
                if edge:
                    g[y][x] = K if border is True else border
                else:
                    g[y][x] = (shade(x - 1, y - 1) if shade else None) or fill


def px(g, cells, c):
    for x, y in cells:
        if 0 <= y + 1 < N and -1 <= x < N - 1:
            g[y + 1][x + 1] = c


def get(g, x, y):
    if 0 <= y + 1 < N and 0 <= x + 1 < N:
        return g[y + 1][x + 1]
    return None


def Rm(a):
    return [(31 - x, y) for x, y in a]


def blob(cx, cy, ry):
    return lambda x, y: BH if (y < cy - ry * 0.3 and x < cx) else None


def sq(x0, x1, y0, y1):
    return [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]


def build(mood, t):
    M = SPEC[mood]
    g = [[None] * N for _ in range(N)]
    paint(g, ell(15.5, 31.5, 10.5, 0.9), SH, False)
    paint(g, ell(11, 30, 2.8, 1.6), B, True, blob(11, 30, 1.6))
    paint(g, ell(20, 30, 2.8, 1.6), B, True, blob(20, 30, 1.6))
    body = ell(15.5, 27, 9, 8)
    paint(g, lambda x, y: body(x, y) and y <= 29.4, Y, True,
          lambda x, y: YD if (x > 21.5 or y > 28.5) else (YH if (x < 10 and y < 26) else None))
    for y in range(19, 31):
        for x in range(32):
            c = get(g, x, y)
            if c == K or c is None:
                continue
            d = abs(x - 15.5)
            if y <= 23 and d <= 23.5 - y:
                px(g, [(x, y)], '#E6E6E1' if x > 15 else WH)
            elif y <= 24 and d <= 24.5 - y:
                px(g, [(x, y)], YDD)
            elif x == 15 and 24 <= y <= 29:
                px(g, [(x, y)], YD)
    px(g, [(16, 25), (16, 28)], K)
    px(g, [(9, 26), (10, 26), (11, 26), (12, 26), (9, 27), (12, 27)], YD)
    paint(g, ell(19.5, 25, 2.4, 2.4), U, True, lambda x, y: R if x >= 20 else None)

    def armL(cx, cy, rot):
        paint(g, ell(cx, cy, 2.3, 3.6, rot), Y, True, lambda x, y: YH if x < cx - 0.8 else None)

    def armR(cx, cy, rot):
        paint(g, ell(cx, cy, 2.3, 3.6, rot), Y, True, lambda x, y: YD)

    def paw(cx, cy):
        paint(g, ell(cx, cy, 1.9, 1.7), B, True, blob(cx, cy, 1.7))

    def cuff(cx, y):
        for x in range(jround(cx - 2), jround(cx + 2) + 1):
            c = get(g, x, y)
            if c in (Y, YH, YD):
                px(g, [(x, y)], YDD)

    after = []

    def idleL():
        armL(6.8, 24.5, 0)
        cuff(6.8, 27)
        paw(6.8, 28.4)

    def idleR():
        armR(24.2, 24.5, 0)
        cuff(24.2, 27)
        paw(24.2, 28.4)

    pose = M["pose"]
    if pose == "belly":
        armL(8, 24, 0.55)
        armR(23, 24, -0.55)
        paw(PAW_BELLY[0], PAW_BELLY[1])
        paw(PAW_BELLY[2], PAW_BELLY[1])
    elif pose == "coin":
        idleL()
        armR(25.4, 21.5, -0.35)
        after.append(lambda: paw(27, 18.2))
    elif pose == "up":
        s = 0.5 if (t // 3) % 2 else 0
        armL(6.2, 20.5, 0.55)
        armR(24.8, 20.5, -0.55)

        def ups():
            paw(4.6, 17.6 - s)
            paw(26.4, 17.6 - s)
        after.append(ups)
    elif pose == "point":
        idleL()
        paint(g, ell(25, 23.2, 3.6, 2.1), Y, True, lambda x, y: YD)
        cuff(27, 23)

        def pt():
            paw(29, 23.2)
            px(g, [(31, 23)], B)
        after.append(pt)
    elif pose == "wave":
        idleL()
        r = 0.45 if (t // 3) % 2 else 0.05
        armR(25.3, 20, r)
        after.append(lambda: paw(25.3 + 3.6 * math.tan(r) * 0.9, 16.6))
    elif pose == "dance":
        up_left = (t // 3) % 2 == 0
        if up_left:
            armL(6.2, 20.5, 0.55)
            idleR()
            after.append(lambda: paw(4.6, 17.6))
        else:
            idleL()
            armR(24.8, 20.5, -0.55)
            after.append(lambda: paw(26.4, 17.6))
    elif pose == "mic":
        idleL()
        armR(22.5, 22.5, -0.9)
        after.append(lambda: paw(20.2, 20.6))
    elif pose == "bowl":
        armL(9, 24.5, 0.6)
        armR(22, 24.5, -0.6)
    else:
        idleL()
        idleR()

    paint(g, ell(7.5, 5, 3.4, 3.4), B, True, blob(7.5, 5, 3.4))
    paint(g, ell(23.5, 5, 3.4, 3.4), B, True, blob(23.5, 5, 3.4))
    paint(g, ell(8, 5.6, 1.5, 1.5), '#4A4A4A', False)
    paint(g, ell(23, 5.6, 1.5, 1.5), '#4A4A4A', False)
    head_hi = ell(12, 7.4, 4.5, 2)
    paint(g, ell(15.5, 12, 10.5, 8.3), W, True,
          lambda x, y: WH if head_hi(x, y) else (G if y >= 17 else None))
    patch = [(11, 9), (12, 9), (10, 10), (11, 10), (12, 10), (13, 10), (9, 11), (10, 11),
             (11, 11), (12, 11), (13, 11), (9, 12), (10, 12), (11, 12), (12, 12), (13, 12),
             (9, 13), (10, 13), (11, 13), (12, 13), (13, 13), (9, 14), (10, 14), (11, 14),
             (12, 14), (10, 15), (11, 15)]
    px(g, patch + Rm(patch), B)

    E = M["eyes"]
    blink = E == "normal" and t % 28 == 27
    two = sq(11, 12, 11, 12) + sq(19, 20, 11, 12)
    if blink:
        px(g, [(11, 12), (12, 12), (19, 12), (20, 12)], WH)
    elif E == "normal":
        px(g, two, WH)
        px(g, [(12, 12), (19, 12)], K)
    elif E == "up":
        px(g, two, WH)
        px(g, [(12, 11), (20, 11)], K)
    elif E == "right":
        px(g, two, WH)
        px(g, [(12, 12), (20, 12)], K)
    elif E == "happy":
        e = [(10, 12), (11, 11), (12, 11), (13, 12)]
        px(g, e + Rm(e), WH)
    elif E == "closed":
        e = [(10, 12), (11, 13), (12, 13), (13, 12)]
        px(g, e + Rm(e), WH)
    elif E == "wink":
        px(g, [(10, 12), (11, 11), (12, 11), (13, 12)], WH)
        px(g, sq(19, 20, 11, 12), WH)
        px(g, [(19, 12)], K)
    elif E == "big":
        px(g, sq(11, 13, 10, 12) + sq(18, 20, 10, 12), WH)
        px(g, [(12, 11), (19, 11)], K)
    elif E == "sparkle":
        px(g, sq(11, 13, 10, 12) + sq(18, 20, 10, 12), WH)
        px(g, sq(12, 13, 11, 12) + sq(18, 19, 11, 12), K)
        px(g, [(12, 11), (18, 11)], WH)
    elif E == "sad":
        px(g, two, WH)
        px(g, [(11, 12), (12, 12), (19, 12), (20, 12)], K)
        px(g, [(10, 10), (11, 10), (20, 10), (21, 10)], K)
        if (t // 4) % 2:
            px(g, [(10, 14), (21, 14)], D)
        px(g, [(10, 15), (21, 15)], D)
    elif E == "x":
        e = [(10, 10), (12, 10), (11, 11), (10, 12), (12, 12)]
        px(g, e + Rm(e), WH)
    elif E == "odd":
        px(g, sq(11, 13, 10, 12), WH)
        px(g, [(12, 11)], K)
        px(g, [(19, 12)], WH)

    px(g, [(8, 15), (9, 15), (22, 15), (23, 15)], P)
    if M.get("blush"):
        px(g, [(7, 15), (8, 16), (9, 16), (24, 15), (23, 16), (22, 16)], P)
    px(g, [(15, 15), (16, 15)], K)

    Mo = M["mouth"]
    if Mo == "drool":
        px(g, [(14, 17), (15, 17), (16, 17), (17, 17), (14, 18), (17, 18), (15, 19), (16, 19)], K)
        px(g, [(15, 18), (16, 18)], P)
        px(g, [(18, 18), (18, 19), (18, 20)][:1 + (t // 3) % 3], D)
    elif Mo == "tongue":
        px(g, [(14, 17), (15, 17), (16, 17)], K)
        px(g, [(17, 17), (17, 18)], P)
    elif Mo == "smile":
        px(g, [(13, 17), (14, 18), (15, 18), (16, 18), (17, 18), (18, 17)], K)
    elif Mo == "grin":
        px(g, [(13, 17), (18, 17), (14, 18), (17, 18), (15, 19), (16, 19)], K)
        px(g, [(14, 17), (15, 17), (16, 17), (17, 17), (15, 18), (16, 18)], P)
        px(g, [(15, 18), (16, 18)], PD)
    elif Mo == "smirk":
        px(g, [(14, 18), (15, 18), (16, 18), (17, 17)], K)
    elif Mo == "wavy":
        px(g, [(13, 18), (14, 17), (15, 18), (16, 17), (17, 18), (18, 17)], K)
    elif Mo == "frown":
        px(g, [(13, 18), (14, 17), (15, 17), (16, 17), (17, 17), (18, 18)], K)
    elif Mo == "o":
        px(g, [(15, 17), (16, 17), (14, 18), (17, 18), (15, 19), (16, 19)], K)
        px(g, [(15, 18), (16, 18)], PD)
    elif Mo == "sing":
        if (t // 4) % 2:
            px(g, [(15, 17), (16, 17), (14, 18), (17, 18), (15, 19), (16, 19)], K)
            px(g, [(15, 18), (16, 18)], PD)
        else:
            px(g, [(14, 17), (15, 17), (16, 17), (17, 17), (14, 18), (17, 18), (15, 19), (16, 19)], K)
            px(g, [(15, 18), (16, 18)], PD)
    elif Mo == "chew":
        if (t // 2) % 2:
            px(g, [(14, 17), (15, 18), (16, 18), (17, 17)], K)
        else:
            px(g, [(14, 18), (15, 18), (16, 18), (17, 18)], K)
    else:
        px(g, [(15, 18), (16, 18)], K)

    pr = M.get("prop")
    if pr in ("coinflip", "coin"):
        rx = 2.7 if pr == "coin" else [2.7, 1.9, 0.9, 1.9][(t // 2) % 4]
        paint(g, ell(28.6, 13.8, rx, 2.7), Y, True,
              lambda x, y: YD if (abs(x - 28.6) < 0.6 and rx > 1.5 and abs(y - 13.8) < 1.6)
              else (YH if (x < 28 and y < 13 and rx > 1.5) else None))
    for f in after:
        f()
    if pr == "coin" and (t // 4) % 2:
        px(g, [(30, 9), (29, 10), (30, 10), (31, 10), (30, 11)], WH)
    if pr == "notes":
        def note(x, y):
            px(g, [(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1), (x + 1, y - 1), (x + 1, y - 2), (x + 2, y - 2)], K)
        if (t // 3) % 2 or (pose == "mic" and (t // 4) % 2):
            note(1, 9)
            note(29, 5)
        else:
            note(1, 6)
            note(29, 9)
    if pr == "sweat":
        paint(g, ell(3.6, 9.5, 1.1, 1.6), D, False, lambda x, y: DL if y < 9 else None)
        px(g, [(3, 7)], D)
    if pr == "sparkle":
        on = (t // 3) % 2

        def st(x, y):
            px(g, [(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)], YDD)
        if on:
            st(2, 4)
            st(29, 6)
        else:
            st(4, 2)
            st(28, 3)
    if pr == "stars":
        a = t * 0.5
        for o in (0, 2.1, 4.2):
            x = jround(15.5 + 9 * math.cos(a + o))
            y = jround(2.5 + 1.5 * math.sin(a + o))
            px(g, [(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)], YDD)
    if pr == "bubble":
        r = [0.6, 1, 1.5, 1][(t // 4) % 4]
        paint(g, ell(18 + r * 0.4, 16.8, r + 0.3, r + 0.3), DL, D)
    if pr == "bowl":
        bowl_a = ell(15.5, 24, 6, 4.4)
        bowl_b = ell(15.5, 25, 4.8, 4.4)
        paint(g, lambda x, y: bowl_a(x, y) and y >= 24, BR, True,
              lambda x, y: BRD if x > 18 else ('#A8623A' if y < 26 else None))
        paint(g, lambda x, y: bowl_b(x, y) and y < 25, WH, True,
              lambda x, y: '#E6E6E1' if x > 17 else None)
        paw(PAW_BOWL[0], PAW_BOWL[1])
        paw(PAW_BOWL[2], PAW_BOWL[1])
    if M.get("sticks"):
        lift = [0, 2, 1][(t // 2) % 3]
        for i in range(6):
            px(g, [(21 + i, 24 - i - lift), (22 + i, 24 - i - lift)], BR)
        if lift:
            px(g, [(20, 24 - lift), (21, 25 - lift)], WH)
    if pose == "mic":
        px(g, [(19, 21), (19, 22), (19, 23)], K)
        px(g, sq(18, 20, 18, 20), K)
        px(g, [(19, 19)], '#4A4A4A')
    return g


# Paw centres (left x, y, right x). The mockup had belly 11/20 @ 26.6 and bowl 9.6/21.4 @ 26.4,
# where the paws fused with the arm outline. Shifted 1 px down and inward so a yellow gap shows.
PAW_BELLY = (12.5, 27.6, 18.5)
PAW_BOWL = (10.6, 27.4, 20.4)


def frames_for(mood):
    return FRAMES.get(mood, [0])


def rects(g, x_off=0):
    out = []
    for y, row in enumerate(g):
        x = 0
        while x < N:
            c = row[x]
            if not c:
                x += 1
                continue
            x2 = x
            while x2 + 1 < N and row[x2 + 1] == c:
                x2 += 1
            out.append(f'<rect x="{x + x_off}" y="{y}" width="{x2 - x + 1}" height="1" fill="{c}"/>')
            x = x2 + 1
    return out


def svg(grids):
    w = N * len(grids)
    body = []
    for i, g in enumerate(grids):
        body += rects(g, N * i)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {N}" '
            f'shape-rendering="crispEdges">' + "".join(body) + "</svg>\n")


def all_outputs():
    files = {}
    for mood, n in MOODS.items():
        ts = frames_for(mood)
        assert len(ts) == n, f"{mood}: {len(ts)} frames, MOODS says {n}"
        grids = [build(mood, t) for t in ts]
        for i, g in enumerate(grids):
            assert len(g) == N and all(len(r) == N for r in g), f"{mood}[{i}] not {N}x{N}"
            assert any(c for r in g for c in r), f"{mood}[{i}] is empty"
        files[f"pandu-{mood}.svg"] = svg(grids[:1])
        if n > 1:
            files[f"pandu-{mood}-sheet.svg"] = svg(grids)
    return files


CHARS = {K: "#", W: "w", WH: "W", G: "g", B: "b", BH: "h", Y: "y", YH: "Y", YD: "d", YDD: "D",
         U: "u", R: "r", P: "p", PD: "q", D: "s", DL: "l", SH: "~", BR: "o", BRD: "O",
         '#E6E6E1': "e", '#4A4A4A': "k", '#A8623A': "a"}


def dump(mood, t=0):
    for y, row in enumerate(build(mood, t)):
        print(f"{y:2d} " + "".join(CHARS.get(c, "?") if c else "." for c in row))


def main(argv):
    if "--dump" in argv:
        mood = argv[argv.index("--dump") + 1]
        dump(mood, 0)
        return 0
    files = all_outputs()
    if "--check" in argv:
        stale = [n for n, s in files.items()
                 if not (OUT_DIR / n).exists() or (OUT_DIR / n).read_text(encoding="utf-8") != s]
        if stale:
            print("stale or missing: " + ", ".join(stale), file=sys.stderr)
            return 1
        print(f"ok: {len(files)} files")
        return 0
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, s in files.items():
        (OUT_DIR / name).write_text(s, encoding="utf-8", newline="\n")
    print(f"wrote {len(files)} files to {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
