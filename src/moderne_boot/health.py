import os
import re
import shutil
from pathlib import Path

from . import app, config, state
from .i18n import shell_value
from .system import Layout, output, which

OK, WARN, FAIL = "ok", "warn", "fail"
MARKS = {OK: "✓", WARN: "!", FAIL: "✗"}


def installed(layout):
    return config.conf_path(layout.prefix).is_file() and layout.theme_dir.is_dir()


def drift(layout):
    problems = []
    if not layout.theme_dir.is_dir():
        problems.append("theme folder missing")
    theme = shell_value(layout.cfg, "GRUB_THEME") or ""
    if "/themes/Moderne/" not in theme:
        problems.append("GRUB_THEME no longer points to the Moderne theme")
    if layout.state.is_file():
        for name in layout.state.read_text().split():
            script = layout.grubd / name
            if script.is_file() and os.access(script, os.X_OK):
                problems.append(f"{name} was made executable again (GRUB update)")
    return problems


def repair(prefix="", quiet=False):
    layout = Layout(prefix)
    if not config.conf_path(prefix).is_file():
        if not quiet:
            print("moderne-boot is not installed: nothing to repair.")
        return 0
    problems = drift(layout)
    if not problems:
        if not quiet:
            print("Everything is in place: nothing to repair.")
        return 0
    print("moderne-boot: " + "; ".join(problems) + ". Applying the theme again.")
    from .installer import Installer
    Installer(prefix).install()
    return 0


def status(prefix=""):
    layout = Layout(prefix)
    if not installed(layout):
        print("moderne-boot is not installed. Preview it with: moderne-boot install --dry-run")
        return 1
    settings = config.load(prefix, environ={})
    conf = config.conf_path(prefix)
    when = Path(conf).stat().st_mtime
    import time
    print(f"Installed      {time.strftime('%Y-%m-%d %H:%M', time.localtime(when))}")
    for key in ("STYLE", "ACCENT", "FONT", "COUNTDOWN", "THEME_LANG", "BACKGROUND", "DEFAULT_ENTRY", "HIDE_ENTRIES"):
        print(f"{key.lower():<15}{settings[key] or '-'}")
    problems = drift(layout)
    print(f"{'health':<15}{'ok' if not problems else '; '.join(problems) + '  (fix: sudo moderne-boot repair)'}")
    hooks = [name for name in (app.APT_HOOK, app.PACMAN_HOOK) if (Path(prefix or "/") / name).is_file()]
    print(f"{'auto repair':<15}{'on' if hooks else 'off'}")
    print(f"{'background sync':<15}{'on' if layout.sync_unit.is_file() else 'off'}")
    print(f"{'history':<15}{len(state.history(prefix))} previous settings (moderne-boot history)")
    grubenv = layout.grub_dir / "grubenv"
    if grubenv.is_file():
        match = re.search(r"^next_entry=(.+)$", grubenv.read_text(errors="replace"), re.M)
        if match:
            print(f"{'next boot':<15}{match.group(1)} (once, cancel: sudo moderne-boot reboot --cancel)")
    if not prefix:
        line = boot_time()
        if line:
            print(f"{'last boot':<15}{line}")
    return 0


def boot_time():
    text = output(["systemd-analyze"]) if which("systemd-analyze") else ""
    parts = dict((name, float(value)) for value, name in re.findall(r"([0-9.]+)s \((\w+)\)", text.split("=")[0]))
    if "loader" not in parts:
        return ""
    names = {"firmware": "firmware", "loader": "GRUB", "kernel": "kernel", "initrd": "initrd", "userspace": "system"}
    line = " · ".join(f"{names.get(k, k)} {v:.1f}s" for k, v in parts.items())
    total = re.search(r"= ([0-9.]+)s", text)
    return line + (f" = {float(total.group(1)):.1f}s" if total else "")


def theme_files(theme):
    folder = theme.parent
    found = re.findall(r'(?:desktop-image|file|\w+_style)\s*[:=]\s*"([^"]+\.png)"', theme.read_text(errors="replace"))
    return [value for value in dict.fromkeys(found) if not list(folder.glob(value))]


def boot_space(root):
    boot = root / "boot"
    if not boot.is_dir():
        return []
    results = []
    free = shutil.disk_usage(boot).free // 2**20
    if free < 100:
        results.append((FAIL, f"/boot has only {free} MB free: kernel updates will fail (remove old kernels)"))
    elif free < 300:
        results.append((WARN, f"/boot has {free} MB free: remove old kernels soon"))
    kernels = len(list(boot.glob("vmlinuz-*")))
    if kernels > 3:
        results.append((WARN, f"{kernels} kernels in /boot: the menu is longer than needed (sudo apt autoremove)"))
    return results


