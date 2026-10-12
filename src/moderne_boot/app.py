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


def uninstall(prefix=""):
    remove(root(prefix) / "usr/local/share/applications/moderne-boot.desktop")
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
    if settings["BACKGROUND"] != "desktop":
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
Description=Moderne Boot: follow the desktop wallpaper in the boot menu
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
