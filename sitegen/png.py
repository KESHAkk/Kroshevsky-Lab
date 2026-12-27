"""Картинка-превью для соцсетей (Open Graph) без сторонних библиотек.

Рисуем прямоугольниками в массив байтов и сами упаковываем PNG через zlib.
Название набрано растровыми буквами 5×7: шрифтов в стандартной библиотеке нет.
"""
import struct
import zlib

GLYPHS = {
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
}


def rgb(hex_color):
    n = int(hex_color.lstrip("#"), 16)
    return bytes(((n >> 16) & 255, (n >> 8) & 255, n & 255))


class Canvas:
    def __init__(self, width, height, color):
        self.w, self.h = width, height
        self.rows = [bytearray(rgb(color) * width) for _ in range(height)]

    def rect(self, x, y, w, h, color):
        x0, x1 = max(0, x), min(self.w, x + w)
        if x1 <= x0:
            return
        fill = rgb(color) * (x1 - x0)
        for row in self.rows[max(0, y):min(self.h, y + h)]:
            row[x0 * 3:x1 * 3] = fill

    def text(self, text, x, y, cell, color, gap=1):
        """Буквы 5×7 из квадратов cell×cell с зазором gap."""
        for ch in text:
            glyph = GLYPHS.get(ch)
            if glyph:
                for gy, line in enumerate(glyph):
                    for gx, bit in enumerate(line):
                        if bit == "1":
                            self.rect(x + gx * cell, y + gy * cell, cell - gap, cell - gap, color)
            x += (6 if glyph else 4) * cell
        return x

    def png(self):
        raw = b"".join(b"\x00" + bytes(row) for row in self.rows)      # 0 = строка без фильтра
        chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        head = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)  # 8 бит на канал, RGB
        return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def og_image(theme):
    """1200×630: сетка «Платформы», название и планер."""
    d = theme["dark"]
    c = Canvas(1200, 630, d["bg"])
    for x in range(0, 1200, 40):
        c.rect(x, 0, 1, 630, d["grid"])
    for y in range(0, 630, 40):
        c.rect(0, y, 1200, 1, d["grid"])
    for x, y, w, h in [(240, 120, 150, 2), (800, 480, 190, 2), (960, 80, 2, 130), (120, 400, 2, 110)]:   # импульсы на линиях
        c.rect(x, y - 1 if h == 2 else y, w, h, d["ink"])
    cell = 12
    c.text("KROSHEVSKY LAB", 114, 250, cell, d["ink"], gap=2)
    for r, col in [(0, 1), (1, 2), (2, 0), (2, 1), (2, 2)]:                                             # планер
        c.rect(114 + col * 22, 150 + r * 22, 18, 18, d["ink"])
    return c.png()


def favicon_svg(theme):
    d = theme["dark"]
    cells = "".join(f'<rect x="{9 + col * 9}" y="{9 + r * 9}" width="7" height="7" fill="{d["ink"]}"/>'
                    for r, col in [(0, 1), (1, 2), (2, 0), (2, 1), (2, 2)])
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 43 43"><rect width="43" height="43" rx="9" fill="{d["bg"]}"/>{cells}</svg>\n'

GLYPHS.update({ch: pattern.split() for ch, pattern in {
    'C':'01111 10000 10000 10000 10000 10000 01111',
    'D':'11110 10001 10001 10001 10001 10001 11110',
    'F':'11111 10000 10000 11110 10000 10000 10000',
    'G':'01111 10000 10000 10111 10001 10001 01110',
    'I':'11111 00100 00100 00100 00100 00100 11111',
    'M':'10001 11011 10101 10101 10001 10001 10001',
    'N':'10001 11001 11001 10101 10011 10011 10001',
    'P':'11110 10001 10001 11110 10000 10000 10000',
    'T':'11111 00100 00100 00100 00100 00100 00100',
    'U':'10001 10001 10001 10001 10001 10001 01110',
    'W':'10001 10001 10001 10101 10101 11011 10001',
}.items()})


def project_image(theme, label, accent):
    d = theme["dark"]
    c = Canvas(1200, 630, d["bg"])
    for y in range(24, 630, 24):
        for x in range(24, 1200, 24):
            c.rect(x, y, 3, 3, d["grid"])
    c.text("KROSHEVSKY LAB", 80, 80, 6, accent)
    cell = min(21, 1040 // (6 * len(label)))
    c.text(label, 80, 306 - cell * 3, cell, d["ink"], gap=2)
    for i in range(43):
        n = (ord(label[i % len(label)]) + i * 7) % 5 + 1
        for j in range(n):
            c.rect(80 + i * 24, 555 - j * 19, 17, 15, accent)
    return c.png()