def secure_boot():
    for path in Path("/sys/firmware/efi/efivars").glob("SecureBoot-*"):
        try:
            return path.read_bytes()[-1] == 1
        except OSError:
            return None
    return None


def checks(prefix=""):
    layout = Layout(prefix)
    root = Path(prefix or "/")
    results = []
    version = re.search(r"[0-9]+\.[0-9]+[^ \n]*", output([layout.tool("install"), "--version"]))
    results.append((OK, f"GRUB {version.group(0)}") if version else (FAIL, "GRUB tools not found (grub-install)"))
    if not which(layout.tool("mkconfig")):
        results.append((FAIL, f"{layout.tool('mkconfig')} not found"))
    if not layout.cfg.is_file():
        results.append((FAIL, f"{layout.cfg} not found"))
        return results
    efi = Path("/sys/firmware/efi").is_dir()
    results.append((OK, "UEFI boot" if efi else "Legacy BIOS boot"))
    if efi:
        sb = secure_boot()
        if sb is not None:
            results.append((OK, f"Secure Boot {'on' if sb else 'off'} (the GRUB theme works either way)"))
    style = shell_value(layout.cfg, "GRUB_TIMEOUT_STYLE")
    timeout = shell_value(layout.cfg, "GRUB_TIMEOUT")
    if style == "hidden" or timeout == "0":
        results.append((WARN, "the GRUB menu is hidden (GRUB_TIMEOUT_STYLE/GRUB_TIMEOUT): press Esc at boot, or install the theme"))
    if shell_value(layout.cfg, "GRUB_DISABLE_OS_PROBER") != "false" and not (layout.grubd / "25_moderne_windows").is_file():
        results.append((WARN, "os-prober is disabled: other systems (Windows) are not listed"))
    elif not which("os-prober"):
        results.append((WARN, "os-prober is not installed: other systems are not listed (apt install os-prober)"))
    if shell_value(layout.cfg, "GRUB_TERMINAL") == "console":
        results.append((FAIL, "GRUB_TERMINAL=console disables every theme"))
    cfg = layout.grub_dir / "grub.cfg"
    if not os.access(cfg, os.R_OK):
        results.append((WARN, f"cannot read {cfg} (run with sudo for a full check)"))
    if installed(layout):
        theme = shell_value(layout.cfg, "GRUB_THEME") or ""
        target = Path(f"{prefix}{theme}")
        results.append((OK, f"theme file {theme}") if target.is_file() else (FAIL, f"GRUB_THEME points to a missing file: {theme}"))
        if os.access(cfg, os.R_OK) and "themes/Moderne" not in cfg.read_text(errors="replace"):
            results.append((FAIL, "grub.cfg does not use the theme yet: run sudo update-grub"))
        for problem in drift(layout):
            results.append((FAIL, f"{problem}: run sudo moderne-boot repair"))
        hooks = any((root / name).is_file() for name in (app.APT_HOOK, app.PACMAN_HOOK))
        if not hooks and ((root / "etc/apt").is_dir() or (root / "etc/pacman.d").is_dir()):
            results.append((WARN, "no automatic repair after GRUB updates: run sudo moderne-boot install again"))
    else:
        results.append((OK, "moderne-boot not installed yet (preview: moderne-boot install --dry-run)"))
    fstype = output(["findmnt", "-n", "-o", "FSTYPE", "-T", "/boot"]).strip()
    if fstype in ("btrfs", "zfs"):
        results.append((WARN, f"/boot is on {fstype}: GRUB cannot remember the last choice"))
    if not (root / "usr/share/plymouth/themes").is_dir():
        results.append((WARN, "Plymouth is not installed: no themed boot splash"))
    results.extend(boot_space(root))
    line = boot_time() if not prefix else ""
    if line:
        results.append((OK, f"last boot: {line}"))
    style_dir = config.themes_dir(prefix)
    for theme in sorted(style_dir.glob("*/theme.txt")) if style_dir.is_dir() else []:
        missing = theme_files(theme)
        if missing:
            results.append((WARN, f"imported theme {theme.parent.name} misses {', '.join(missing[:3])}"))
    return results


def doctor(prefix=""):
    results = checks(prefix)
    for level, message in results:
        print(f" {MARKS[level]} {message}")
    failed = sum(level == FAIL for level, _ in results)
    warned = sum(level == WARN for level, _ in results)
    print(f"\n{failed} problem(s), {warned} warning(s).")
    return 1 if failed else 0
