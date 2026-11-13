import shutil

from backgrounds import background, constellation_background, hud_background, light_background
from common import ACCENTS, OUT, REPO, WHITE, rounded
from grub_styles import HUD_GREEN


def build_plymouth():
    out = OUT / "plymouth"
    out.mkdir(parents=True, exist_ok=True)
    background(1920, 1080, 1).save(out / "background-moderne.png", optimize=True)
    constellation_background(1920, 1080, 1).save(out / "background-sidebar.png", optimize=True)
    hud_background(1920, 1080, 1).save(out / "background-hud.png", optimize=True)
    light_background(1920, 1080, 1).save(out / "background-light.png", optimize=True)
    rounded(1920, 1080, 0, (0, 0, 0, 255)).convert("RGB").save(out / "background-contrast.png", optimize=True)
    rounded(64, 4, 2, HUD_GREEN + (255,)).save(out / "fill-hud.png")
    rounded(16, 16, 8, WHITE).save(out / "bullet.png")
    rounded(64, 4, 2, (255, 255, 255, 40)).save(out / "track.png")
    rounded(320, 44, 12, (255, 255, 255, 18), (255, 255, 255, 40), 1).save(out / "entry.png")
    for accent, rgb in ACCENTS.items():
        rounded(64, 4, 2, rgb + (255,)).save(out / f"fill-{accent}.png")
    for source in ("moderne.script.in", "moderne.plymouth"):
        shutil.copy(REPO / "themes" / "plymouth" / source, out / source)
