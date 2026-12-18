import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)
CLIP = None  # (cx, cy, r) when set, pixels outside are skipped

NAVY = (13, 20, 43)
DEEP = (8, 12, 30)
CREAM = (245, 234, 205)
ORANGE = (244, 120, 45)
RED = (205, 61, 52)
YELLOW = (247, 197, 74)
TEAL = (45, 190, 178)
SKY = (110, 200, 220)


def setp(x, y, c):
    x = int(round(x)); y = int(round(y))
    if not (0 <= x < W and 0 <= y < H):
        return
    if CLIP and (x - CLIP[0]) ** 2 + (y - CLIP[1]) ** 2 > CLIP[2] ** 2:
        return
    i = (y * W + x) * 3
    buf[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    x0 = max(0, int(x0)); x1 = min(W, int(x1))
    if x1 <= x0:
        return
    row = bytes(c) * (x1 - x0)
    for y in range(max(0, int(y0)), min(H, int(y1))):
        if CLIP is None:
            i = (y * W + x0) * 3
            buf[i:i + len(row)] = row
        else:
            for x in range(x0, x1):
                setp(x, y, c)


def circle(cx, cy, r, c):
    for y in range(int(cy - r), int(cy + r) + 1):
        dy = y - cy
        if abs(dy) > r:
            continue
        dx = math.sqrt(r * r - dy * dy)
        rect(cx - dx, y, cx + dx + 1, y + 1, c)


def ring(cx, cy, r, width, c):
    for y in range(int(cy - r - width), int(cy + r + width) + 1):
        for x in range(int(cx - r - width), int(cx + r + width) + 1):
            if abs(math.hypot(x - cx, y - cy) - r) <= width / 2:
                setp(x, y, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                setp(x, y, c)


def line(x0, y0, x1, y1, width, c):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, c)


def polygon(points, c):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(points)):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % len(points)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], y, nodes[i + 1], y + 1, c)


def rounded_rect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def sparkle(cx, cy, r, c):
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
             (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
             (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
             (cx - r * 0.22, cy - r * 0.22)], c)


FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    ":": [".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."],
    " ": ["....."] * 7,
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
}


def text(cx, y, s, scale, c):
    width = len(s) * 6 * scale - scale
    x = cx - width / 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "#":
                    rect(x + col * scale, y + row * scale,
                         x + (col + 1) * scale, y + (row + 1) * scale, c)
        x += 6 * scale


def draw():
    global CLIP
    rect(0, 0, W, H, DEEP)
    # faint stars outside the patch
    for i in range(90):
        x = (i * 173 + 41) % W
        y = (i * 311 + 97) % H
        if math.hypot(x - 512, y - 512) > 492:
            circle(x, y, 2, (70, 90, 130))
    circle(512, 512, 486, CREAM)
    circle(512, 512, 466, RED)
    circle(512, 512, 448, NAVY)
    CLIP = (512, 512, 448)
    # stars inside
    for i in range(70):
        x = 110 + (i * 149 + 37) % 804
        y = 90 + (i * 197 + 61) % 560
        circle(x, y, 3 if i % 5 else 5, (150, 180, 210))
    sparkle(205, 300, 26, YELLOW)
    sparkle(830, 250, 20, CREAM)
    sparkle(790, 560, 16, SKY)
    # retro horizon stripes
    rect(60, 742, 964, 772, RED)
    rect(60, 782, 964, 810, ORANGE)
    rect(60, 820, 964, 844, YELLOW)
    # big crescent moon behind the operator
    circle(675, 435, 205, ORANGE)
    circle(752, 392, 182, NAVY)
    # tilted orbit ring
    for i in range(720):
        t = i / 720 * 2 * math.pi
        ex, ey = 355 * math.cos(t), 118 * math.sin(t)
        ang = math.radians(-18)
        x = 512 + ex * math.cos(ang) - ey * math.sin(ang)
        y = 500 + ex * math.sin(ang) + ey * math.cos(ang)
        circle(x, y, 7, TEAL)
    circle(842, 392, 20, YELLOW)   # satellite bead on the orbit
    circle(842, 392, 9, NAVY)
    # shoulders / uniform
    polygon([(330, 830), (390, 690), (634, 690), (694, 830)], TEAL)
    polygon([(330, 830), (390, 690), (452, 690), (420, 830)], (32, 150, 145))
    polygon([(472, 690), (512, 748), (552, 690), (580, 690), (512, 792), (444, 690)], CREAM)
    # chest console with a heartbeat trace
    rounded_rect(448, 756, 576, 824, 14, NAVY)
    pts = [(462, 790), (492, 790), (504, 768), (520, 806), (532, 790), (562, 790)]
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], 7, YELLOW)
    # neck and ear pods
    rect(482, 632, 542, 700, (200, 185, 155))
    rounded_rect(318, 470, 366, 566, 20, ORANGE)
    rounded_rect(658, 470, 706, 566, 20, ORANGE)
    circle(342, 518, 13, NAVY)
    circle(682, 518, 13, NAVY)
    # head
    rounded_rect(356, 330, 668, 652, 92, CREAM)
    rounded_rect(356, 330, 668, 652, 92, CREAM)
    # antenna
    line(512, 336, 512, 262, 14, CREAM)
    circle(512, 246, 30, RED)
    circle(512, 246, 14, YELLOW)
    # visor face
    rounded_rect(398, 408, 626, 578, 70, NAVY)
    # eyes: one bright, one a sleepy crescent of light
    circle(462, 486, 27, TEAL)
    circle(462, 486, 12, CREAM)
    for i in range(41):
        t = math.pi * (0.15 + 0.7 * i / 40)
        circle(562 + 34 * math.cos(t), 470 + 30 * math.sin(t), 9, TEAL)
    # small mouth grille
    for i in range(4):
        rect(478 + i * 20, 548, 490 + i * 20, 562, SKY)
    # cheek rivets
    circle(392, 600, 9, ORANGE)
    circle(632, 600, 9, ORANGE)
    CLIP = None
    ring(512, 512, 448, 6, TEAL)
    text(512, 122, "NIGHT SHIFT", 7, CREAM)
    text(512, 856, "OPERATOR", 8, CREAM)


def write_png(path):
    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main() -> None:
    draw()
    output_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(output_dir, exist_ok=True)
    write_png(os.path.join(output_dir, "entry.png"))


if __name__ == "__main__":
    main()
