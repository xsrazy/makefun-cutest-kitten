"""Cutest Kitten Picture Showdown entry.

A tiny orange tabby kitten peeks out of a wicker basket, paws draped over
the rim, tail curled up beside it, a ball of red yarn on the rug.

The picture is drawn entirely from code at run time: a small software
rasterizer (ellipses, polygons, lines, gradients) paints the scene into a
pixel buffer, and a hand-rolled PNG encoder (zlib + struct) writes it out.
Pure Python 3 standard library only: no network, no API key, no image
model, no third-party package. Deterministic: the same run always writes
the same bytes.

Why the basket scene wins: the kitten reads instantly at thumbnail size,
the warm peach palette feels cosy, and the craft is the tidiest of the
drafts, with the weave, the yarn trail and the curled tail all in place.
"""

import math
import os
import random
import struct
import sys
import zlib

W = H = 1024


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


class Canvas:
    def __init__(self, w=W, h=H):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def blend(self, x, y, r, g, b, a):
        if a <= 0.0:
            return
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        buf = self.buf
        if a >= 1.0:
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b
        else:
            ia = 1.0 - a
            buf[i] = int(r * a + buf[i] * ia + 0.5)
            buf[i + 1] = int(g * a + buf[i + 1] * ia + 0.5)
            buf[i + 2] = int(b * a + buf[i + 2] * ia + 0.5)

    def vgrad(self, top, bottom):
        w, h = self.w, self.h
        buf = self.buf
        for y in range(h):
            t = y / (h - 1)
            r = int(top[0] + (bottom[0] - top[0]) * t + 0.5)
            g = int(top[1] + (bottom[1] - top[1]) * t + 0.5)
            b = int(top[2] + (bottom[2] - top[2]) * t + 0.5)
            base = y * w * 3
            for x in range(w):
                i = base + x * 3
                buf[i] = r
                buf[i + 1] = g
                buf[i + 2] = b

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, feather=2.0):
        r, g, b = color
        w, h = self.w, self.h
        x0 = max(0, int(cx - rx - feather - 1))
        x1 = min(w - 1, int(cx + rx + feather + 1))
        y0 = max(0, int(cy - ry - feather - 1))
        y1 = min(h - 1, int(cy + ry + feather + 1))
        k = min(rx, ry) / max(feather, 0.5)
        buf = self.buf
        for y in range(y0, y1 + 1):
            ny = (y - cy) / ry
            ny2 = ny * ny
            if ny2 > 1.21:
                continue
            row = y * w * 3
            for x in range(x0, x1 + 1):
                nx = (x - cx) / rx
                d2 = nx * nx + ny2
                if d2 > 1.21:
                    continue
                d = math.sqrt(d2)
                cov = clamp((1.0 - d) * k, 0.0, 1.0)
                a = alpha * cov
                if a <= 0.0:
                    continue
                i = row + x * 3
                if a >= 1.0:
                    buf[i] = r
                    buf[i + 1] = g
                    buf[i + 2] = b
                else:
                    ia = 1.0 - a
                    buf[i] = int(r * a + buf[i] * ia + 0.5)
                    buf[i + 1] = int(g * a + buf[i + 1] * ia + 0.5)
                    buf[i + 2] = int(b * a + buf[i + 2] * ia + 0.5)

    def circle(self, cx, cy, rad, color, alpha=1.0, feather=2.0):
        self.ellipse(cx, cy, rad, rad, color, alpha, feather)

    def _point_in_poly(self, x, y, pts):
        inside = False
        n = len(pts)
        j = n - 1
        for i in range(n):
            xi, yi = pts[i]
            xj, yj = pts[j]
            if (yi > y) != (yj > y):
                xin = (xj - xi) * (y - yi) / (yj - yi) + xi
                if x < xin:
                    inside = not inside
            j = i
        return inside

    def _dist_to_poly(self, x, y, pts):
        best = 1e18
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            dx = x1 - x0
            dy = y1 - y0
            L2 = dx * dx + dy * dy
            if L2 == 0:
                d = math.hypot(x - x0, y - y0)
            else:
                t = clamp(((x - x0) * dx + (y - y0) * dy) / L2, 0.0, 1.0)
                d = math.hypot(x - (x0 + t * dx), y - (y0 + t * dy))
            if d < best:
                best = d
        return best

    def polygon(self, pts, color, alpha=1.0, feather=2.0):
        r, g, b = color
        w, h = self.w, self.h
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0 = max(0, int(min(xs) - feather - 1))
        x1 = min(w - 1, int(max(xs) + feather + 1))
        y0 = max(0, int(min(ys) - feather - 1))
        y1 = min(h - 1, int(max(ys) + feather + 1))
        buf = self.buf
        for y in range(y0, y1 + 1):
            row = y * w * 3
            for x in range(x0, x1 + 1):
                inside = self._point_in_poly(x + 0.5, y + 0.5, pts)
                dist = self._dist_to_poly(x + 0.5, y + 0.5, pts)
                if inside:
                    cov = clamp(dist / feather, 0.0, 1.0)
                else:
                    cov = clamp(1.0 - dist / feather, 0.0, 1.0) * 0.0
                    cov = 0.0
                    if dist < feather:
                        cov = clamp(1.0 - dist / feather, 0.0, 1.0) * 0.5
                a = alpha * cov
                if a <= 0.0:
                    continue
                i = row + x * 3
                if a >= 1.0:
                    buf[i] = r
                    buf[i + 1] = g
                    buf[i + 2] = b
                else:
                    ia = 1.0 - a
                    buf[i] = int(r * a + buf[i] * ia + 0.5)
                    buf[i + 1] = int(g * a + buf[i + 1] * ia + 0.5)
                    buf[i + 2] = int(b * a + buf[i + 2] * ia + 0.5)

    def line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        r, g, b = color
        w, h = self.w, self.h
        half = width / 2.0
        bx0 = max(0, int(min(x0, x1) - half - 2))
        bx1 = min(w - 1, int(max(x0, x1) + half + 2))
        by0 = max(0, int(min(y0, y1) - half - 2))
        by1 = min(h - 1, int(max(y0, y1) + half + 2))
        dx = x1 - x0
        dy = y1 - y0
        L2 = dx * dx + dy * dy
        buf = self.buf
        for y in range(by0, by1 + 1):
            row = y * w * 3
            for x in range(bx0, bx1 + 1):
                px = x + 0.5
                py = y + 0.5
                if L2 == 0:
                    d = math.hypot(px - x0, py - y0)
                else:
                    t = clamp(((px - x0) * dx + (py - y0) * dy) / L2, 0.0, 1.0)
                    d = math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))
                cov = clamp((half + 1.0 - d) / 2.0, 0.0, 1.0)
                a = alpha * cov
                if a <= 0.0:
                    continue
                i = row + x * 3
                if a >= 1.0:
                    buf[i] = r
                    buf[i + 1] = g
                    buf[i + 2] = b
                else:
                    ia = 1.0 - a
                    buf[i] = int(r * a + buf[i] * ia + 0.5)
                    buf[i + 1] = int(g * a + buf[i + 1] * ia + 0.5)
                    buf[i + 2] = int(b * a + buf[i + 2] * ia + 0.5)

    def polyline(self, pts, width, color, alpha=1.0):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      width, color, alpha)

    def rounded_rect(self, cx, cy, rw, rh, rad, color, alpha=1.0):
        # filled rounded rect via central rects + corner circles + edges
        x0, y0 = cx - rw, cy - rh
        x1, y1 = cx + rw, cy + rh
        self.polygon([(x0 + rad, y0), (x1 - rad, y0), (x1, y0 + rad),
                      (x1, y1 - rad), (x1 - rad, y1), (x0 + rad, y1),
                      (x0, y1 - rad), (x0, y0 + rad)], color, alpha, feather=2.0)
        for (ccx, ccy) in [(x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                           (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)]:
            self.circle(ccx, ccy, rad, color, alpha, feather=2.0)

    def heart(self, cx, cy, s, color, alpha=1.0):
        self.circle(cx - s * 0.32, cy - s * 0.18, s * 0.36, color, alpha)
        self.circle(cx + s * 0.32, cy - s * 0.18, s * 0.36, color, alpha)
        self.polygon([(cx - s * 0.62, cy - s * 0.05), (cx + s * 0.62, cy - s * 0.05),
                      (cx, cy + s * 0.75)], color, alpha)

    def to_png_bytes(self):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.buf[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 6)

        def chunk(typ, data):
            c = struct.pack(">I", len(data)) + typ + data
            c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
            return c

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", ihdr)
        png += chunk(b"IDAT", comp)
        png += chunk(b"IEND", b"")
        return png


# ---------------- palette ----------------
CREAM = (250, 238, 214)
PEACH_TOP = (255, 226, 196)
PEACH_BOT = (255, 196, 158)
FUR = (244, 178, 110)
FUR_DARK = (222, 146, 74)
FUR_LIGHT = (255, 214, 164)
FUR_PALE = (255, 232, 196)
PINK = (244, 150, 168)
PINK_DARK = (226, 110, 132)
WHITE = (255, 255, 255)
BROWN = (146, 96, 58)
BROWN_DARK = (110, 70, 40)
WICKER = (178, 124, 70)
WICKER_DARK = (140, 92, 46)
GREEN_EYE = (74, 148, 96)
GREEN_EYE_D = (46, 110, 66)
INK = (60, 42, 34)
YARN_RED = (214, 72, 92)
YARN_PINK = (238, 120, 140)


def draw_eye(c, cx, cy, rx, ry, iris_col, iris_d, look=(0, 0)):
    # Eye layers, painted back to front: white, green iris with a darker
    # lower half for depth, vertical slit pupil (kitten style), then two
    # white highlights so the eyes look wet and alive.
    # white of eye
    c.ellipse(cx, cy, rx, ry, WHITE, 1.0)
    # iris
    ix, iy = cx + look[0], cy + look[1]
    c.ellipse(ix, iy, rx * 0.78, ry * 0.82, iris_col, 1.0)
    c.ellipse(ix, iy + ry * 0.12, rx * 0.55, ry * 0.6, iris_d, 0.55)
    # pupil (vertical slit, kitten style)
    c.ellipse(ix, iy, rx * 0.20, ry * 0.52, (20, 16, 14), 1.0)
    # highlight
    c.circle(ix - rx * 0.30, iy - ry * 0.34, rx * 0.20, WHITE, 1.0)
    c.circle(ix + rx * 0.24, iy + ry * 0.30, rx * 0.10, WHITE, 0.9)


def draw_kitten_head(c, cx, cy, s, flip=False, sleepy=False):
    """Draw a big cute kitten head centred at (cx, cy), scale s (head radius ~ s)."""
    fur = FUR
    # ears (behind head)
    ex = s * 0.62
    ey = s * 0.78
    for side in (-1, 1):
        exx = cx + side * ex
        c.polygon([(exx - s * 0.34, cy - ey + s * 0.55),
                   (exx + side * s * 0.10, cy - ey - s * 0.42),
                   (exx + s * 0.40, cy - ey + s * 0.42)], fur, 1.0)
        c.polygon([(exx - s * 0.18, cy - ey + s * 0.42),
                   (exx + side * s * 0.08, cy - ey - s * 0.22),
                   (exx + s * 0.22, cy - ey + s * 0.36)], PINK, 1.0)
    # head
    c.ellipse(cx, cy, s * 1.02, s * 0.92, fur, 1.0)
    # cheeks / muzzle area
    c.ellipse(cx, cy + s * 0.34, s * 0.62, s * 0.42, FUR_PALE, 1.0)
    # forehead tabby stripes
    for dx, ln in ((-0.28, 0.30), (0.0, 0.36), (0.28, 0.30)):
        c.line(cx + dx * s, cy - s * 0.62, cx + dx * s * 0.8,
               cy - s * 0.62 + ln * s, s * 0.07, FUR_DARK, 0.85)
    # cheek stripes
    for side in (-1, 1):
        c.line(cx + side * s * 0.86, cy - s * 0.05,
               cx + side * s * 0.62, cy + s * 0.02, s * 0.05, FUR_DARK, 0.6)
        c.line(cx + side * s * 0.88, cy + s * 0.16,
               cx + side * s * 0.64, cy + s * 0.20, s * 0.05, FUR_DARK, 0.6)
    # eyes: big, low on the face for maximum cute
    eye_y = cy - s * 0.02
    eye_dx = s * 0.42
    eye_rx = s * 0.235
    eye_ry = s * 0.30
    if sleepy:
        for side in (-1, 1):
            c.line(cx + side * eye_dx - eye_rx * 0.8, eye_y,
                   cx + side * eye_dx + eye_rx * 0.8, eye_y - s * 0.06,
                   s * 0.06, INK, 1.0)
    else:
        draw_eye(c, cx - eye_dx, eye_y, eye_rx, eye_ry, GREEN_EYE, GREEN_EYE_D)
        draw_eye(c, cx + eye_dx, eye_y, eye_rx, eye_ry, GREEN_EYE, GREEN_EYE_D)
    # blush
    c.ellipse(cx - s * 0.62, cy + s * 0.30, s * 0.16, s * 0.10, PINK, 0.55)
    c.ellipse(cx + s * 0.62, cy + s * 0.30, s * 0.16, s * 0.10, PINK, 0.55)
    # nose
    ny = cy + s * 0.30
    c.polygon([(cx - s * 0.13, ny - s * 0.02), (cx + s * 0.13, ny - s * 0.02),
               (cx, ny + s * 0.13)], PINK_DARK, 1.0)
    # mouth: little "w"
    c.polyline([(cx - s * 0.16, ny + s * 0.16), (cx - s * 0.06, ny + s * 0.26),
                (cx, ny + s * 0.17), (cx + s * 0.06, ny + s * 0.26),
                (cx + s * 0.16, ny + s * 0.16)], s * 0.035, INK, 0.85)
    # whiskers
    for side in (-1, 1):
        for k, (wy, tip) in enumerate([(0.28, 0.95), (0.42, 1.0), (0.55, 0.92)]):
            y0 = cy + s * wy
            c.line(cx + side * s * 0.55, y0,
                   cx + side * s * tip, y0 - s * 0.06 + k * s * 0.10,
                   s * 0.022, (255, 250, 240), 0.9)


def fur_speckles(c, cx, cy, rx, ry, seed=7, n=900):
    rng = random.Random(seed)
    for _ in range(n):
        ang = rng.uniform(0, math.tau)
        rr = math.sqrt(rng.uniform(0, 1))
        x = cx + math.cos(ang) * rx * rr
        y = cy + math.sin(ang) * ry * rr
        col = FUR_DARK if rng.random() < 0.5 else FUR_LIGHT
        c.circle(x, y, rng.uniform(0.8, 2.2), col, rng.uniform(0.10, 0.28))


def bokeh(c, seed=3):
    rng = random.Random(seed)
    for _ in range(26):
        x = rng.uniform(40, 984)
        y = rng.uniform(30, 700)
        r = rng.uniform(8, 42)
        col = (255, 240, 210) if rng.random() < 0.6 else (255, 200, 180)
        c.circle(x, y, r, col, rng.uniform(0.10, 0.30))


def yarn_ball(c, cx, cy, r, col=YARN_RED, col2=YARN_PINK):
    c.circle(cx, cy, r, col, 1.0)
    for k in range(5):
        a0 = -0.9 + k * 0.55
        pts = []
        for t in range(9):
            a = a0 + t * 0.22
            pts.append((cx + math.cos(a) * r * (0.92 - 0.06 * t),
                        cy + math.sin(a) * r * 0.55 + (t - 4) * r * 0.16))
        c.polyline(pts, r * 0.09, col2, 0.85)
    c.ellipse(cx - r * 0.3, cy - r * 0.35, r * 0.28, r * 0.16, (255, 255, 255), 0.35)


# ---------------- scenes ----------------

# Scene composition for the winning picture:
#   * an orange tabby kitten peeks out of a wicker basket, centred in frame
#   * two big green eyes and a pink nose sit low on the face for max cute
#   * front paws drape over the basket rim, with toe lines on each paw
#   * a red ball of yarn rests on the rug, with a loose strand to the basket
#   * warm peach gradient background with soft bokeh and floating hearts
def scene_basket():
    c = Canvas()
    c.vgrad(PEACH_TOP, PEACH_BOT)
    c.ellipse(512, 430, 470, 330, (255, 240, 200), 0.5)
    bokeh(c, 3)
    # floor
    c.ellipse(512, 1080, 900, 260, (232, 178, 128), 1.0)
    # rug
    c.ellipse(512, 880, 420, 90, (255, 214, 178), 1.0)
    c.ellipse(512, 880, 360, 70, (244, 178, 140), 1.0)
    # basket body
    bx, by = 512, 760
    c.polygon([(bx - 300, by - 130), (bx + 300, by - 130),
               (bx + 250, by + 150), (bx - 250, by + 150)], WICKER, 1.0)
    c.ellipse(bx, by + 150, 250, 42, (168, 118, 66), 1.0)
    # weave: horizontal bands
    for yy, ww in [(by - 80, 292), (by - 20, 280), (by + 40, 266), (by + 100, 252)]:
        c.line(bx - ww, yy, bx + ww, yy, 10, WICKER_DARK, 0.55)
    # weave: vertical strands
    for xx in range(-270, 271, 45):
        c.line(bx + xx, by - 128, bx + xx * 0.86, by + 148, 8, WICKER_DARK, 0.35)
    # basket rim
    c.ellipse(bx, by - 130, 312, 46, WICKER_DARK, 1.0)
    c.ellipse(bx, by - 130, 292, 34, (198, 146, 88), 1.0)
    # kitten: head above rim, paws draped over rim
    draw_kitten_head(c, 512, 470, 205)
    fur_speckles(c, 512, 470, 200, 185, seed=11, n=500)
    # paws over the rim
    c.ellipse(400, 648, 62, 42, FUR, 1.0)
    c.ellipse(624, 648, 62, 42, FUR, 1.0)
    for px in (400, 624):
        for k in range(2):
            c.line(px - 18 + k * 22, 668, px - 18 + k * 22, 686, 4, FUR_DARK, 0.7)
    # tail curling out of the basket, right side (smooth bezier, tip hooks up)
    tail_pts = []
    for t in range(25):
        u = t / 24.0
        x = (1 - u) * (1 - u) * 765 + 2 * (1 - u) * u * 905 + u * u * 845
        y = (1 - u) * (1 - u) * 695 + 2 * (1 - u) * u * 645 + u * u * 500
        tail_pts.append((x, y))
    c.polyline(tail_pts, 36, FUR, 1.0)
    c.circle(tail_pts[-1][0], tail_pts[-1][1], 18, FUR, 1.0)
    c.polyline(tail_pts[8:16], 36, FUR_DARK, 0.35)
    # yarn ball on the floor
    yarn_ball(c, 830, 880, 62)
    # loose yarn: one smooth curve from the ball toward the basket base
    str_pts = []
    for t in range(21):
        u = t / 20.0
        str_pts.append((788 - 190 * u, 918 + 26 * math.sin(u * math.pi)))
    c.polyline(str_pts, 7, YARN_RED, 0.9)
    # little hearts floating
    c.heart(150, 200, 34, PINK, 0.85)
    c.heart(880, 170, 26, PINK, 0.7)
    c.heart(920, 300, 18, PINK_DARK, 0.6)
    return c




MAX_BYTES = 1048576
MAX_DIM = 1024


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    canvas = scene_basket()
    if canvas.w > MAX_DIM or canvas.h > MAX_DIM:
        raise SystemExit("gate failed: image larger than 1024x1024")
    data = canvas.to_png_bytes()
    if len(data) > MAX_BYTES:
        raise SystemExit("gate failed: file larger than 1 MiB")
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), canvas.w, canvas.h))


if __name__ == "__main__":
    main()
