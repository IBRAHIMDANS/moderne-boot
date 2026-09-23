import math
import random

from PIL import Image, ImageDraw, ImageFilter


def background(w, h, scale):
    small_w, small_h = 480, 270
    img = Image.new("RGB", (small_w, small_h))
    top, bottom = (14, 16, 32), (6, 7, 14)
    d = ImageDraw.Draw(img)
    for y in range(small_h):
        t = y / (small_h - 1)
        d.line([(0, y), (small_w, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    glow = Image.new("RGB", (small_w, small_h), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((-75, -88, 225, 163), fill=(70, 40, 170))
    g.ellipse((313, 138, 575, 363), fill=(20, 90, 160))
    glow = glow.filter(ImageFilter.GaussianBlur(65))
    img = Image.blend(img, glow, 0.55).resize((w, h), Image.BICUBIC)
    dots = ImageDraw.Draw(img, "RGBA")
    step = 48 * scale
    for x in range(0, w, step):
        for y in range(0, h, step):
            dots.rectangle((x, y, x + scale - 1, y + scale - 1), fill=(255, 255, 255, 18))
    return img


def light_background(w, h, scale):
    small_w, small_h = 480, 270
    img = Image.new("RGB", (small_w, small_h))
    d = ImageDraw.Draw(img)
    top, bottom = (244, 245, 252), (220, 225, 242)
    for y in range(small_h):
        t = y / (small_h - 1)
        d.line([(0, y), (small_w, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    glow = Image.new("RGB", (small_w, small_h), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((-75, -88, 225, 163), fill=(200, 185, 255))
    g.ellipse((313, 138, 575, 363), fill=(170, 215, 255))
    glow = glow.filter(ImageFilter.GaussianBlur(65))
    mask = glow.convert("L").point(lambda v: min(255, v))
    img = Image.composite(glow, img, mask.point(lambda v: int(v * 0.55))).resize((w, h), Image.BICUBIC)
    dots = ImageDraw.Draw(img, "RGBA")
    step = 48 * scale
    for x in range(0, w, step):
        for y in range(0, h, step):
            dots.rectangle((x, y, x + scale - 1, y + scale - 1), fill=(40, 50, 90, 22))
    return img


def constellation_background(w, h, scale):
    rnd = random.Random(7)
    small_w, small_h = 480, 270
    img = Image.new("RGB", (small_w, small_h))
    d = ImageDraw.Draw(img)
    top, bottom = (12, 14, 44), (4, 5, 18)
    for y in range(small_h):
        t = y / (small_h - 1)
        d.line([(0, y), (small_w, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    glow = Image.new("RGB", (small_w, small_h), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((260, 20, 520, 220), fill=(40, 60, 150))
    g.ellipse((330, 150, 560, 330), fill=(20, 110, 130))
    glow = glow.filter(ImageFilter.GaussianBlur(55))
    img = Image.blend(img, glow, 0.5).resize((w, h), Image.BICUBIC).convert("RGBA")
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(int(900 * scale)):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        r = rnd.choice((0.6, 0.8, 1.0, 1.4)) * scale
        a = rnd.randint(40, 200)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))
    stars = [(0.46, 0.30), (0.55, 0.22), (0.63, 0.34), (0.72, 0.27), (0.80, 0.40), (0.74, 0.56),
             (0.86, 0.62), (0.62, 0.70), (0.54, 0.60)]
    pts = [(x * w, y * h) for x, y in stars]
    for a, b in zip(pts, pts[1:]):
        d.line([a, b], fill=(150, 180, 255, 70), width=max(1, scale))
    halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    for x, y in pts:
        r = 10 * scale
        hd.ellipse((x - r, y - r, x + r, y + r), fill=(160, 190, 255, 90))
    halo = halo.filter(ImageFilter.GaussianBlur(6 * scale))
    for x, y in pts:
        r = 2.2 * scale
        d.ellipse((x - r, y - r, x + r, y + r), fill=(235, 240, 255, 255))
    img.alpha_composite(halo)
    img.alpha_composite(layer)
    return img.convert("RGB")


def hud_background(w, h, scale):
    img = Image.new("RGB", (w // 4, h // 4), (3, 8, 5))
    g = Image.new("RGB", img.size, (0, 0, 0))
    ImageDraw.Draw(g).ellipse((int(w / 4 * 0.05), int(h / 4 * 0.1), int(w / 4 * 0.6), int(h / 4 * 0.95)), fill=(10, 60, 25))
    img = Image.blend(img, g.filter(ImageFilter.GaussianBlur(60)), 0.6).resize((w, h), Image.BICUBIC).convert("RGBA")
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    step = 48 * scale
    for x in range(0, w, step):
        d.line([(x, 0), (x, h)], fill=(80, 255, 120, 12), width=scale)
    for y in range(0, h, step):
        d.line([(0, y), (w, y)], fill=(80, 255, 120, 12), width=scale)
    for y in range(0, h, 3 * scale):
        d.line([(0, y), (w, y)], fill=(0, 0, 0, 40), width=scale)
    green = (120, 255, 140, 150)
    m, L, t = 40 * scale, 60 * scale, 2 * scale
    for cx, cy, sx, sy in ((m, m, 1, 1), (w - m, m, -1, 1), (m, h - m, 1, -1), (w - m, h - m, -1, -1)):
        d.line([(cx, cy), (cx + sx * L, cy)], fill=green, width=t)
        d.line([(cx, cy), (cx, cy + sy * L)], fill=green, width=t)
    cx, cy, r = 0.30 * w, 0.48 * h, 190 * scale
    d.arc((cx - r, cy - r, cx + r, cy + r), start=200, end=340, fill=(120, 255, 140, 90), width=t)
    d.arc((cx - r, cy - r, cx + r, cy + r), start=20, end=160, fill=(120, 255, 140, 90), width=t)
    for a in range(0, 360, 10):
        x1, y1 = cx + (r + 8 * scale) * math.cos(math.radians(a)), cy + (r + 8 * scale) * math.sin(math.radians(a))
        x2, y2 = cx + (r + 16 * scale) * math.cos(math.radians(a)), cy + (r + 16 * scale) * math.sin(math.radians(a))
        d.line([(x1, y1), (x2, y2)], fill=(120, 255, 140, 60), width=scale)
    img.alpha_composite(layer)
    return img.convert("RGB")
