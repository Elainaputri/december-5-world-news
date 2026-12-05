"""Render a small newspaper-style atlas for the news reported on 5 Dec 2026."""

import os
import struct
import zlib


WIDTH, HEIGHT = 960, 1024
INK = (18, 33, 50)
PAPER = (242, 237, 222)
RED = (218, 79, 61)
GOLD = (231, 177, 77)
MINT = (105, 194, 174)
PALE = (220, 231, 222)

# Compact 5-by-7 capitals keep the artwork self-contained and legible.
FONT = {
    "A": (14, 17, 17, 31, 17, 17, 17), "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14), "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31), "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15), "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14), "J": (7, 2, 2, 2, 18, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17), "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17), "N": (17, 25, 25, 21, 19, 19, 17),
    "O": (14, 17, 17, 17, 17, 17, 14), "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13), "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30), "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14), "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 21, 10), "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4), "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14), "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 2, 4, 8, 31), "3": (30, 1, 1, 14, 1, 1, 30),
    "4": (2, 6, 10, 18, 31, 2, 2), "5": (31, 16, 16, 30, 1, 1, 30),
    "6": (14, 16, 16, 30, 17, 17, 14), "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14), "9": (14, 17, 17, 15, 1, 1, 14),
    "-": (0, 0, 0, 31, 0, 0, 0), ".": (0, 0, 0, 0, 0, 12, 12),
    "/": (1, 2, 2, 4, 8, 8, 16), ":": (0, 12, 12, 0, 12, 12, 0),
    "'": (12, 12, 8, 0, 0, 0, 0), "!": (4, 4, 4, 4, 4, 0, 4),
    "+": (0, 4, 4, 31, 4, 4, 0), "?": (14, 17, 1, 2, 4, 0, 4),
    " ": (0, 0, 0, 0, 0, 0, 0),
}


