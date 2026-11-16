import shutil
import subprocess
from pathlib import Path

from . import bundle
from .resources import archive
from .system import remove, target_user, which

PACKAGED = Path("/usr/bin/moderne-boot")
DESKTOP = """[Desktop Entry]
Type=Application
Name=Moderne Boot
Comment=Configure the GRUB boot menu theme
Exec=moderne-boot gui
Icon=preferences-desktop-theme
Terminal=false
Categories=Settings;System;
"""
LEGACY_LINKS = ("moderne-boot-gui", "moderne-boot-test")
APT_HOOK = "etc/apt/apt.conf.d/99moderne-boot"
PACMAN_HOOK = "etc/pacman.d/hooks/moderne-boot.hook"
BASH_COMPLETION = "usr/local/share/bash-completion/completions/moderne-boot"
ZSH_COMPLETION = "usr/local/share/zsh/site-functions/_moderne-boot"


def root(prefix):
    return Path(prefix or "/")


def packaged():
    return PACKAGED.is_file()


def binary(prefix=""):
    return PACKAGED if packaged() else root(prefix) / "usr/local/bin/moderne-boot"


def remove_legacy(prefix):
    for name in LEGACY_LINKS:
        remove(root(prefix) / "usr/local/bin" / name)
    old = root(prefix) / "usr/local/share/moderne-boot"
    if (old / "install.sh").is_file():
        shutil.rmtree(old)


def install(prefix=""):
    if packaged():
        return
    target = root(prefix) / "usr/local/bin/moderne-boot"
    remove_legacy(prefix)
    if target.is_symlink():
        target.unlink()
    source = archive()
    if source and source != target.resolve():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source, target)
        target.chmod(0o755)
    elif not source:
        bundle.build(target)
    applications = root(prefix) / "usr/local/share/applications"
    applications.mkdir(parents=True, exist_ok=True)
    (applications / "moderne-boot.desktop").write_text(DESKTOP)
    from .completion import BASH, ZSH
    for name, text in ((BASH_COMPLETION, BASH), (ZSH_COMPLETION, ZSH)):
        path = root(prefix) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


def uninstall(prefix=""):
    remove(root(prefix) / "usr/local/share/applications/moderne-boot.desktop")
    remove(root(prefix) / BASH_COMPLETION, root(prefix) / ZSH_COMPLETION)
    remove_legacy(prefix)
    if not packaged():
        remove(root(prefix) / "usr/local/bin/moderne-boot")


def systemctl(*args):
    if which("systemctl"):
        subprocess.run(["systemctl", *args], capture_output=True)


def disable_sync(layout):
    if not layout.sync_unit.is_file():
        return
    if not layout.prefix:
        systemctl("disable", "--now", "moderne-boot-sync.service")
    layout.sync_unit.unlink()


def setup_sync(settings, layout, install_app):
    from .config import dynamic_background
    if not dynamic_background(settings["BACKGROUND"]):
        remove(layout.signature)
        disable_sync(layout)
        return
    if not (install_app or packaged()) or not layout.sync_unit.parent.is_dir():
        return
    user = target_user()
    if not user:
        return
    exe = "/usr/bin/moderne-boot" if packaged() else "/usr/local/bin/moderne-boot"
    layout.sync_unit.write_text(f"""[Unit]
Description=Moderne Boot: follow the desktop wallpaper or rotate the boot menu background
After=local-fs.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/true
ExecStop={exe} sync --user {user}
TimeoutStopSec=90

[Install]
WantedBy=multi-user.target
""")
    if not layout.prefix:
        systemctl("daemon-reload")
        systemctl("enable", "--now", "moderne-boot-sync.service")


def install_hooks(prefix, install_app):
    if not (install_app or packaged()):
        return
    exe = "/usr/bin/moderne-boot" if packaged() else "/usr/local/bin/moderne-boot"
    apt = root(prefix) / APT_HOOK
    if apt.parent.is_dir():
        apt.write_text(f'DPkg::Post-Invoke {{ "if [ -x {exe} ]; then {exe} repair --quiet || true; fi"; }};\n')
    pacman = root(prefix) / PACMAN_HOOK
    if (root(prefix) / "etc/pacman.d").is_dir():
        pacman.parent.mkdir(parents=True, exist_ok=True)
        pacman.write_text(f"""[Trigger]
Operation = Install
Operation = Upgrade
Type = Package
Target = grub

[Action]
Description = Keeping the Moderne boot menu after a GRUB update...
When = PostTransaction
Exec = {exe} repair --quiet
""")


def remove_hooks(prefix=""):
    remove(root(prefix) / APT_HOOK, root(prefix) / PACMAN_HOOK)
