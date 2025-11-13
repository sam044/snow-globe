# ASCII Snow Globe
# @sam044 on github

import sys
import time
from pathlib import Path

import numpy as np
import pygame

MESSAGE = "L E T   I T   S N O W"
MSG_CELLS = 1.45                                # how many cells each letter of it takes

TAU = np.pi * 2
SPIN = 0.22                                     # turntable speed (rad/s)

# timeline (s)
T_BASE = (0.2, 1.6)                             # the stand is turned, from the bottom up
T_GLASS = (1.2, 3.0)                            # the glass is drawn round, from the bottom to the top
T_FILL = (2.6, 3.4)                             # snow pours into the bottom of the globe...
T_GROUND = (3.2, 4.0)                           # ...and levels off
T_FLOOR = (3.7, 4.2)
T_LOGS = (4.0, 7.6)
T_ROOF = (7.4, 8.4)
T_CHIMNEY = (8.0, 8.8)
T_PINES = (8.2, 10.0)
T_SNOWMAN = (9.6, 10.4)
T_LIGHTS = 10.8
T_SMOKE = 11.2
T_BULBS = (11.0, 12.3)                          # fairy lights along the eaves pop on one by one
T_SHAKE = 12.6                                  # the first shake; then one every SHAKE_EVERY
ROOF_SNOW_EARLY = 2.0                           # the snow on the roof and chimney comes this much sooner (s)
SHAKE_EVERY = 16.0
T_UNTURN = (14.4, 18.0)                         # it turns round at 14.4 and is back square on at 18.0
TURN_ROUND = 0.6                                # how long the turn-round takes (s)
T_RESUME = 20.5                                 # then it turns on again
T_MSG = 14.6
FLASH = 0.6                                     # how long a new thing glows white (s)

C = lambda ch: ord(ch) - 32                     # character -> glyph index

SNOW, FLOOR, LOG, ROOF, FRAME, RSNOW, STONE, PINE, PSNOW, BASE, BRASS, MAN, CLOTH, MARK = range(14)
POOLS = [["1il!;:", "rtfjcvxz=+", "aeoun0{}[]<>", "08B$#&%Q"],     # letters, for the solid things
         [".", ".:", ":::.", "::*:"],                               # snow
         [":;^", "^v*x", "x%*&v", "%&#W"],                           # needles
         [":", "=+", "%&", "@#"],                                    # brass
         ["-", "-~", "~~=", "~=~"],                                  # snow lying soft on the roof
         [".o", "oc", "oO", "O@"]]                                   # the snowman: round letters for snowballs
FILL = np.array([[[C(p[lv][j % len(p[lv])]) for j in range(12)] for lv in range(4)] for p in POOLS])
POOL = np.array([1, 0, 0, 0, 0, 4, 0, 2, 1, 0, 3, 5, 0, 0])
OUTLINED = np.array([1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 0], bool)
HARD = np.isin(np.arange(14), (LOG, ROOF, FRAME, RSNOW, STONE, BASE, BRASS, MAN, CLOTH))
FLASHY = np.isin(np.arange(14), (FLOOR, LOG, ROOF, FRAME, STONE, BASE, BRASS, MAN, CLOTH, MARK))
# how each part takes the light: ambient, diffuse, shine, shine power, and window light
AMB = np.array([0.45, 0.35, 0.30, 0.30, 0.35, 0.65, 0.30, 0.40, 0.55, 0.22, 0.25, 0.55, 0.30, 1.00])
DIF = np.array([0.75, 0.70, 0.85, 0.85, 0.80, 0.55, 0.80, 0.80, 0.50, 0.70, 0.75, 0.75, 0.80, 0.00])
SPK = np.array([0.25, 0.00, 0.00, 0.00, 0.00, 0.25, 0.00, 0.00, 0.20, 0.90, 1.20, 0.20, 0.00, 0.00])
POW = np.array([8, 1, 8, 8, 1, 8, 1, 1, 8, 24, 16, 8, 8, 1])     # 8, 16 or 24 only
WARMS = np.array([1.0, 0.0, 0.45, 0.30, 0.60, 1.0, 0.40, 0.70, 1.0, 0.0, 0.0, 1.0, 0.60, 0.0])
SLOPE = np.array([C(c) for c in "-/|\\-"])

