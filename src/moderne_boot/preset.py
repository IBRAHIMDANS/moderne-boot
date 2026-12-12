import base64
import json
import zlib
from . import config
from .system import Error

PREFIX = "mb1:"
PRIVATE = ("DEFAULT_ENTRY", "EDIT_PASSWORD", "ENTRY_NAMES", "ENTRY_ICONS", "GFXMODE")


def shareable(settings):
    values = {}
    for key in config.KEYS:
        value = settings[key]
        if key in PRIVATE or value == config.DEFAULTS[key]:
            continue
        if key == "BACKGROUND" and value != "desktop":
            continue
        values[key] = value
    return values


def encode(settings):
    raw = json.dumps(shareable(settings), separators=(",", ":"), sort_keys=True).encode()
    return PREFIX + base64.urlsafe_b64encode(zlib.compress(raw, 9)).decode().rstrip("=")


def decode(code):
    code = code.strip()
    if not code.startswith(PREFIX):
        raise Error("not a moderne-boot code (it starts with mb1:)")
    body = code[len(PREFIX):]
    try:
        values = json.loads(zlib.decompress(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))))
    except (ValueError, zlib.error) as error:
        raise Error(f"damaged code: {error}") from None
    if not isinstance(values, dict):
        raise Error("damaged code")
    values = {key: str(value) for key, value in values.items() if key in config.DEFAULTS and key not in PRIVATE}
    if values.get("BACKGROUND", "desktop") != "desktop":
        del values["BACKGROUND"]
    return values


def export(prefix=""):
    settings = config.load(prefix, environ={})
    print(encode(settings))
    return 0


def describe(values):
    return "\n".join(f"  {key}={value}" for key, value in sorted(values.items())) or "  (default settings)"


def import_code(code, prefix="", dry_run=False):
    values = decode(code)
    print("Settings from this code:\n" + describe(values))
    base = {key: config.DEFAULTS[key] for key in config.KEYS if key not in PRIVATE}
    current = config.load(prefix, environ={})
    overrides = {**base, "BACKGROUND": current["BACKGROUND"], **{key: current[key] for key in PRIVATE}, **values}
    if dry_run:
        from .dryrun import run
        run(prefix, overrides)
    else:
        from .installer import Installer
        Installer(prefix, overrides).install()
    return 0
