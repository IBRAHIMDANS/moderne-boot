import math

from PIL import Image, ImageDraw, ImageFont

from common import FAMILIES, SS, WHITE, rounded


def stroke(s):
    return max(1, int(s * 0.075))


def circle(d, cx, cy, r, w, fill=None):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=None if fill else WHITE, width=w, fill=fill)


def letter_icon(text):
    def paint(d, s, img):
        w = stroke(s)
        circle(d, s / 2, s / 2, s * 0.40, w)
        font = ImageFont.truetype(str(FAMILIES["inter"][1]), int(s * 0.42))
        d.text((s / 2, s / 2), text, font=font, fill=WHITE, anchor="mm")
    return paint


def paint_ubuntu(d, s, img):
    w, c, r = stroke(s), s / 2, s * 0.30
    circle(d, c, c, r, w)
    for a in (90, 210, 330):
        x, y = c + r * math.cos(math.radians(a)), c - r * math.sin(math.radians(a))
        circle(d, x, y, s * 0.12, 0, fill=(0, 0, 0, 0))
        circle(d, x, y, s * 0.07, 0, fill=WHITE)


def paint_windows(d, s, img):
    m, g = s * 0.17, s * 0.06
    half = (s - 2 * m - g) / 2
    for i in range(2):
        for j in range(2):
            x, y = m + i * (half + g), m + j * (half + g)
            d.rounded_rectangle((x, y, x + half, y + half), radius=s * 0.025, fill=WHITE)


def paint_debian(d, s, img):
    pts, c = [], s / 2
    for i in range(0, 300):
        t = i / 300 * 2.6 * math.pi
        r = s * 0.06 + s * 0.30 * t / (2.6 * math.pi)
        pts.append((c + r * math.cos(t + 2.2), c - r * math.sin(t + 2.2)))
    d.line(pts, fill=WHITE, width=stroke(s), joint="curve")


def paint_arch(d, s, img):
    w = stroke(s)
    top, left, right, base = (s / 2, s * 0.16), (s * 0.18, s * 0.84), (s * 0.82, s * 0.84), s * 0.84
    d.line([left, top, right], fill=WHITE, width=w, joint="curve")
    d.line([(s * 0.36, base), (s / 2, s * 0.58), (s * 0.64, base)], fill=WHITE, width=w, joint="curve")


def paint_terminal(d, s, img):
    w, m = stroke(s), s * 0.14
    d.rounded_rectangle((m, s * 0.2, s - m, s * 0.8), radius=s * 0.1, outline=WHITE, width=w)
    d.line([(s * 0.30, s * 0.38), (s * 0.42, s * 0.5), (s * 0.30, s * 0.62)], fill=WHITE, width=w, joint="curve")
    d.line([(s * 0.50, s * 0.62), (s * 0.68, s * 0.62)], fill=WHITE, width=w)


def paint_gear(d, s, img):
    w, c = stroke(s), s / 2
    for i in range(8):
        a = math.radians(i * 45)
        d.line([(c + s * 0.24 * math.cos(a), c + s * 0.24 * math.sin(a)),
                (c + s * 0.38 * math.cos(a), c + s * 0.38 * math.sin(a))], fill=WHITE, width=int(w * 1.6))
    circle(d, c, c, s * 0.26, 0, fill=(0, 0, 0, 0))
    circle(d, c, c, s * 0.26, w)
    circle(d, c, c, s * 0.09, w)


def paint_lifebuoy(d, s, img):
    w, c = stroke(s), s / 2
    circle(d, c, c, s * 0.34, w)
    circle(d, c, c, s * 0.15, w)
    for a in (45, 135, 225, 315):
        r = math.radians(a)
        d.line([(c + s * 0.15 * math.cos(r), c + s * 0.15 * math.sin(r)),
                (c + s * 0.34 * math.cos(r), c + s * 0.34 * math.sin(r))], fill=WHITE, width=w)