PANE, MUNTIN, LANTERN, CARROT, TWIG, GLINT, BULB, FOOT = range(1, 9)  # points that change on their own

WHITE = np.array([1.00, 0.98, 0.95])
SNOW_INK = np.array([0.80, 0.88, 1.00])
WARM = np.array([1.00, 0.68, 0.30])
GOLD = np.array([1.00, 0.78, 0.32])
GLASS = np.array([0.62, 0.84, 1.00])
NIGHT_PANE = np.array([0.22, 0.30, 0.52])
WOOD = np.array([0.60, 0.37, 0.19])
RED = np.array([0.95, 0.13, 0.13])
GREEN = np.array([0.20, 0.75, 0.35])
BULB_INK = np.array([[1.00, 0.84, 0.45], [0.95, 0.20, 0.18], [0.25, 0.85, 0.40], [0.30, 0.55, 1.00], [1.00, 0.64, 0.08]])


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def fib_sphere(n):
    i = np.arange(n) + 0.5
    y = 1 - 2 * i / n
    r = np.sqrt(1 - y * y)
    th = np.pi * (3 - np.sqrt(5)) * i
    return np.stack([r * np.cos(th), y, r * np.sin(th)], 1)


def slope_char(dx, dy):
    # screen direction (y up) -> the ASCII stroke that looks most like it
    ang = np.degrees(np.arctan2(dy, dx)) % 180
    return SLOPE[np.digitize(ang, [25, 72, 108, 155])]


def outline_letter(gx, gy):
    ax, ay = np.abs(gx), np.abs(gy)
    c = np.where(ax > 2 * ay, C("|"), np.where(ay > 2 * ax, np.where(gy > 0, C("_"), C("-")),
                 np.where(gx * gy > 0, C("/"), C("\\"))))
    return np.where(ax + ay == 0, C("+"), c)


class Parts:
    def __init__(self):
        self.cols = []

    def add(self, p, n, rgb, part, appear, centre=None, base=1.0, glyph=-1, group=-1, tag=0, pop=False, spark=False):
        p = np.asarray(p, float).reshape(-1, 3)
        m = len(p)
        if m == 0:
            return
        f = lambda v, w=None: np.broadcast_to(np.asarray(v, float), (m, w) if w else (m,)).copy()
        i = lambda v: np.broadcast_to(np.asarray(v, int), (m,)).copy()
        cen = p if centre is None else np.broadcast_to(np.asarray(centre, float), (m, 3))
        self.cols.append((cen.copy(), p - cen, unit(f(n, 3)), f(rgb, 3), i(part), f(appear), f(base), i(glyph),
                          i(group), i(tag), np.broadcast_to(np.asarray(pop, bool), (m,)).copy(),
                          np.broadcast_to(np.asarray(spark, bool), (m,)).copy()))

    def build(self):
        return [np.concatenate(c) for c in zip(*self.cols)]


# the globe: glass of radius 1 round the origin, snow up to FLOOR_Y, sitting in a turned stand

R_GLASS, R_IN = 1.0, 0.985                      # the glass, and the snow packed against it inside
FLOOR_Y = -0.42
RHO = np.sqrt(R_IN ** 2 - FLOOR_Y ** 2)         # how far the snow reaches across
BASE_Y = -1.32                                  # the bottom of the stand
PIVOT = np.array([0.0, BASE_Y, 0.0])            # it rocks about here when shaken

# the cabin: walls of logs round a floor, half its length and depth measured to the log centres
HALF_W, HALF_D = 0.50, 0.34
LOG_R, STEP, LAYERS = 0.036, 0.066, 7
SIDE_FULL = 6                                   # side walls: full logs up to here, then the gables
CABIN_Z = -0.10                                 # the cabin stands back a little, leaving room in front
EXT = 0.075                                     # how far the log ends stick out past the corners
RIDGE_Y, EAVE_Y, EAVE_Z = 0.31, -0.01, HALF_D + 0.10
DROP = RIDGE_Y - EAVE_Y
ROOF_X, THICK = HALF_W + EXT + 0.04, 0.025
CHIM_X, CHIM_Z, CHIM_H = 0.25, -0.14, 0.058    # the chimney: where it is, half its width
CHIM_TOP = RIDGE_Y + 0.17

