import re
import shutil
import subprocess
from pathlib import Path

from .desktop import os_name
from .images import recolor
from .system import remove, warn, which


def splash_background(style, layout, source):
    builtin = source / f"background-{style}.png"
    if builtin.is_file():
        return builtin
    theme = layout.theme_dir / style / "theme.txt"
    if theme.is_file():
        match = re.search(r'^\s*desktop-image\s*:\s*"([^"]+\.png)"', theme.read_text(errors="replace"), re.M | re.I)
        if match and (theme.parent / match.group(1)).is_file():
            return theme.parent / match.group(1)
    return source / "background-moderne.png"


def install(settings, layout, data, theme, activate=True):
    if settings["PLYMOUTH"] != "1":
        return
    themes = Path(layout.prefix or "/") / "usr/share/plymouth/themes"
    if not themes.is_dir():
        warn("Plymouth is not installed: boot splash skipped.")
        return
    source = data / "plymouth"
    target = layout.plymouth
    target.mkdir(parents=True, exist_ok=True)
    fill = "hud" if settings["STYLE"] == "hud" else theme.accent_src
    remove(*target.glob("fill-*.png"))
    for name in ("bullet.png", "entry.png", "track.png", f"fill-{fill}.png", "moderne.plymouth"):
        shutil.copy(source / name, target)
    if theme.accent_hex and settings["STYLE"] != "hud":
        (target / f"fill-{fill}.png").rename(target / "fill-custom.png")
        recolor(target / "fill-custom.png", theme.accent_hex)
        fill = "custom"
    if layout.custom_background.is_file():
        shutil.copy(layout.custom_background, target / "background.png")
    else:
        shutil.copy(splash_background(settings["STYLE"], layout, source), target / "background.png")
    script = (source / "moderne.script.in").read_text()
    script = script.replace("@OS_NAME@", os_name(layout.prefix)).replace("@ACCENT@", fill)
    (target / "moderne.script").write_text(script)
    if not activate:
        return
    default = Path("/usr/share/plymouth/themes/default.plymouth")
    if which("update-alternatives") and default.is_symlink():
        subprocess.run(["update-alternatives", "--install", str(default), "default.plymouth",
                        str(target / "moderne.plymouth"), "200"], check=True)
        subprocess.run(["update-alternatives", "--set", "default.plymouth", str(target / "moderne.plymouth")], check=True)
        subprocess.run(["update-initramfs", "-u"], check=True)
    elif which("plymouth-set-default-theme"):
        subprocess.run(["plymouth-set-default-theme", "-R", "moderne"], check=True)
    else:
        warn(f"could not activate the Plymouth theme automatically (files are in {target}).")


def uninstall(layout, update=True):
    target = layout.plymouth
    if not target.is_dir():
        return
    if update:
        query = subprocess.run(["update-alternatives", "--query", "default.plymouth"], capture_output=True,
                               text=True) if which("update-alternatives") else None
        if query and str(target) in query.stdout:
            subprocess.run(["update-alternatives", "--remove", "default.plymouth", str(target / "moderne.plymouth")])
            subprocess.run(["update-initramfs", "-u"])
        elif which("plymouth-set-default-theme"):
            current = subprocess.run(["plymouth-set-default-theme"], capture_output=True, text=True).stdout.strip()
            if current == "moderne":
                subprocess.run(["plymouth-set-default-theme", "--reset"])
                fallback = subprocess.run(["plymouth-set-default-theme"], capture_output=True, text=True).stdout.strip()
                subprocess.run(["plymouth-set-default-theme", "-R", fallback])