def paint_chip(d, s, img):
    w = stroke(s)
    d.rounded_rectangle((s * 0.28, s * 0.28, s * 0.72, s * 0.72), radius=s * 0.06, outline=WHITE, width=w)
    for k in (0.38, 0.5, 0.62):
        for a, b in (((k, 0.14), (k, 0.28)), ((k, 0.72), (k, 0.86)), ((0.14, k), (0.28, k)), ((0.72, k), (0.86, k))):
            d.line([(a[0] * s, a[1] * s), (b[0] * s, b[1] * s)], fill=WHITE, width=max(1, w * 2 // 3))


def paint_reboot(d, s, img):
    w, c, r = stroke(s), s / 2, s * 0.30
    d.arc((c - r, c - r, c + r, c + r), start=-60, end=230, fill=WHITE, width=w)
    a = math.radians(-60)
    x, y = c + r * math.cos(a), c + r * math.sin(a)
    h = s * 0.14
    d.polygon([(x - h * 0.9, y - h * 0.2), (x + h * 0.5, y - h * 0.9), (x + h * 0.4, y + h * 0.6)], fill=WHITE)


def paint_power(d, s, img):
    w, c, r = stroke(s), s / 2, s * 0.30
    d.arc((c - r, c - r, c + r, c + r), start=-50, end=230, fill=WHITE, width=w)
    d.line([(c, s * 0.14), (c, s * 0.48)], fill=WHITE, width=w)


def paint_theme(d, s, img):
    w, c, r = stroke(s), s / 2, s * 0.32
    circle(d, c, c, r, w)
    d.pieslice((c - r, c - r, c + r, c + r), start=90, end=270, fill=WHITE)


def paint_snapshot(d, s, img):
    w, c, r = stroke(s), s / 2, s * 0.32
    d.arc((c - r, c - r, c + r, c + r), start=200, end=520, fill=WHITE, width=w)
    a = math.radians(200)
    x, y = c + r * math.cos(a), c + r * math.sin(a)
    h = s * 0.13
    d.polygon([(x - h * 0.7, y - h * 0.6), (x + h * 0.8, y - h * 0.3), (x, y + h * 0.9)], fill=WHITE)
    d.line([(c, c - s * 0.17), (c, c), (c + s * 0.13, c + s * 0.09)], fill=WHITE, width=w, joint="curve")


ICONS = {
    "ubuntu": paint_ubuntu,
    "windows": paint_windows,
    "debian": paint_debian,
    "fedora": letter_icon("f"),
    "arch": paint_arch,
    "linuxmint": letter_icon("m"),
    "manjaro": letter_icon("M"),
    "pop": letter_icon("P"),
    "opensuse": letter_icon("S"),
    "kali": letter_icon("K"),
    "elementary": letter_icon("e"),
    "gnu-linux": paint_terminal,
    "linux": paint_terminal,
    "os": paint_terminal,
    "efi": paint_gear,
    "recovery": paint_lifebuoy,
    "memtest": paint_chip,
    "reboot": paint_reboot,
    "shutdown": paint_power,
    "theme": paint_theme,
    "snapshot": paint_snapshot,
}
ICON_ALIASES = {
    "mint": "linuxmint", "pop-os": "pop", "pop_os": "pop", "opensuse-leap": "opensuse",
    "opensuse-tumbleweed": "opensuse", "endeavouros": "arch", "windows10": "windows",
    "windows11": "windows", "uefi-firmware": "efi", "restart": "reboot", "halt": "shutdown",
    "poweroff": "shutdown",
    "snapshots": "snapshot",
}


BRAND_COLORS = {
    "windows": (0, 120, 212), "ubuntu": (233, 84, 32), "debian": (215, 10, 83), "fedora": (81, 162, 218),
    "arch": (23, 147, 209), "linuxmint": (135, 207, 62), "manjaro": (53, 191, 92), "pop": (72, 185, 199),
    "opensuse": (115, 186, 37), "kali": (54, 124, 242), "elementary": (100, 186, 255),
}
DARK_INK = (45, 50, 72)


def render_glyph(name, size, color):
    big = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
    ICONS[name](ImageDraw.Draw(big), size * SS, big)
    alpha = big.getchannel("A").resize((size, size), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), color + (255,))
    out.putalpha(alpha)
    return out


def render_icon(name, size, color=(255, 255, 255), brand=True, chip=True):
    if not (brand and name in BRAND_COLORS):
        return render_glyph(name, size, color)
    if not chip:
        return render_glyph(name, size, BRAND_COLORS[name])
    tile = rounded(size, size, round(size * 0.24), (255, 255, 255, 255))
    inner = round(size * 0.84)
    off = (size - inner) // 2
    tile.alpha_composite(render_glyph(name, inner, BRAND_COLORS[name]), (off, off))
    return tile


def build_icons(out, size, color=(255, 255, 255), brand=True):
    out.mkdir(parents=True, exist_ok=True)
    for name in ICONS:
        render_icon(name, size, color, brand).save(out / f"{name}.png")
    for alias, target in ICON_ALIASES.items():
        (out / f"{alias}.png").write_bytes((out / f"{target}.png").read_bytes())
