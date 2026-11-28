import contextlib
import difflib
import hashlib
import io
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import config, entries
from .system import Layout

COPIED = ["etc/default/grub", "etc/default/grub.bak-before-moderne", "etc/os-release", "etc/default/locale",
          "etc/locale.conf", "etc/moderne-boot.conf", "etc/moderne-boot.disabled", "etc/moderne-boot/themes",
          "var/lib/moderne-boot", "etc/systemd/system/moderne-boot-sync.service", "etc/apt/apt.conf.d/99moderne-boot",
          "etc/pacman.d/hooks/moderne-boot.hook", "usr/local/share/applications/moderne-boot.desktop",
          "usr/local/share/applications/io.github.ibrahimdans.ModerneBoot.desktop",
          "usr/local/share/icons/hicolor/scalable/apps/io.github.ibrahimdans.ModerneBoot.svg",
          "usr/local/share/bash-completion/completions/moderne-boot", "usr/local/share/zsh/site-functions/_moderne-boot"]
DIRS = ["usr/share/plymouth/themes", "etc/systemd/system", "etc/apt/apt.conf.d", "etc/pacman.d"]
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


def describe(prefix, name, old, new):
    path = f"{prefix}/{name}"
    if old is None:
        return f"  create  {path}"
    if new is None:
        return f"  delete  {path}"
    if old[1] == new[1] and old[0] & 0o111 and not new[0] & 0o111:
        return f"  disable {path}  (made non-executable, replaced by {Path(path).name}.moderne)"
    if old[1] == new[1] and new[0] & 0o111 and not old[0] & 0o111:
        return f"  enable  {path}"
    return f"  modify  {path}"


def extras(action, root, prefix, settings):
    layout = Layout(str(root))
    lines = [f"  run {layout.tool('mkconfig')} -o {prefix}/{layout.grub_dir.relative_to(root)}/grub.cfg"]
    plymouth = (root / "usr/share/plymouth/themes").is_dir()
    if action == "uninstall":
        if plymouth:
            lines.append("  give the Plymouth splash back to the distribution theme")
        if (Path(prefix or "/") / "usr/local/bin/moderne-boot").is_file():
            lines.append("  remove /usr/local/bin/moderne-boot")
        return lines
    if settings["PLYMOUTH"] == "1" and plymouth:
        lines.append("  make Moderne the default Plymouth theme and rebuild the initramfs")
    if os.environ.get("INSTALL_APP", "1") == "1":
        lines.append("  copy moderne-boot to /usr/local/bin and add it to the applications menu")
        if (root / "etc/apt").is_dir() or (root / "etc/pacman.d").is_dir():
            lines.append("  add a package manager hook that keeps the theme after GRUB updates")
    if settings["BACKGROUND"] == "desktop":
        lines.append("  enable moderne-boot-sync.service to follow the desktop wallpaper")
    elif settings["BACKGROUND"] and Path(settings["BACKGROUND"]).is_dir():
        lines.append("  enable moderne-boot-sync.service to show the next image of the folder at each boot")
    return lines


def report(action, source, root, before, after, old_text, settings, words, log):
    prefix = "" if str(source) == "/" else str(source)
    layout = Layout(str(root))
    groups = {str(layout.theme_dir.relative_to(root)): "GRUB theme", str(layout.plymouth.relative_to(root)): "Plymouth theme",
              "var/lib/moderne-boot": "history"}
    lines = ["Dry run: nothing was changed on this system.", ""]
    skipped = ("Theme installed:", "Backup of", "Settings manager:")
    if log.strip():
        lines += [line.replace(str(root), prefix) for line in log.strip().splitlines() if not line.startswith(skipped)]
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
        else:
            changes.append(describe(prefix, name, old, new))
    for folder, names in grouped.items():
        if not names:
            continue
        if all(name not in after for name in names):
            changes.append(f"  remove  {prefix}/{folder}/  ({groups[folder]}, {len(names)} files)")
        else:
            present = [name for name in names if name in after]
            changes.append(f"  install {prefix}/{folder}/  ({groups[folder]}, {len(names)} files, {size(root, present)})")
    lines += ["Files:"] + (changes or ["  (no change)"])
    for name in SHOWN_DIFFS:
        if before.get(name) != after.get(name) and (name in after or name in before):
            diff = list(difflib.unified_diff(old_text.get(name, []), text(root / name), f"{prefix}/{name}",
                                             f"{prefix}/{name} (after)"))
            if diff:
                lines += ["", *[line.rstrip("\n") for line in diff]]
    if action == "install":
        menu = menu_preview(root, settings, words)
        if menu:
            lines += ["", "Boot menu after install:"] + [f"  {title}" for title in menu]
    lines += ["", f"A real {action} would then also:"] + extras(action, root, prefix, settings)
    return "\n".join(lines)


def run(source="", overrides=None, action="install"):
    from .installer import Installer, uninstall
    source = Path(source or "/")
    if action == "uninstall" and not config.conf_path("" if str(source) == "/" else str(source)).is_file():
        print("moderne-boot is not installed: nothing to remove.")
        return
    saved = {key: os.environ.get(key) for key in PRESET}
    with tempfile.TemporaryDirectory(prefix="moderne-boot-dry-") as tmp:
        root = Path(tmp) / "root"
        root.mkdir()
        mirror(source, root)
        before = manifest(root)
        old_text = {name: text(root / name) for name in SHOWN_DIFFS if name in before}
        os.environ.update(PRESET)
        buffer = io.StringIO()
        settings = words = None
        try:
            with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
                if action == "uninstall":
                    uninstall(str(root))
                else:
                    installer = Installer(str(root), overrides)
                    installer.install()
                    settings, words = installer.settings, installer.words
        finally:
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
        after = manifest(root)
        print(report(action, source, root, before, after, old_text, settings, words, buffer.getvalue()))
