import sys
from pathlib import Path

from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]).resolve()
ASSETS = OUT / "grub"
SS = 8
FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
HUD_MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf"
HUD_MONO_BOLD = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"
FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"
FAMILIES = {
    "inter": (FONT_DIR / "Inter-Regular.ttf", FONT_DIR / "Inter-Bold.ttf"),
    "noto": (Path("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"),
             Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf")),
    "dejavu": (Path(FONT_REGULAR), Path(FONT_BOLD)),
}
REGULAR_SIZES = (16, 20, 22)
BOLD_SIZES = (20, 22, 40)
WHITE = (255, 255, 255, 255)
SCALES = {"1x": 1, "2x": 2}
ACCENTS = {
    "violet": (124, 92, 255),
    "bleu": (47, 128, 237),
    "vert": (39, 174, 96),
    "orange": (242, 128, 32),
    "rose": (232, 67, 147),
}


def rounded(w, h, radius, fill, outline=None, outline_width=0, band=None):
    big = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    top, height = band if band else (0, h)
    ImageDraw.Draw(big).rounded_rectangle(
        (0, top * SS, w * SS - 1, (top + height) * SS - 1),
        radius=radius * SS, fill=fill, outline=outline, width=outline_width * SS)
    return big.resize((w, h), Image.LANCZOS)


def slice9(img, out_dir, prefix, lr, tb=None, bottom=None):
    tb = lr if tb is None else tb
    bottom = tb if bottom is None else bottom
    w, h = img.size
    xs, ys = (0, lr, w - lr, w), (0, tb, h - bottom, h)
    names = (("nw", "n", "ne"), ("w", "c", "e"), ("sw", "s", "se"))
    for r in range(3):
        for c in range(3):
            img.crop((xs[c], ys[r], xs[c + 1], ys[r + 1])).save(out_dir / f"{prefix}_{names[r][c]}.png")


DARK = {"desktop": "#06070e", "title": "#ffffff", "item": "#aaafc8", "selected": "#ffffff",
        "timeout": "#b4b8cc", "hints": "#9a9fb8", "shortcuts": "#7d82a0", "version": "#5c6080", "ring": "#ffffff"}
CONTRAST = {"desktop": "#000000", "title": "#ffffff", "item": "#ffffff", "selected": "#000000",
            "timeout": "#ffffff", "hints": "#ffffff", "shortcuts": "#ffd400", "version": "#ffffff", "ring": "#ffffff"}
LIGHT = {"desktop": "#e8eaf4", "title": "#1d2033", "item": "#3d4257", "selected": "#ffffff",
         "timeout": "#4a4f66", "hints": "#5d627a", "shortcuts": "#7a7f98", "version": "#8a8fa8", "ring": "#1d2033"}
