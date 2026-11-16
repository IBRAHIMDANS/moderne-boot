import time
from pathlib import Path

from . import config

STATE = "var/lib/moderne-boot"
KEEP = 10
IMAGES = (".png", ".jpg", ".jpeg", ".webp")


def state_dir(prefix=""):
    return Path(prefix or "/") / STATE


def history_dir(prefix=""):
    return state_dir(prefix) / "history"


def record(prefix, old_text):
    if not old_text:
        return None
    folder = history_dir(prefix)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = folder / f"{stamp}.conf"
    n = 1
    while path.exists():
        n += 1
        path = folder / f"{stamp}-{n}.conf"
    path.write_text(old_text)
    for old in history(prefix)[KEEP:]:
        old.unlink()
    return path


def history(prefix=""):
    folder = history_dir(prefix)
    if not folder.is_dir():
        return []
    return sorted(folder.glob("*.conf"), reverse=True)


def describe(path):
    values = config.read_file(path)
    stamp = path.stem[:15]
    when = f"{stamp[0:4]}-{stamp[4:6]}-{stamp[6:8]} {stamp[9:11]}:{stamp[11:13]}"
    keys = ("STYLE", "ACCENT", "FONT", "COUNTDOWN")
    return when, "  ".join(f"{key.lower()}={values.get(key) or config.DEFAULTS[key]}" for key in keys)


def background_images(folder):
    return sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in IMAGES and p.is_file())


def rotate(prefix, folder, advance):
    images = background_images(folder)
    if not images:
        return ""
    path = state_dir(prefix) / "rotation"
    try:
        index = int(path.read_text())
    except (OSError, ValueError):
        index = 0
    if advance:
        index = (index + 1) % len(images)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{index}\n")
    return str(images[index % len(images)])
