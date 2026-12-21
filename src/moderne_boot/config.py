import os
import re
from pathlib import Path

KEYS = [
    "THEME_LANG", "STYLE", "COUNTDOWN", "ACCENT", "FONT", "SCALE", "GFXMODE", "BACKGROUND", "TIMEOUT", "REMEMBER",
    "OS_PROBER", "SHORT_NAMES", "POWER_ENTRIES", "RECOVERY", "TUNE", "PLYMOUTH", "TITLE", "HIDE_MENU",
    "MAX_VISIBLE", "SHOW_VERSION", "STYLE_MENU", "SEAMLESS", "ICONS", "PANEL", "DEFAULT_ENTRY", "HIDE_ENTRIES",
    "EDIT_PASSWORD", "ENTRY_NAMES", "ENTRY_ICONS", "PROTECT_ENTRIES",
]

DEFAULTS = {
    "THEME_LANG": "auto", "STYLE": "moderne", "COUNTDOWN": "bar", "ACCENT": "violet", "FONT": "inter",
    "SCALE": "auto", "GFXMODE": "", "BACKGROUND": "", "TIMEOUT": "5", "REMEMBER": "auto", "OS_PROBER": "1",
    "SHORT_NAMES": "1", "POWER_ENTRIES": "1", "RECOVERY": "1", "TUNE": "0", "PLYMOUTH": "1", "TITLE": "",
    "HIDE_MENU": "0", "MAX_VISIBLE": "8", "SHOW_VERSION": "1", "STYLE_MENU": "1", "SEAMLESS": "1",
    "ICONS": "color", "PANEL": "center", "DEFAULT_ENTRY": "", "HIDE_ENTRIES": "", "EDIT_PASSWORD": "0",
    "ENTRY_NAMES": "", "ENTRY_ICONS": "", "PROTECT_ENTRIES": "",
}

STYLES = ["moderne", "light", "sidebar", "hud", "contrast"]
THEMES_DIR = "etc/moderne-boot/themes"
ACCENTS = ["violet", "bleu", "vert", "orange", "rose"]
FONTS = ["inter", "noto", "dejavu"]
LANGS = ["auto", "fr", "en", "es", "de", "it", "pt"]
TOGGLES = ["STYLE_MENU", "SEAMLESS", "POWER_ENTRIES", "OS_PROBER", "SHORT_NAMES", "PLYMOUTH", "SHOW_VERSION",
           "RECOVERY", "TUNE", "HIDE_MENU"]
HEADER = "# moderne-boot settings, written by 'moderne-boot install' and read on the next run"


def themes_dir(prefix=""):
    return Path(prefix or "/") / THEMES_DIR


def external_styles(prefix=""):
    folder = themes_dir(prefix)
    if not folder.is_dir():
        return []
    return sorted(p.name for p in folder.iterdir() if (p / "theme.txt").is_file() and p.name not in STYLES)


def all_styles(prefix=""):
    return STYLES + external_styles(prefix)


def dynamic_background(value):
    return value == "desktop" or bool(value and Path(value).is_dir())


def conf_path(prefix=""):
    return Path(f"{prefix}/etc/moderne-boot.conf")


def read_file(path):
    values = {}
    path = Path(path)
    if not path.is_file():
        return values
    for line in path.read_text().splitlines():
        key, sep, value = line.partition("=")
        if sep and key in DEFAULTS and not line.startswith("#"):
            values[key] = value
    return values


def load(prefix="", environ=None, overrides=None):
    environ = os.environ if environ is None else environ
    stored = read_file(conf_path(prefix))
    settings = {}
    for key in KEYS:
        if overrides and key in overrides:
            value = overrides[key]
        elif key in environ:
            value = environ[key]
        else:
            value = stored.get(key, "")
        settings[key] = value or DEFAULTS[key]
    return settings


def dump(settings, header=HEADER):
    lines = [header] + [f"{key}={settings[key].replace(chr(10), ' ')}" for key in KEYS]
    return "\n".join(lines) + "\n"


def save(settings, prefix=""):
    path = conf_path(prefix)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump(settings))


def validate(settings, data_dir, prefix=""):
    errors = []
    if settings["SCALE"] not in ("auto", "1", "2"):
        errors.append("SCALE must be auto, 1 or 2")
    if settings["STYLE"] not in all_styles(prefix):
        errors.append(f"unknown STYLE '{settings['STYLE']}' ({', '.join(all_styles(prefix))})")
    protect = settings["PROTECT_ENTRIES"].replace(",", " ").split()
    unknown = [w for w in protect if w not in ("recovery", "firmware", "memtest", "windows", "advanced")]
    if unknown:
        errors.append(f"PROTECT_ENTRIES: unknown '{unknown[0]}' (recovery, firmware, memtest, windows, advanced)")
    if not settings["TIMEOUT"].isdigit():
        errors.append("TIMEOUT must be a number of seconds")
    if not settings["MAX_VISIBLE"].isdigit() or not 1 <= int(settings["MAX_VISIBLE"]) <= 30:
        errors.append("MAX_VISIBLE must be between 1 and 30")
    if settings["ICONS"] not in ("color", "mono"):
        errors.append("ICONS must be color or mono")
    if settings["PANEL"] not in ("left", "center", "right"):
        errors.append("PANEL must be left, center or right")
    if settings["COUNTDOWN"] not in ("bar", "ring"):
        errors.append("COUNTDOWN must be bar or ring")
    if not re.fullmatch(r"[a-z0-9-]+", settings["FONT"]) or not (data_dir / "grub" / "fonts" / settings["FONT"]).is_dir():
        errors.append(f"unknown FONT '{settings['FONT']}' (inter, noto, dejavu)")
    if settings["THEME_LANG"] not in ("auto", "en", "fr", "es", "de", "it", "pt"):
        errors.append("THEME_LANG must be auto, en, fr, es, de, it or pt")
    # Empty is the default: the installer fills in the detected resolution after this check.
    if settings["GFXMODE"] and not re.fullmatch(r"auto|[0-9]+x[0-9]+(x[0-9]+)?(,[0-9]+x[0-9]+(x[0-9]+)?)*(,auto)?", settings["GFXMODE"]):
        errors.append("GFXMODE must look like 1920x1080 or auto")
    if any(c in settings["TITLE"] for c in '"\\\n'):
        errors.append("TITLE cannot contain double quotes or backslashes")
    if settings["REMEMBER"] not in ("auto", "0", "1"):
        errors.append("REMEMBER must be auto, 0 or 1")
    for key in TOGGLES + ["EDIT_PASSWORD"]:
        if settings[key] not in ("0", "1"):
            errors.append(f"{key} must be 0 or 1")
    accent = settings["ACCENT"]
    if accent.startswith("#") and not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        errors.append("ACCENT color must look like #3584e4")
    return errors
