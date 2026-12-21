import colorsys
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .system import Error, as_user, self_command, target_user, warn, which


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


# The background is a file the user chose, or the desktop wallpaper picked up at each
# shutdown by the sync service: never decode it as root, where a flaw in a PNG, JPEG or
# WebP decoder would run with full rights. A process of the desktop user decodes it from
# stdin and returns the result on stdout, so it needs no access to /boot.
def in_user_process(data, *action):
    user = target_user() if os.geteuid() == 0 else ""
    if not user:
        return None
    result = subprocess.run(as_user(user, [*self_command(), "image-worker", *action]), input=data,
                            capture_output=True, timeout=120)
    if result.returncode != 0:
        raise Error(f"reading the background image failed: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def darken_untrusted(src, dst, blur=False):
    out = in_user_process(Path(src).read_bytes(), "darken", "1" if blur else "0")
    if out is None:
        darken(src, dst, blur)
    else:
        Path(dst).write_bytes(out)


def dominant_color_untrusted(path):
    out = in_user_process(Path(path).read_bytes(), "dominant")
    return dominant_color(path) if out is None else out.decode(errors="replace").strip()[:7]


def worker(args):
    """moderne-boot image-worker darken 0|1 | dominant: image on stdin, result on stdout."""
    data = sys.stdin.buffer.read()
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "in", Path(tmp) / "out.png"
        src.write_bytes(data)
        if args[:1] == ["darken"]:
            darken(src, dst, args[1:2] == ["1"])
            sys.stdout.buffer.write(dst.read_bytes())
        elif args[:1] == ["dominant"]:
            sys.stdout.write(dominant_color(src))
        else:
            raise Error("usage: moderne-boot image-worker darken 0|1 | dominant")