WIN_Y = (FLOOR_Y + 0.15, FLOOR_Y + 0.31)
OPENINGS = [("front", -0.09, 0.09, FLOOR_Y - 0.05, FLOOR_Y + 0.33, "door"),
            ("front", 0.22, 0.38, *WIN_Y, "window"), ("front", -0.38, -0.22, *WIN_Y, "window"),
            ("right", -0.08, 0.08, *WIN_Y, "window"), ("back", 0.18, 0.34, *WIN_Y, "window"),
            ("back", -0.34, -0.18, *WIN_Y, "window"), ("left", -0.08, 0.08, *WIN_Y, "window")]
UP = np.array([0.0, 1.0, 0.0])
WALLS = {  # centre, along the wall, out of it, half its length
    "front": (np.array([0, 0, HALF_D]), np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), HALF_W),
    "right": (np.array([HALF_W, 0, 0]), np.array([0, 0, -1.0]), np.array([1.0, 0, 0]), HALF_D),
    "back": (np.array([0, 0, -HALF_D]), np.array([-1.0, 0, 0]), np.array([0, 0, -1.0]), HALF_W),
    "left": (np.array([-HALF_W, 0, 0]), np.array([0, 0, 1.0]), np.array([-1.0, 0, 0]), HALF_D),
}
SNOWMAN_AT = np.array([-0.42, FLOOR_Y, 0.64])          # out in front of the corner, clear of the wall
FOOT_WAY = np.array([(0.03, 0.33), (0.08, 0.66), (-0.16, 0.78), (-0.30, 0.67)])   # door to snowman (x, z)
FACE = unit([0.35, 0.0, 1.0])                   # which way the snowman looks
PINES = [(0.74, 0.04, 0.50), (-0.74, -0.10, 0.44)]


def on_wall(w, a, y, out):
    c, along, o, _ = WALLS[w]
    a, y, out = np.broadcast_arrays(np.asarray(a, float), np.asarray(y, float), np.asarray(out, float))
    return c + a[..., None] * along + y[..., None] * UP + out[..., None] * o


def layer_y(w, k):
    return FLOOR_Y + 0.6 * LOG_R + (k + 0.5 * (w in ("right", "left"))) * STEP


def roof_y(z):
    return RIDGE_Y - DROP * np.abs(z) / EAVE_Z


def grid(a0, a1, b0, b1, step_a, step_b, rng, jitter=0.5):
    a, b = np.meshgrid(np.arange(a0, a1, step_a), np.arange(b0, b1, step_b), indexing="ij")
    a = a.ravel() + (rng.random(a.size) - 0.5) * step_a * jitter
    b = b.ravel() + (rng.random(b.size) - 0.5) * step_b * jitter
    return a, b


