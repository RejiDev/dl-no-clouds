"""Generate the 18x18 booster HUD icons (effect-textures/boost_*.png), stdlib only.
These reskin hijacked vanilla effects (see EFFECT_ICONS in build.py):
  boost_gold -> gold coin, boost_mf -> purple sparkle, boost_xp -> green orb w/ plus.
Rerun after tweaking; build.py picks the PNGs up. Also writes boost_*@16x.png previews."""
import zlib, struct, os

S = 18

def png(pix):  # pix[y][x] = (r,g,b,a)
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))
    raw = b"".join(b"\x00" + b"".join(bytes(p) for p in row) for row in pix)
    ihdr = struct.pack(">IIBBBBB", len(pix[0]), len(pix), 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))

def blank():
    return [[(0, 0, 0, 0)] * S for _ in range(S)]

def hx(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)

def circle(pix, cx, cy, r_out, r_in, rim, fill, shine):
    for y in range(S):
        for x in range(S):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if d <= r_in:
                # top-left quadrant catches the light
                pix[y][x] = shine if (x - cx) + (y - cy) < -r_in * 0.55 else fill
            elif d <= r_out:
                pix[y][x] = rim

def coin():
    pix = blank()
    circle(pix, 8.5, 8.5, 7.6, 6.1, hx("8f5a00"), hx("ffc94a"), hx("ffeaa0"))
    for y in range(S):  # bottom-right inner shadow crescent
        for x in range(S):
            d = ((x - 8.5) ** 2 + (y - 8.5) ** 2) ** 0.5
            if 4.6 <= d <= 6.1 and (x - 8.5) + (y - 8.5) > 3.4:
                pix[y][x] = hx("d99a1e")
    for y in range(6, 12):  # simple embossed slot so it reads "coin" at HUD size
        pix[y][8] = pix[y][9] = hx("b3781a")
    return pix

def sparkle():
    pix = blank()
    main, tip, core = hx("c77dff"), hx("7b2fff"), (255, 255, 255, 255)
    cx = cy = 8
    for i in range(-7, 8):  # 4-point star, tapering spokes
        w = 2 if abs(i) <= 1 else (1 if abs(i) <= 4 else 0)
        col = main if abs(i) <= 4 else tip
        for j in range(-w, w + 1):
            if 0 <= cy + i < S and 0 <= cx + j < S:
                pix[cy + i][cx + j] = col
            if 0 <= cy + j < S and 0 <= cx + i < S:
                pix[cy + j][cx + i] = col
    for i in (-6, -5, 5, 6):  # spoke tips darken
        pix[cy + i][cx] = tip
        pix[cy][cx + i] = tip
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if abs(dx) + abs(dy) <= 1:
                pix[cy + dy][cx + dx] = core
    for sx, sy in ((3, 3), (14, 4), (13, 14)):  # satellite glints
        pix[sy][sx] = hx("a0f0ff")
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if 0 <= sy + dy < S and 0 <= sx + dx < S and pix[sy + dy][sx + dx][3] == 0:
                pix[sy + dy][sx + dx] = (160, 240, 255, 140)
    return pix

def orb():
    pix = blank()
    circle(pix, 7.5, 9.5, 6.6, 5.2, hx("2e7d1f"), hx("7ee02e"), hx("c8ff7a"))
    # "+" badge top-right: white arms with a dark outline so it reads on any background
    plus = [(14 + i, 4) for i in range(-2, 3)] + [(14, 4 + i) for i in range(-2, 3)]
    for x, y in plus:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if 0 <= x + dx < S and 0 <= y + dy < S and pix[y + dy][x + dx][3] == 0:
                    pix[y + dy][x + dx] = hx("1e5214")
    for x, y in plus:
        pix[y][x] = (255, 255, 255, 255)
    return pix

def globalize(pix):
    """Global-booster variant: shrink the base icon toward center and ring it with a cyan
    aura (dashed circle), so personal and global read as siblings at HUD size."""
    out = blank()
    for y in range(S):  # nearest-neighbour shrink to ~14/18, centered
        for x in range(S):
            sx, sy = round((x - 8.5) * 18 / 14 + 8.5), round((y - 8.5) * 18 / 14 + 8.5)
            if 0 <= sx < S and 0 <= sy < S:
                out[y][x] = pix[sy][sx]
    import math
    for step in range(64):  # dashed aura ring
        a = step / 64 * 2 * math.pi
        if (step // 4) % 2 == 0:
            x, y = round(8.5 + 8.1 * math.cos(a)), round(8.5 + 8.1 * math.sin(a))
            if 0 <= x < S and 0 <= y < S and out[y][x][3] == 0:
                out[y][x] = hx("59e3f2")
    return out

here = os.path.dirname(os.path.abspath(__file__))
outdir = os.path.join(here, "effect-textures")
os.makedirs(outdir, exist_ok=True)
for name, fn in (("boost_gold", coin), ("boost_mf", sparkle), ("boost_xp", orb)):
    for suffix, pix in ((name, fn()), (name + "_g", globalize(fn()))):
        open(os.path.join(outdir, suffix + ".png"), "wb").write(png(pix))
        big = [[pix[y // 16][x // 16] for x in range(S * 16)] for y in range(S * 16)]
        open(os.path.join(outdir, suffix + "@16x.png"), "wb").write(png(big))
        print(suffix, "ok")
