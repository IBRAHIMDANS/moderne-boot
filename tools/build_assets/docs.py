from PIL import Image, ImageDraw, ImageFont

from common import ACCENTS, ASSETS, FONT_REGULAR, REPO
from icons import ICONS


def build_previews():
    out = REPO / "docs" / "screenshots"
    out.mkdir(parents=True, exist_ok=True)
    icons = ASSETS / "1x" / "icons"
    sheet = Image.new("RGBA", (len(ICONS) * 48, 48), (20, 20, 36, 255))
    for i, name in enumerate(ICONS):
        sheet.alpha_composite(Image.open(icons / f"{name}.png"), (i * 48 + 8, 8))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(out / "icons.png")
    swatch = Image.new("RGB", (len(ACCENTS) * 120, 60), (14, 16, 32))
    d = ImageDraw.Draw(swatch)
    font = ImageFont.truetype(FONT_REGULAR, 16)
    for i, (accent, rgb) in enumerate(ACCENTS.items()):
        d.rounded_rectangle((i * 120 + 10, 10, i * 120 + 110, 50), radius=8, fill=rgb)
        d.text((i * 120 + 60, 30), accent, font=font, fill=(255, 255, 255), anchor="mm")
    swatch.save(out / "accents.png")