def build():
    rng = np.random.default_rng(7)
    q = Parts()

    # stand: a turned wooden base with a brass band, rising from the bottom up
    prof = np.array([(0.556, -0.828), (0.600, -0.842), (0.606, -0.900), (0.578, -0.935), (0.590, -0.958),
                     (0.628, -0.972), (0.632, -1.018), (0.664, -1.040), (0.735, -1.170), (0.768, -1.268),
                     (0.772, BASE_Y)])
    seg = np.hypot(*np.diff(prof, axis=0).T)
    s = np.linspace(0, seg.sum(), 900)
    at = np.concatenate([[0], np.cumsum(seg)])
    r, y = np.interp(s, at, prof[:, 0]), np.interp(s, at, prof[:, 1])
    dr, dy = np.gradient(r), np.gradient(y)
    w = r * np.hypot(dr, dy)
    pick = np.searchsorted(np.cumsum(w) / w.sum(), rng.random(10000))
    pick = np.clip(pick, 0, len(s) - 1)
    phi = rng.random(len(pick)) * TAU
    rr, yy = r[pick], y[pick]
    nr, ny = unit(np.stack([-dy[pick], dr[pick]], 1)).T
    p = np.stack([np.cos(phi) * rr, yy, np.sin(phi) * rr], 1)
    n = np.stack([np.cos(phi) * nr, ny, np.sin(phi) * nr], 1)
    band = (yy < -0.970) & (yy > -1.020)
    grain = 0.85 + 0.15 * np.sin(yy * 260 + 2 * np.sin(phi * 3))
    app = T_BASE[0] + (T_BASE[1] - T_BASE[0]) * (yy - BASE_Y) / (prof[0, 1] - BASE_Y)
    q.add(p[~band], n[~band], np.array([0.42, 0.22, 0.11]) * grain[~band, None], BASE, app[~band], spark=True)
    q.add(p[band], n[band], GOLD, BRASS, app[band], spark=True)

    # snow inside: it pours into the bottom of the globe, packed against the glass...
    sp = fib_sphere(36000) * R_IN
    sp = sp[(sp[:, 1] < FLOOR_Y + 0.004) & (sp[:, 1] > -0.95)]
    strata = 0.88 + 0.12 * np.sin(sp[:, 1] * 80)
    q.add(sp, sp, SNOW_INK * np.array([0.88, 0.92, 1.0]), SNOW,
          T_FILL[0] + (T_FILL[1] - T_FILL[0]) * (sp[:, 1] + 0.95) / (FLOOR_Y + 0.95), base=1.1 * strata)

    # ...and levels off, from the glass in towards the middle, in soft drifts
    x, z = grid(-RHO, RHO, -RHO, RHO, 0.012, 0.028, rng)
    rho = np.hypot(x, z)
    keep = (rho < RHO - 0.004) & ~((np.abs(x) < HALF_W) & (np.abs(z - CABIN_Z) < HALF_D))
    x, z, rho = x[keep], z[keep], rho[keep]
    hgt = lambda x, z: 0.010 * np.sin(5 * x + 1.3) * np.cos(4 * z - 0.5) + 0.006 * np.sin(11 * x + 7 * z) \
        + 0.02 * smooth((np.hypot(x, z) - 0.72) / 0.18)
    e = 1e-3
    n = unit(np.stack([-(hgt(x + e, z) - hgt(x - e, z)) / (2 * e), np.ones_like(x),
                       -(hgt(x, z + e) - hgt(x, z - e)) / (2 * e)], 1))
    p = np.stack([x, FLOOR_Y + hgt(x, z), z], 1)
    glint = np.where(rng.random(len(x)) < 0.025, GLINT, 0)
    q.add(p, n, SNOW_INK, SNOW, T_GROUND[0] + (T_GROUND[1] - T_GROUND[0]) * (1 - rho / RHO) + 0.08 * rng.random(len(x)),
          tag=glint)

    # footprints: someone walks out of the door to where the snowman will stand, one step at a
    # time, just before he pops up; the snow after the shake fills them in again
    s = np.linspace(0, 1, 400)[:, None]
    way = ((1 - s) ** 3 * FOOT_WAY[0] + 3 * (1 - s) ** 2 * s * FOOT_WAY[1] + 3 * (1 - s) * s ** 2 * FOOT_WAY[2]
           + s ** 3 * FOOT_WAY[3])
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
    steps = np.arange(0.02, run[-1], 0.064)
    for i, d in enumerate(steps):
        at = np.array([np.interp(d, run, way[:, 0]), np.interp(d, run, way[:, 1])])
        ahead = unit(np.array([np.interp(d + 0.01, run, way[:, 0]), np.interp(d + 0.01, run, way[:, 1])]) - at)
        foot = at + (0.017 if i % 2 else -0.017) * np.array([-ahead[1], ahead[0]])
        th = rng.random(12) * TAU
        rr = np.sqrt(rng.random(12))
        px = foot[0] + ahead[0] * 0.010 * rr * np.cos(th) - ahead[1] * 0.005 * rr * np.sin(th)
        pz = foot[1] + ahead[1] * 0.010 * rr * np.cos(th) + ahead[0] * 0.005 * rr * np.sin(th)
        q.add(np.stack([px, FLOOR_Y + hgt(px, pz) + 0.004, pz], 1), UP, SNOW_INK, SNOW,
              T_SNOWMAN[0] - 1.1 + 1.0 * i / len(steps), glyph=C("o"), group=i, tag=FOOT)

    cabin = len(q.cols)                         # the cabin is built about its own middle, then moved back

    # floor: boards inside the cabin, laid from one end to the other
    x, z = grid(-HALF_W, HALF_W, -HALF_D, HALF_D, 0.012, 0.018, rng)
    boards = 0.78 + 0.22 * (((z + HALF_D) / 0.058) % 1 > 0.15)
    q.add(np.stack([x, np.full_like(x, FLOOR_Y + 0.008), z], 1), UP, np.array([0.70, 0.50, 0.32]) * boards[:, None],
          FLOOR, T_FLOOR[0] + (T_FLOOR[1] - T_FLOOR[0]) * (x + HALF_W) / (2 * HALF_W), spark=True)

    # logs: layer by layer, round the four walls, each growing from one end to the other;
    # front and back sit half a log lower than the sides, so they cross at the corners
    logs = []
    for k in range(LAYERS + 4):
        for w in ("front", "right", "back", "left"):
            side = w in ("right", "left")
            if not side and k < LAYERS:
                logs.append((w, k, False))
            elif side and k < SIDE_FULL:
                logs.append((w, k, False))
            elif side and (RIDGE_Y - layer_y(w, k) - LOG_R) / DROP * EAVE_Z > 0.07:
                logs.append((w, k, True))                       # the gables, shorter as they rise
    GROW = 0.42
    starts = T_LOGS[0] + np.arange(len(logs)) * (T_LOGS[1] - T_LOGS[0] - GROW) / (len(logs) - 1)
    layer_time = {}
    for i, ((w, k, gable), t0) in enumerate(zip(logs, starts)):
        c, along, out, half = WALLS[w]
        y0 = layer_y(w, k)
        hl = (RIDGE_Y - y0 - LOG_R) / DROP * EAVE_Z - 0.01 if gable else half + EXT
        layer_time.setdefault(k, t0)
        m = int(4000 * 2 * hl * TAU * LOG_R)
        a = (rng.random(m) * 2 - 1) * hl
        ph = rng.random(m) * TAU
        side = np.cos(ph)[:, None] * out + np.sin(ph)[:, None] * UP
        p = c + a[:, None] * along + y0 * UP + LOG_R * side
        cut = np.zeros(m, bool)
        for ow, a0, a1, b0, b1, _ in OPENINGS:
            if ow == w:
                cut |= (a > a0) & (a < a1) & (p[:, 1] > b0) & (p[:, 1] < b1)
        bark = 0.80 + 0.20 * np.sin(a * 70 + 3 * ph + i) ** 2
        ink = WOOD * (0.86 + 0.22 * rng.random())
        dirn = 1 if i % 2 == 0 else -1
        app = t0 + GROW * (dirn * a + hl) / (2 * hl)
        q.add(p[~cut], side[~cut], ink, LOG, app[~cut], base=bark[~cut], glyph=C("="), spark=True)
        if not gable:                           # the cut ends, with their rings
            for end in (-1, 1):
                rr, th = LOG_R * np.sqrt(rng.random(50)), rng.random(50) * TAU
                disc = c + end * hl * along + y0 * UP + rr[:, None] * (np.cos(th)[:, None] * out + np.sin(th)[:, None] * UP)
                q.add(disc, end * along, np.array([0.88, 0.70, 0.46]), MARK, t0 + GROW * (dirn * end + 1) / 2,
                      base=0.95, glyph=C("@"))

    # windows and the door: panes set into the logs, with a frame round each
    def wall_done(y):
        k = int(np.ceil((y - FLOOR_Y) / STEP))
        return layer_time.get(min(k, LAYERS - 1), T_LOGS[1]) + 0.3

    lights, bulbs = [], []
    for j, (w, a0, a1, b0, b1, kind) in enumerate(OPENINGS):
        b0c = max(b0, FLOOR_Y + 0.004)
        a, y = grid(a0, a1, b0c, b1, 0.007, 0.010, rng, 0.3)
        t0 = wall_done(b1)
        out = WALLS[w][2]
        mid = on_wall(w, (a0 + a1) / 2, (b0c + b1) / 2, 0.0)   # each thing pops out from its middle
        if kind == "window":
            ac, yc = (a0 + a1) / 2, (b0 + b1) / 2
            mu, mv = np.abs(a - ac) < 0.011, np.abs(y - yc) < 0.011
            glyph = np.where(mu & mv, C("+"), np.where(mu, C("|"), np.where(mv, C("-"), C("#"))))
            q.add(on_wall(w, a, y, -0.002), out, NIGHT_PANE, MARK, t0, centre=mid, glyph=glyph, group=j,
                  tag=np.where(glyph == C("#"), PANE, MUNTIN), pop=True)
            lights.append(on_wall(w, ac, yc - 0.06, 0.14))
        else:
            q.add(on_wall(w, a, y, -0.002), out, np.array([0.50, 0.30, 0.15]), MARK, t0, centre=mid, base=0.85,
                  glyph=C("|"), pop=True)
            q.add(on_wall(w, [0.046, 0.046], [FLOOR_Y + 0.13] * 2, [0.004, 0.006]), out, GOLD, MARK, t0 + 0.5,
                  centre=mid, glyph=C("o"), pop=True)
            th = rng.random(260) * TAU                          # a wreath on the door, with berries
            ring = 0.030 + 0.010 * (rng.random(260) - 0.5)
            wreath = on_wall(w, 0, FLOOR_Y + 0.205, 0.01)
            q.add(on_wall(w, np.cos(th) * ring, FLOOR_Y + 0.205 + np.sin(th) * ring * 0.9, 0.010), out,
                  np.array([0.16, 0.55, 0.22]), PINE, t0 + 0.6, pop=True, centre=wreath)
            q.add(on_wall(w, [-0.012, 0.0, 0.012], [FLOOR_Y + 0.178] * 3, [0.016] * 3), out,
                  np.array([1.0, 0.16, 0.14]), MARK, t0 + 0.8, centre=wreath, glyph=C("o"), pop=True)
            lantern = on_wall(w, 0.118, FLOOR_Y + 0.235, LOG_R + 0.028)
            q.add(lantern + fib_sphere(24) * 0.014, fib_sphere(24), np.array([0.35, 0.33, 0.30]), MARK, t0 + 0.7,
                  centre=lantern, glyph=C("@"), tag=LANTERN, pop=True)
            lights.append(lantern)
        fw = 0.016                                              # the frame
        a, y = grid(a0 - fw, a1 + fw, b0c, b1 + fw, 0.004, 0.006, rng, 0.3)
        ring = (a < a0) | (a > a1) | (y > b1) | ((y < b0) & (kind == "window"))
        a2, y2 = grid(a0 - fw, a1 + fw, b0 - fw, b0, 0.004, 0.006, rng, 0.3)
        if kind == "window":
            a, y, ring = np.concatenate([a, a2]), np.concatenate([y, y2]), np.concatenate([ring, np.ones(len(a2), bool)])
        a, y = a[ring], y[ring]
        glyph = np.where((a < a0) | (a > a1), C("|"), np.where(y > b1, C("-"), C("=")))
        q.add(on_wall(w, a, y, LOG_R + 0.004), out, np.array([0.80, 0.62, 0.40]), FRAME, t0 + 0.15, centre=mid,
              glyph=glyph, pop=True)

    # roof: two slopes of boards, laid from the eaves up to the ridge
    for side in (1, -1):
        nrm = unit([0, EAVE_Z, side * DROP])
        down = unit([0, -DROP, side * EAVE_Z])
        u, v = grid(-ROOF_X, ROOF_X, 0, 1, 0.012, 0.022, rng)
        p = np.stack([u, roof_y(v * EAVE_Z) + THICK, side * v * EAVE_Z], 1)
        board = 0.80 + 0.20 * (((u + ROOF_X) / 0.05) % 1 > 0.14)
        app = T_ROOF[0] + 0.85 * (T_ROOF[1] - T_ROOF[0]) * (1 - v)
        q.add(p, nrm, np.array([0.70, 0.26, 0.18]) * board[:, None], ROOF, app, glyph=C("^"), spark=True)
        u, d = grid(-ROOF_X, ROOF_X, 0, THICK, 0.005, 0.006, rng, 0.3)  # the board along the eaves
        q.add(np.stack([u, EAVE_Y + d, np.full_like(u, side * EAVE_Z)], 1), down, np.array([0.70, 0.50, 0.30]),
              ROOF, T_ROOF[1] - 0.1)
        for end in (-1, 1):                                     # and up the gable ends
            v, d = grid(0, 1, 0, THICK, 0.010, 0.006, rng, 0.3)
            q.add(np.stack([np.full_like(v, end * ROOF_X), roof_y(v * EAVE_Z) + d, side * v * EAVE_Z], 1),
                  [end, 0, 0], np.array([0.70, 0.50, 0.30]), ROOF, T_ROOF[0] + (T_ROOF[1] - T_ROOF[0]) * (1 - v))

        # snow on the roof: it lands just before the first shake, a patch at a time
        u, v = grid(-ROOF_X - 0.008, ROOF_X + 0.008, 0, 1.0, 0.012, 0.020, rng)
        clear = (np.abs(u - CHIM_X) < CHIM_H + 0.006) & (np.abs(side * v * EAVE_Z - CHIM_Z) < CHIM_H + 0.006)
        u, v = u[~clear], v[~clear]
        depth = (0.020 + 0.008 * np.sin(u * 31 + side) * np.sin(v * 9)) * smooth((ROOF_X + 0.01 - np.abs(u)) / 0.03)
        p = np.stack([u, roof_y(v * EAVE_Z) + THICK, side * v * EAVE_Z], 1) + nrm * depth[:, None]
        patch = 0.5 + 0.5 * np.sin(u * 17 + v * 5 * side) * np.sin(v * 11 - u * 7)
        app = T_SHAKE + 1.5 - ROOF_SNOW_EARLY + 7.0 * (0.55 * rng.random(len(u)) + 0.45 * patch)
        q.add(p, nrm, SNOW_INK, RSNOW, app)
        u, ps = grid(-ROOF_X, ROOF_X, 0, np.pi * 0.6, 0.012, 0.3, rng, 0.3)   # its rounded lip over the eaves
        lip = np.array([0, EAVE_Y + THICK, side * EAVE_Z]) + nrm * 0.012
        n2 = np.cos(ps)[:, None] * nrm + np.sin(ps)[:, None] * down
        q.add(lip + np.stack([u, 0 * u, 0 * u], 1) + 0.014 * n2, n2, SNOW_INK, RSNOW,
              T_SHAKE + 3 - ROOF_SNOW_EARLY + 6 * rng.random(len(u)))

        # icicles hanging from the eaves, the last thing the snow leaves
        for x0 in np.arange(-ROOF_X + 0.03, ROOF_X - 0.02, 0.05) + 0.015 * rng.random():
            length = 0.025 + 0.05 * rng.random()
            dd = np.linspace(0, length, 8)
            t0 = T_SHAKE + 6.0 + 3.0 * rng.random()
            q.add(np.stack([np.full(8, x0), EAVE_Y - 0.006 - dd, np.full(8, side * (EAVE_Z - 0.004))], 1),
                  [0, 0, side], np.array([0.72, 0.90, 1.0]), MARK, t0 + 0.5 * dd / length, base=0.95, glyph=C("|"))

        # fairy lights strung along the eaves in swags, each popping on by itself, then twinkling
        xs = np.arange(-ROOF_X + 0.02, ROOF_X - 0.01, 0.048)
        for x0 in xs:
            c = np.array([x0, EAVE_Y - 0.012 - 0.024 * abs(np.sin(np.pi * (x0 + ROOF_X) / 0.192)), side * (EAVE_Z + 0.010)])
            bulb = fib_sphere(12)
            q.add(c + bulb * 0.011, bulb, BULB_INK[rng.integers(len(BULB_INK))], MARK,
                  T_BULBS[0] + rng.random() * (T_BULBS[1] - T_BULBS[0]), centre=c, glyph=C("o"), group=len(bulbs),
                  tag=BULB, pop=True)
            bulbs.append(c)

    # chimney: stones laid course by course, a dark mouth, snow on its rim
    bottom = roof_y(abs(CHIM_Z) + CHIM_H) + THICK - 0.02
    for nx, nz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a, y = grid(-CHIM_H, CHIM_H, bottom, CHIM_TOP, 0.006, 0.008, rng, 0.3)
        course = ((y - bottom) / 0.032).astype(int)
        stone = np.floor(a / 0.040 + 0.5 * (course % 2)).astype(int)
        joint = (((y - bottom) / 0.032) % 1 < 0.18) | (((a / 0.040 + 0.5 * (course % 2)) % 1) < 0.12)
        shade = np.where(joint, 0.70, 0.80 + 0.25 * ((stone * 7 + course * 13) % 5) / 4)
        bed = ((y - bottom) / 0.032) % 1 < 0.18
        glyph = np.where(bed, C("_"), np.where(joint, C("|"), C("#")))
        p = np.stack([CHIM_X + nx * CHIM_H + nz * a, y, CHIM_Z + nz * CHIM_H - nx * a], 1)
        q.add(p, [nx, 0, nz], np.array([0.64, 0.60, 0.57]), STONE,
              T_CHIMNEY[0] + (T_CHIMNEY[1] - T_CHIMNEY[0]) * (y - bottom) / (CHIM_TOP - bottom), base=shade, glyph=glyph,
              spark=True)
    x, z = grid(-CHIM_H, CHIM_H, -CHIM_H, CHIM_H, 0.004, 0.004, rng, 0.3)
    hole = (np.abs(x) < CHIM_H - 0.014) & (np.abs(z) < CHIM_H - 0.014)
    top = np.stack([CHIM_X + x, np.full_like(x, CHIM_TOP), CHIM_Z + z], 1)
    q.add(top[hole] - [0, 0.01, 0], UP, np.array([0.12, 0.10, 0.10]), STONE, T_CHIMNEY[1], base=0.4)
    q.add(top[~hole] + [0, 0.006, 0], UP, SNOW_INK, RSNOW, T_SHAKE + 2 - ROOF_SNOW_EARLY + 5 * rng.random((~hole).sum()))

    for c in q.cols[cabin:]:
        c[0][:, 2] += CABIN_Z
    lights = [p + [0, 0, CABIN_Z] for p in lights]

    # pines: whorls of drooping branches, as on the Christmas tree, only small
    for k, (cx, cz, h) in enumerate(PINES):
        t0 = T_PINES[0] + k * 0.25
        pine(q, rng, cx, cz, h, t0, t0 + 0.8)

    # snowman: three balls that pop up one on another, then his face, scarf, hat and arms
    r0, r1, r2 = 0.100, 0.074, 0.054
    c0 = SNOWMAN_AT + [0, 0.090, 0]
    c1 = c0 + [0, r0 * 0.75 + r1 * 0.85, 0]
    c2 = c1 + [0, r1 * 0.80 + r2 * 0.85, 0]
    for j, (c, r) in enumerate(((c0, r0), (c1, r1), (c2, r2))):
        sph = fib_sphere(int(12000 * r * r * 4 * np.pi))
        q.add(c + sph * r, sph, np.array([0.92, 0.95, 1.0]), MAN, T_SNOWMAN[0] + 0.2 * j, centre=c, pop=True)
    t1 = T_SNOWMAN[0] + 0.6
    side = unit(np.cross(UP, FACE))
    for sgn in (-1, 1):
        q.add(c2 + r2 * unit(FACE + 0.38 * sgn * side + 0.30 * UP), FACE, np.array([0.22, 0.22, 0.26]), MARK, t1,
              centre=c2, glyph=C("o"), pop=True)
    nose = c2 + FACE * r2 * np.linspace(0.95, 1.9, 6)[:, None]
    q.add(nose, FACE, np.array([1.0, 0.50, 0.12]), MARK, t1 + 0.15, centre=c2, glyph=C(">"), tag=CARROT, pop=True)
    for hgt_ in (0.25, -0.15):
        q.add(c1 + r1 * unit(FACE + hgt_ * UP), FACE, np.array([0.22, 0.22, 0.26]), MARK, t1, centre=c1, glyph=C("o"),
              pop=True)
    th = rng.random(500) * TAU
    tube = rng.random(500) * TAU
    neck = c1 + [0, r1 * 0.78, 0]
    rad = np.stack([np.cos(th), 0 * th, np.sin(th)], 1)
    nrm = np.cos(tube)[:, None] * rad + np.sin(tube)[:, None] * UP
    q.add(neck + rad * 0.052 + nrm * 0.013, nrm, np.array([0.90, 0.14, 0.14]), CLOTH, t1, centre=neck, pop=True)
    crown = c2 + [0, r2 * 0.80, 0]
    th, hh = rng.random(700) * TAU, rng.random(700) * 0.062
    rad = np.stack([np.cos(th), 0 * th, np.sin(th)], 1)
    band = (hh > 0.010) & (hh < 0.020)
    q.add(crown + rad * 0.038 + hh[:, None] * UP, rad, np.where(band[:, None], [0.9, 0.14, 0.14], [0.13, 0.13, 0.16]),
          CLOTH, t1 + 0.1, centre=crown, pop=True)
    rr = np.sqrt(rng.random(500))
    th = rng.random(500) * TAU
    lid = np.stack([np.cos(th) * rr, 0 * th, np.sin(th) * rr], 1)
    q.add(crown + lid * 0.064, UP, [0.13, 0.13, 0.16], CLOTH, t1 + 0.1, centre=crown, pop=True)
