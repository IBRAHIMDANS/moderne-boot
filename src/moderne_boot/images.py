import colorsys
import shutil
import subprocess

from .system import Error, warn, which


def has_pillow():
    try:
        import PIL
    except ImportError:
        return False
    return bool(PIL)


def can_recolor():
    return bool(which("convert")) or has_pillow()


def recolor(path, hex_color):
    if which("convert"):
        subprocess.run(["convert", str(path), "-fill", hex_color, "-colorize", "100", f"PNG32:{path}"], check=True)
        return
    from PIL import Image
    img = Image.open(path).convert("RGBA")
    solid = Image.new("RGBA", img.size, hex_color)
    solid.putalpha(img.getchannel("A"))
    solid.save(path)


def darken(src, dst, blur=False):
    if which("convert"):
        if blur:
            command = ["convert", str(src), "-resize", "1920x1080^", "-blur", "0x14", "-fill", "black",
                       "-colorize", "45%", f"PNG24:{dst}"]
        else:
            command = ["convert", str(src), "-fill", "black", "-colorize", "45%", f"PNG24:{dst}"]
        subprocess.run(command, check=True)
    elif has_pillow():
        from PIL import Image, ImageEnhance, ImageFilter
        img = Image.open(src).convert("RGB")
        if blur:
            img.thumbnail((1920, 1920))
            img = img.filter(ImageFilter.GaussianBlur(14))
        ImageEnhance.Brightness(img).enhance(0.55).save(dst)
    elif str(src).lower().endswith(".png"):
        warn("neither ImageMagick nor Pillow found: background used without darkening")
        shutil.copy(src, dst)
    else:
        raise Error(f"converting {src} needs ImageMagick (apt install imagemagick) or a PNG background")


def dominant_color(path):
    if has_pillow():
        from PIL import Image
        img = Image.open(path).convert("RGB").resize((64, 64))
        best, score = (124, 92, 255), 0
        for count, rgb in img.quantize(12).convert("RGB").getcolors(4096):
            h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
            if v > 0.25 and s * count > score:
                best, score = colorsys.hsv_to_rgb(h, max(s, 0.6), max(v, 0.85)), s * count
                best = tuple(int(c * 255) for c in best)
        return "#%02x%02x%02x" % best
    if which("convert"):
        out = subprocess.run(["convert", str(path), "-resize", "1x1!", "-modulate", "110,260", "-format",
                              "#%[hex:p{0,0}]", "info:"], capture_output=True, text=True).stdout
        return out[:7]
    return ""
