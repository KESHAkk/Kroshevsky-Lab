"""Цвета проектов считаются в CIELAB.

Светлота L* зависит только от яркости Y, а контраст по WCAG считается только по Y.
Поэтому при одной и той же L* любой оттенок даёт один и тот же контраст с фоном:
цвет проекта задаётся одним числом (углом на цветовом круге) и всегда остаётся читаемым.
"""
import math

WHITE = (0.95047, 1.0, 1.08883)          # белая точка D65
LIGHTNESS = {"light": 44, "dark": 76}    # L* цвета проекта в светлой и тёмной теме
CHROMA_SHARE = 0.94                      # доля от самой насыщенной краски, которая помещается в sRGB


def lab_to_linear(L, a, b):
    fy = (L + 16) / 116
    fx, fz = fy + a / 500, fy - b / 200
    finv = lambda t: t ** 3 if t > 6 / 29 else 3 * (6 / 29) ** 2 * (t - 4 / 29)
    x, y, z = (w * finv(f) for w, f in zip(WHITE, (fx, fy, fz)))
    return (3.2404542 * x - 1.5371385 * y - 0.4985314 * z,
            -0.9692660 * x + 1.8760108 * y + 0.0415560 * z,
            0.0556434 * x - 0.2040259 * y + 1.0572252 * z)


def max_chroma(L, hue):
    """Наибольшая насыщенность, при которой цвет ещё помещается в sRGB (деление пополам)."""
    h = math.radians(hue)
    lo, hi = 0.0, 160.0
    for _ in range(40):
        mid = (lo + hi) / 2
        rgb = lab_to_linear(L, mid * math.cos(h), mid * math.sin(h))
        lo, hi = (mid, hi) if all(-1e-4 <= c <= 1 + 1e-4 for c in rgb) else (lo, mid)
    return lo


def color(hue, theme):
    """Угол оттенка → цвет #RRGGBB для темы light или dark."""
    L = LIGHTNESS[theme]
    c = max_chroma(L, hue) * CHROMA_SHARE
    h = math.radians(hue % 360)
    out = ""
    for v in lab_to_linear(L, c * math.cos(h), c * math.sin(h)):
        v = min(1.0, max(0.0, v))
        v = 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
        out += f"{round(v * 255):02X}"
    return "#" + out


def luminance(hex_color):
    n = int(hex_color.lstrip("#"), 16)
    chans = [((n >> s) & 255) / 255 for s in (16, 8, 0)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in chans]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)
