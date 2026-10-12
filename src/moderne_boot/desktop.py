import glob
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

from .i18n import shell_value
from .system import as_user, home_of, target_user, which

DISTRO_ACCENTS = {
    "ubuntu": "orange", "kubuntu": "bleu", "fedora": "bleu", "debian": "rose", "linuxmint": "vert",
    "manjaro": "vert", "opensuse": "vert", "opensuse-tumbleweed": "vert", "opensuse-leap": "vert",
    "pop": "bleu", "arch": "bleu", "endeavouros": "violet", "elementary": "bleu", "zorin": "bleu",
    "kali": "bleu",
}


def user_output(user, command):
    try:
        return subprocess.run(as_user(user, command), capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""


def wallpaper():
    user = target_user()
    if not user:
        return ""
    home = home_of(user) or Path("/nonexistent")
    uri = ""
    if which("gsettings"):
        for key in ("picture-uri-dark", "picture-uri"):
            uri = user_output(user, ["gsettings", "get", "org.gnome.desktop.background", key]).replace("'", "")
            if uri:
                break
    plasma = home / ".config/plasma-org.kde.plasma.desktop-appletsrc"
    if not uri and plasma.is_file():
        match = re.search(r"^Image=(.*)$", plasma.read_text(errors="replace"), re.M)
        uri = match.group(1) if match else ""
    if not uri and which("xfconf-query"):
        keys = user_output(user, ["xfconf-query", "-c", "xfce4-desktop", "-l"]).splitlines()
        key = next((k for k in keys if k.endswith("last-image")), "")
        if key:
            uri = user_output(user, ["xfconf-query", "-c", "xfce4-desktop", "-p", key])
    path = unquote(uri[7:] if uri.startswith("file://") else uri)
    if path.endswith(".xml") and Path(path).is_file():
        match = re.search(r"<file>([^<]*)</file>", Path(path).read_text(errors="replace"))
        path = match.group(1) if match else ""
    return path if path and Path(path).is_file() else ""


def distro_accent(prefix=""):
    release = Path(prefix or "/") / "etc/os-release"
    ids = (shell_value(release, "ID") or "").split() + (shell_value(release, "ID_LIKE") or "").split()
    return next((DISTRO_ACCENTS[i] for i in ids if i in DISTRO_ACCENTS), "violet")


def os_name(prefix=""):
    return shell_value(Path(prefix or "/") / "etc/os-release", "NAME") or "Linux"


def resolution():
    for card in sorted(glob.glob("/sys/class/drm/card*-*/")):
        try:
            if Path(card, "status").read_text().strip() != "connected":
                continue
            modes = Path(card, "modes").read_text().splitlines()
        except OSError:
            continue
        if modes:
            return modes[0]
    return ""
