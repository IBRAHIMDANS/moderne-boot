import argparse
import os
import shutil
from pathlib import Path

from .config import ACCENTS
from .desktop import resolution
from .resources import data_dir
from .system import Error, remove, rmdir

INCLUDE = "include themes/moderne/theme.conf"


def find_dir():
    override = os.environ.get("REFIND_DIR")
    if override:
        return Path(override)
    for esp in ("/boot/efi", "/efi", "/boot"):
        root = Path(esp) / "EFI"
        if not root.is_dir():
            continue
        for conf in sorted(root.glob("*/refind.conf")) + sorted(root.glob("*/*/refind.conf")):
            return conf.parent
    return None


def drop_include(conf):
    lines = [line for line in conf.read_text().splitlines() if line != INCLUDE]
    conf.write_text("\n".join(lines) + "\n")


def uninstall(folder):
    conf = folder / "refind.conf"
    if conf.is_file():
        drop_include(conf)
    theme = folder / "themes/moderne"
    if theme.is_dir():
        remove(*theme.glob("icons/*.png"), *theme.glob("*.png"), theme / "theme.conf")
        rmdir(theme / "icons")
        rmdir(theme)
        rmdir(folder / "themes")
    print("rEFInd theme removed (rEFInd itself is still installed).")


def install(folder, accent, scale, timeout):
    source = data_dir() / "refind"
    if accent not in ACCENTS:
        raise Error(f"unknown ACCENT '{accent}' ({', '.join(ACCENTS)})")
    if scale == "auto":
        width = resolution().partition("x")[0]
        scale = "2" if width.isdigit() and int(width) >= 3000 else "1"
    if scale not in ("1", "2"):
        raise Error("SCALE must be auto, 1 or 2")
    n = int(scale)
    conf = folder / "refind.conf"
    backup = Path(f"{conf}.bak-before-moderne")
    if not backup.is_file():
        shutil.copy(conf, backup)
    theme = folder / "themes/moderne"
    (theme / "icons").mkdir(parents=True, exist_ok=True)
    for icon in sorted((source / "icons").glob("*.png")):
        shutil.copy(icon, theme / "icons")
    shutil.copy(source / f"background-{n}x.png", theme / "background.png")
    for size in ("big", "small"):
        shutil.copy(source / "accent" / accent / f"selection-{size}-{n}x.png", theme / f"selection-{size}.png")
    shutil.copy(source / f"font-{22 * n}.png", theme / "font.png")
    (theme / "theme.conf").write_text(f"""banner themes/moderne/background.png
banner_scale fillscreen
selection_big themes/moderne/selection-big.png
selection_small themes/moderne/selection-small.png
icons_dir themes/moderne/icons
big_icon_size {128 * n}
small_icon_size {48 * n}
font themes/moderne/font.png
hideui badges,hints
showtools about,reboot,shutdown,firmware
timeout {timeout}
""")
    drop_include(conf)
    with conf.open("a") as out:
        out.write(INCLUDE + "\n")
    print(f"rEFInd theme installed in {theme} (scale {n}x, accent {accent}).")
    print(f"Backup of your rEFInd settings: {backup}")


def main(args):
    parser = argparse.ArgumentParser(prog="moderne-boot refind")
    parser.add_argument("--uninstall", action="store_true")
    parser.add_argument("--accent", default=os.environ.get("ACCENT", "violet"))
    parser.add_argument("--scale", default=os.environ.get("SCALE", "auto"))
    parser.add_argument("--timeout", default=os.environ.get("TIMEOUT", "10"))
    options = parser.parse_args(args)
    if not os.environ.get("REFIND_DIR") and os.geteuid() != 0:
        raise Error("run as root: sudo moderne-boot refind")
    folder = find_dir()
    if not folder or not (folder / "refind.conf").is_file():
        raise Error("rEFInd not found. Install it first:\n  sudo apt install refind      "
                    "(answer Yes to install it on the EFI partition)\nthen run this command again.")
    if options.uninstall:
        uninstall(folder)
    else:
        install(folder, options.accent, options.scale, options.timeout)
    return 0
