import contextlib
import difflib
import hashlib
import io
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import entries
from .system import Layout

COPIED = ["etc/default/grub", "etc/default/grub.bak-before-moderne", "etc/os-release", "etc/default/locale",
          "etc/locale.conf", "etc/moderne-boot.conf", "etc/moderne-boot.disabled"]
DIRS = ["usr/share/plymouth/themes", "etc/systemd/system"]
SHOWN_DIFFS = ("etc/default/grub", "etc/moderne-boot.conf")
ADDED_SCRIPTS = ("05_moderne_style", "25_moderne_windows", "41_moderne_styles", "42_moderne_power")
PRESET = {"NO_UPDATE": "1", "INSTALL_APP": "0"}


def copy(source, target, name):
    src = source / name
    if not src.exists() or not os.access(src, os.R_OK):
        return
    dst = target / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        shutil.copytree(src, dst, symlinks=True)
    else:
        shutil.copy2(src, dst)


def mirror(source, target):
    for name in COPIED:
        copy(source, target, name)
    for name in DIRS:
        if (source / name).is_dir():
            (target / name).mkdir(parents=True, exist_ok=True)
    grubd = source / "etc/grub.d"
    (target / "etc/grub.d").mkdir(parents=True, exist_ok=True)
    if grubd.is_dir():
        for script in sorted(grubd.iterdir()):
            if script.is_file() and os.access(script, os.R_OK):
                shutil.copy2(script, target / "etc/grub.d" / script.name)
    layout = Layout(str(source))
    grub_dir = layout.grub_dir.relative_to(source)
    (target / grub_dir).mkdir(parents=True, exist_ok=True)
    copy(source, target, str(grub_dir / "grub.cfg"))
    copy(source, target, str(layout.theme_dir.relative_to(source)))
    copy(source, target, str(layout.plymouth.relative_to(source)))


def manifest(root):
    result = {}
    for path in root.rglob("*"):
        if path.is_file():
            result[str(path.relative_to(root))] = (path.stat().st_mode & 0o777, hashlib.sha256(path.read_bytes()).hexdigest())
    return result


def size(root, names):
    total = sum((root / name).stat().st_size for name in names)
    return f"{total / 1048576:.1f} MB" if total >= 1048576 else f"{total // 1024} KB"


def text(path):
    try:
        return path.read_text().splitlines(keepends=True)
    except (OSError, UnicodeDecodeError):
        return []


def script_output(path):
    if not os.access(path, os.X_OK):
        return ""
    return subprocess.run(["sh", str(path)], capture_output=True, text=True).stdout


def menu_preview(root, settings, words):
    layout = Layout(str(root))
    cfg = layout.grub_dir / "grub.cfg"
    if not cfg.is_file():
        return []
    current = entries.filter_text(cfg.read_text(errors="replace"), settings, words)
    added = "".join(script_output(layout.grubd / name) for name in ADDED_SCRIPTS)
    tops = list(dict.fromkeys(title.split(">")[0] for title in entries.list_entries(added)))
    return entries.list_entries(current) + tops


def report(source, root, before, after, old_text, settings, words, log):
    prefix = "" if str(source) == "/" else str(source)
    layout = Layout(str(root))
    groups = {str(layout.theme_dir.relative_to(root)): "GRUB theme", str(layout.plymouth.relative_to(root)): "Plymouth theme"}
    lines = ["Dry run: nothing was changed on this system.", ""]
    if log.strip():
        lines += [line.replace(str(root), prefix) for line in log.strip().splitlines() if not line.startswith(("Theme installed:", "Backup of"))]
        lines.append("")
    grouped = {folder: [] for folder in groups}
    changes = []
    for name in sorted(set(before) | set(after)):
        old, new = before.get(name), after.get(name)
        if old == new:
            continue
        folder = next((f for f in groups if name.startswith(f + "/")), None)
        if folder:
            grouped[folder].append(name)
            continue
        path = f"{prefix}/{name}"
        if old is None:
            changes.append(f"  create  {path}")
        elif new is None:
            changes.append(f"  delete  {path}")
        elif old[1] == new[1] and old[0] & 0o111 and not new[0] & 0o111:
            changes.append(f"  disable {path}  (made non-executable, replaced by {Path(path).name}.moderne)")
        elif old[1] == new[1] and new[0] & 0o111 and not old[0] & 0o111:
            changes.append(f"  enable  {path}")
        else:
            changes.append(f"  modify  {path}")
    for folder, names in grouped.items():
        if names:
            changes.append(f"  install {prefix}/{folder}/  ({groups[folder]}, {len(names)} files, {size(root, [n for n in names if n in after])})")
    lines += ["Files:"] + (changes or ["  (no change)"])
    for name in SHOWN_DIFFS:
        if before.get(name) != after.get(name) and name in after:
            diff = list(difflib.unified_diff(old_text.get(name, []), text(root / name), f"{prefix}/{name}",
                                             f"{prefix}/{name} (after)"))
            if diff:
                lines += ["", *[line.rstrip("\n") for line in diff]]
    menu = menu_preview(root, settings, words)
    if menu:
        lines += ["", "Boot menu after install:"] + [f"  {title}" for title in menu]
    lines += ["", "A real install would then also:", f"  run {layout.tool('mkconfig')} -o {prefix}/{layout.grub_dir.relative_to(root)}/grub.cfg"]
    if settings["PLYMOUTH"] == "1" and (root / "usr/share/plymouth/themes").is_dir():
        lines.append("  make Moderne the default Plymouth theme and rebuild the initramfs")
    if os.environ.get("INSTALL_APP", "1") == "1":
        lines.append("  copy moderne-boot to /usr/local/bin and add it to the applications menu")
    if settings["BACKGROUND"] == "desktop":
        lines.append("  enable moderne-boot-sync.service to follow the desktop wallpaper")
    return "\n".join(lines)


def run(source="", overrides=None):
    from .installer import Installer
    source = Path(source or "/")
    saved = {key: os.environ.get(key) for key in PRESET}
    with tempfile.TemporaryDirectory(prefix="moderne-boot-dry-") as tmp:
        root = Path(tmp) / "root"
        root.mkdir()
        mirror(source, root)
        before = manifest(root)
        old_text = {name: text(root / name) for name in SHOWN_DIFFS if name in before}
        os.environ.update(PRESET)
        buffer = io.StringIO()
        try:
            installer = Installer(str(root), overrides)
            with contextlib.redirect_stdout(buffer):
                installer.install()
        finally:
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
        after = manifest(root)
        print(report(source, root, before, after, old_text, installer.settings, installer.words, buffer.getvalue()))
