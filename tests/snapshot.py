import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "root"
GOLDEN = ROOT / "tests" / "golden"
HASH = "grub.pbkdf2.sha512.10000.0A1B2C3D4E5F.6A7B8C9D0E1F"
WINDOWS = "/dev/sda1@/EFI/Microsoft/Boot/bootmgfw.efi:Windows Boot Manager:Windows:efi"

COMMON = {
    "NO_UPDATE": "1", "INSTALL_APP": "0", "GFXMODE": "1920x1080", "SCALE": "1",
    "BOOT_STORAGE": "plain", "OS_PROBER_OUTPUT": "", "SUDO_USER": "", "PKEXEC_UID": "",
}

SCENARIOS = {
    "defaults": {"THEME_LANG": "en", "OS_PROBER_OUTPUT": WINDOWS, "OS_PROBER_UUID": "1234-ABCD"},
    "custom": {
        "THEME_LANG": "fr", "STYLE": "light", "PANEL": "left", "COUNTDOWN": "ring", "ICONS": "mono",
        "HIDE_ENTRIES": "memtest advanced", "EDIT_PASSWORD": "1", "EDIT_PASSWORD_HASH": HASH,
        "DEFAULT_ENTRY": "Ubuntu", "ACCENT": "#ff3366", "TITLE": "Bonjour | & moi", "TIMEOUT": "12",
    },
    "minimal": {
        "THEME_LANG": "de", "STYLE": "hud", "STYLE_MENU": "0", "SHORT_NAMES": "0", "POWER_ENTRIES": "0",
        "RECOVERY": "0", "TUNE": "1", "SEAMLESS": "0", "REMEMBER": "0", "SCALE": "2", "FONT": "dejavu",
        "SHOW_VERSION": "0", "HIDE_ENTRIES": "firmware",
    },
    "background": {"THEME_LANG": "es", "STYLE": "sidebar", "BACKGROUND": str(ROOT / "tests" / "fixtures" / "wallpaper.png"),
                   "ACCENT": "wallpaper", "OS_PROBER": "0"},
}


def pixels(path):
    from PIL import Image
    with Image.open(path) as img:
        img = img.convert("RGBA")
        return f"{img.size}:{hashlib.sha256(img.tobytes()).hexdigest()}"


def pf2(path):
    # The PF2 header (name, size, metrics) and the list of characters, without the
    # glyph bitmaps: those come from FreeType through grub-mkfont and change with its
    # version (GRUB 2.12 and 2.14 differ by a few bytes on large sizes), which also
    # moves the bitmap offsets stored in the character index.
    data = path.read_bytes()
    digest, i = hashlib.sha256(), 0
    while i + 8 <= len(data):
        name, length = data[i:i + 4], int.from_bytes(data[i + 4:i + 8], "big")
        if name == b"DATA":
            break
        body = data[i + 8:i + 8 + length]
        if name == b"CHIX":  # 9-byte entries: code point (4), flags (1), offset (4)
            body = b"".join(body[j:j + 5] for j in range(0, len(body), 9))
        digest.update(name + body)
        i += 8 + length
    return f"pf2:{digest.hexdigest()}"


def manifest(root):
    result = {}
    for path in sorted(root.rglob("*")):
        rel = str(path.relative_to(root))
        mode = oct(path.stat().st_mode & 0o700)
        if path.is_dir():
            result[rel] = [mode, "dir"]
        elif path.suffix == ".png":
            result[rel] = [mode, pixels(path)]
        elif path.suffix == ".pf2":
            result[rel] = [mode, pf2(path)]
        else:
            data = path.read_bytes()
            try:
                text = data.decode()
            except UnicodeDecodeError:
                result[rel] = [mode, hashlib.sha256(data).hexdigest()]
                continue
            text = text.replace(str(root), "<root>").replace(str(ROOT), "<project>")
            text = re.sub(r"GRUB \d+\.\d+", "GRUB X", text)
            result[rel] = [mode, hashlib.sha256(text.encode()).hexdigest()]
    return result


def run(command, root, env):
    full = {**os.environ, **COMMON, **env, "PREFIX": str(root)}
    for key in ("STYLE", "ACCENT", "FONT", "BACKGROUND", "TITLE", "THEME_LANG"):
        if key not in env:
            full.pop(key, None)
    proc = subprocess.run(command, env=full, capture_output=True, text=True)
    if proc.returncode:
        raise RuntimeError(f"{command} failed:\n{proc.stdout}\n{proc.stderr}")
    return proc.stdout


def scenario(name, install, uninstall):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "root"
        shutil.copytree(FIXTURE, root, symlinks=True)
        before = manifest(root)
        run(install, root, SCENARIOS[name])
        installed = manifest(root)
        run(uninstall, root, {})
        after = manifest(root)
    return installed, before, after


def write(install, uninstall):
    GOLDEN.mkdir(exist_ok=True)
    for name in SCENARIOS:
        installed, before, after = scenario(name, install, uninstall)
        if before != after:
            raise SystemExit(f"{name}: uninstall did not restore the fixture")
        (GOLDEN / f"{name}.json").write_text(json.dumps(installed, indent=1, sort_keys=True) + "\n")
        print(name, len(installed))


PYTHON = [sys.executable, "-c", f"import sys; sys.path.insert(0, {str(ROOT / 'src')!r}); from moderne_boot.cli import main; main()"]
INSTALL = [*PYTHON, "install"]
UNINSTALL = [*PYTHON, "uninstall"]


if __name__ == "__main__":
    write(INSTALL, UNINSTALL)