class Canvas:
    def __init__(self, width, height, color):
        self.width = width
        self.height = height
        self.pixels = bytearray(color * (width * height))

    def pixel(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            at = (y * self.width + x) * 3
            self.pixels[at:at + 3] = bytes(color)

    def rect(self, x, y, w, h, color, filled=True):
        left, top = max(0, x), max(0, y)
        right, bottom = min(self.width, x + w), min(self.height, y + h)
        if left >= right or top >= bottom:
            return
        if filled:
            row = bytes(color) * (right - left)
            for yy in range(top, bottom):
                start = (yy * self.width + left) * 3
                self.pixels[start:start + len(row)] = row
        else:
            self.line(left, top, right - 1, top, color)
            self.line(left, bottom - 1, right - 1, bottom - 1, color)
            self.line(left, top, left, bottom - 1, color)
            self.line(right - 1, top, right - 1, bottom - 1, color)

    def line(self, x0, y0, x1, y1, color, thickness=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            radius = thickness // 2
            self.rect(x0 - radius, y0 - radius, thickness, thickness, color)
            if x0 == x1 and y0 == y1:
                break
            twice = 2 * err
            if twice > -dy:
                err -= dy
                x0 += sx
            if twice < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, radius, color, filled=True, thickness=1):
        r2 = radius * radius
        inner = max(0, radius - thickness) ** 2
        for y in range(max(0, cy - radius), min(self.height, cy + radius + 1)):
            for x in range(max(0, cx - radius), min(self.width, cx + radius + 1)):
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if d2 <= r2 and (filled or d2 >= inner):
                    self.pixel(x, y, color)

    def polygon(self, points, color):
        low = max(0, min(y for _, y in points))
        high = min(self.height - 1, max(y for _, y in points))
        for y in range(low, high + 1):
            crossings = []
            for i, (x1, y1) in enumerate(points):
                x2, y2 = points[(i + 1) % len(points)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    crossings.append(round(x1 + (y - y1) * (x2 - x1) / (y2 - y1)))
            crossings.sort()
            for i in range(0, len(crossings) - 1, 2):
                self.line(crossings[i], y, crossings[i + 1], y, color)

    def ellipse(self, cx, cy, rx, ry, color, thickness=1):
        outer = 1.0
        inner = max(0, 1.0 - thickness / max(1, min(rx, ry))) ** 2
        for y in range(max(0, cy - ry), min(self.height, cy + ry + 1)):
            for x in range(max(0, cx - rx), min(self.width, cx + rx + 1)):
                q = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if inner <= q <= outer:
                    self.pixel(x, y, color)

    def sphere(self, cx, cy, rx, ry):
        for y in range(cy - ry, cy + ry + 1):
            ny = (y - cy) / ry
            span = int(rx * (max(0.0, 1.0 - ny * ny) ** 0.5))
            for x in range(cx - span, cx + span + 1):
                nx = (x - cx) / rx
                light = max(0.0, 1.0 - (nx * nx + ny * ny) * 0.55)
                base = (26, 74, 93)
                tint = (45, 119, 125)
                self.pixel(x, y, tuple(round(a + (b - a) * light) for a, b in zip(base, tint)))

    def text(self, x, y, value, color, scale=1, tracking=1):
        cursor = x
        for char in value.upper():
            rows = FONT.get(char, FONT["?"])
            for row_index, bits in enumerate(rows):
                for column in range(5):
                    if bits & (1 << (4 - column)):
                        self.rect(cursor + column * scale, y + row_index * scale,
                                  scale, scale, color)
            cursor += 5 * scale + tracking * scale
        return cursor

    def png(self):
        raw = bytearray()
        stride = self.width * 3
        for y in range(self.height):
            raw.append(0)
            start = y * stride
            raw.extend(self.pixels[start:start + stride])

        def chunk(kind, data):
            body = kind + data
            return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xffffffff)

        header = struct.pack(">IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0)
        return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def draw_map(c, cx, cy):
    rx, ry = 324, 252
    c.sphere(cx, cy, rx, ry)
    grid = (78, 143, 147)
    for width in (100, 205, 290):
        c.ellipse(cx, cy, width, ry - 8, grid, 2)
    for height in (72, 144, 210):
        c.ellipse(cx, cy, rx - 7, height, grid, 2)

    def project(coords):
        return [(cx + round(lon * 1.72), cy - round(lat * 2.38)) for lon, lat in coords]

    coast = (211, 208, 176)
    continents = [
        [(-166, 68), (-142, 70), (-126, 57), (-111, 52), (-96, 49), (-83, 28),
         (-98, 15), (-110, 24), (-124, 38), (-145, 52)],
        [(-80, 12), (-67, 9), (-51, -4), (-45, -20), (-57, -42), (-70, -54),
         (-77, -30), (-81, -8)],
        [(-11, 37), (2, 51), (18, 58), (34, 55), (42, 47), (61, 52), (75, 61),
         (96, 56), (112, 48), (132, 50), (151, 60), (169, 57), (158, 43),
         (139, 35), (128, 23), (114, 18), (106, 6), (93, 8), (80, 20),
         (67, 24), (54, 35), (42, 36), (31, 31), (20, 39), (8, 36)],
        [(-17, 35), (8, 37), (31, 31), (43, 12), (36, -12), (25, -34),
         (14, -35), (3, -19), (-7, 4), (-16, 14)],
        [(112, -11), (132, -10), (153, -25), (145, -40), (122, -36), (114, -23)],
    ]
    for land in continents:
        c.polygon(project(land), coast)

    # Four location dots connect the day's reporting across continents.
    markers = [((105, 27), RED), ((67, 29), GOLD), ((70, 49), RED), ((5, 51), MINT)]
    pins = []
    for (lon, lat), color in markers:
        px, py = project([(lon, lat)])[0]
        c.circle(px, py, 13, PAPER)
        c.circle(px, py, 9, color)
        c.circle(px, py, 3, INK)
        pins.append((px, py))
    for a, b in zip(pins, pins[1:]):
        c.line(a[0], a[1], b[0], b[1], (232, 166, 89), 2)

    c.ellipse(cx, cy, rx, ry, PAPER, 5)
    c.circle(cx - 185, cy - 163, 4, PAPER)
    c.circle(cx + 216, cy + 119, 4, PAPER)


def draw_icon(c, kind, cx, cy):
    if kind == "tunnel":
        c.ellipse(cx, cy + 4, 33, 30, INK, 5)
        c.rect(cx - 31, cy + 5, 62, 30, PAPER)
        c.line(cx - 27, cy + 5, cx + 27, cy + 5, INK, 4)
        c.rect(cx - 21, cy + 16, 40, 13, MINT)
        c.circle(cx - 10, cy + 31, 4, INK)
        c.circle(cx + 11, cy + 31, 4, INK)
        c.polygon([(cx + 24, cy - 15), (cx + 18, cy - 4), (cx + 28, cy - 8),
                   (cx + 27, cy + 1), (cx + 37, cy - 11), (cx + 31, cy - 11),
                   (cx + 33, cy - 22)], RED)
    elif kind == "mine":
        c.polygon([(cx - 34, cy + 26), (cx - 24, cy - 13), (cx - 9, cy - 32),
                   (cx + 6, cy - 7), (cx + 17, cy + 25)], (184, 129, 73))
        c.polygon([(cx + 1, cy + 25), (cx + 15, cy - 13), (cx + 26, cy - 28),
                   (cx + 38, cy + 25)], (203, 151, 91))
        c.rect(cx - 13, cy + 2, 23, 25, INK)
        c.rect(cx - 8, cy + 6, 13, 21, RED)
        c.circle(cx + 22, cy + 4, 6, PAPER)
        c.rect(cx + 19, cy + 11, 6, 15, PAPER)
    elif kind == "ukraine":
        c.polygon([(cx - 34, cy + 20), (cx - 21, cy - 25), (cx - 10, cy - 8),
                   (cx + 2, cy - 29), (cx + 35, cy + 20)], (63, 100, 120))
        c.rect(cx - 31, cy + 16, 62, 15, GOLD)
        c.line(cx - 19, cy + 9, cx + 19, cy + 9, PAPER, 4)
        c.rect(cx - 11, cy + 10, 5, 13, INK)
        c.rect(cx + 3, cy + 10, 5, 13, INK)
        c.line(cx + 19, cy - 17, cx + 28, cy - 30, RED, 4)
        c.circle(cx + 30, cy - 31, 5, RED)
    else:
        c.polygon([(cx - 31, cy + 25), (cx - 31, cy - 19), (cx, cy - 34),
                   (cx + 31, cy - 19), (cx + 31, cy + 25)], (90, 128, 133))
        c.rect(cx - 36, cy - 20, 72, 6, INK)
        c.polygon([(cx - 40, cy - 20), (cx, cy - 34), (cx + 40, cy - 20)], GOLD)
        for dx in (-20, -7, 7, 20):
            c.rect(cx + dx - 2, cy - 11, 4, 31, PAPER)
        c.rect(cx - 35, cy + 21, 70, 6, INK)


def story_card(c, x, y, width, height, accent, kind, region, headline, detail):
    c.rect(x + 4, y + 5, width, height, (205, 196, 176))
    c.rect(x, y, width, height, PAPER)
    c.rect(x, y, width, 7, accent)
    c.rect(x, y, width, height, INK, False)
    draw_icon(c, kind, x + 62, y + 68)
    c.text(x + 116, y + 17, region, INK, 2, 1)
    c.line(x + 116, y + 37, x + width - 17, y + 37, accent, 2)
    c.text(x + 116, y + 45, headline, INK, 2, 1)
    c.text(x + 116, y + 77, detail, accent, 2, 1)
    c.circle(x + width - 16, y + height - 15, 3, accent)


def render():
    c = Canvas(WIDTH, HEIGHT, PAPER)
    c.rect(0, 0, WIDTH, 210, INK)
    c.rect(0, 0, WIDTH, 9, RED)
    c.text(40, 28, "THE DAILY ATLAS", MINT, 1, 1)
    c.text(39, 62, "WORLD IN FRAME", PAPER, 4, 1)
    c.text(42, 139, "SATURDAY   05 DECEMBER 2026", GOLD, 2, 1)
    c.text(42, 184, "FOUR STORIES   ONE SHARED SKY", PALE, 1, 1)
    c.circle(883, 69, 35, RED)
    c.circle(883, 69, 28, INK)
    c.text(867, 54, "05", PAPER, 2, 1)
    c.text(851, 104, "DEC", MINT, 1, 1)

    c.rect(0, 210, WIDTH, 505, (30, 53, 69))
    c.text(33, 226, "A DAY OF FIRE, STRIKES AND DIPLOMACY", PAPER, 1, 1)
    draw_map(c, 480, 472)
    c.text(62, 690, "REPORTS FROM CHINA TO EUROPE", PALE, 1, 1)
    c.text(675, 690, "AP  /  REUTERS  /  ANADOLU", GOLD, 1, 1)

    card_w, card_h = 440, 126
    story_card(c, 28, 744, card_w, card_h, RED, "tunnel", "CHINA / FUJIAN",
               "TUNNEL TRUCK FIRE", "26 KILLED")
    story_card(c, 492, 744, card_w, card_h, GOLD, "mine", "PAKISTAN / BALOCHISTAN",
               "REKO DIQ MINE ATTACK", "DOZENS HELD HOSTAGE")
    story_card(c, 28, 885, card_w, card_h, RED, "ukraine", "UKRAINE",
               "RUSSIAN STRIKES", "12 REPORTED KILLED")
    story_card(c, 492, 885, card_w, card_h, MINT, "europe", "BRUSSELS / EUROPE",
               "EU SANCTIONS RUSSIA", "NEW MEASURES")

    c.rect(0, 1019, WIDTH, 5, INK)
    return c.png()


def main():
    os.umask(0o022)
    destination = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(destination, exist_ok=True)
    path = os.path.join(destination, "entry.png")
    with open(path, "wb") as image:
        image.write(render())
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
