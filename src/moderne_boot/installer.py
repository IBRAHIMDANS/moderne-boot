import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path

from . import app, config, desktop, entries, images, plymouth, state
from .grub import EXTERNAL_MARK, Grub, comment_option, set_option
from .i18n import texts
from .resources import data_dir
from .system import Error, Layout, output, remove, rmdir, target_user, warn, which

TUNE = '"480 440 1 554 1 659 1 880 2"'
HASH_PATTERN = re.compile(r"grub\.pbkdf2\.sha512\.[0-9]+\.[0-9A-F]+\.[0-9A-F]+")


class Theme:
    pass


def env_flag(name, default="0"):
    return os.environ.get(name, default) or default


def can_save_default():
    if "BOOT_STORAGE" in os.environ:
        return os.environ["BOOT_STORAGE"] == "plain"
    fstype = output(["findmnt", "-n", "-o", "FSTYPE", "-T", "/boot"]).strip()
    if not fstype:
        return True
    if fstype in ("btrfs", "zfs"):
        return False
    source = output(["findmnt", "-n", "-o", "SOURCE", "-T", "/boot"]).strip()
    kind = (output(["lsblk", "-n", "-o", "TYPE", source]).splitlines() or [""])[0].strip()
    return not (kind in ("lvm", "crypt", "md") or kind.startswith("raid"))


def version_label(settings, layout):
    if settings["SHOW_VERSION"] != "1":
        return ""
    match = re.search(r"[0-9]+\.[0-9]+", output([layout.tool("install"), "--version"]))
    return f"GRUB {match.group(0)}" if match else ""


def other_systems():
    if "OS_PROBER_OUTPUT" in os.environ:
        return os.environ["OS_PROBER_OUTPUT"], True
    if which("os-prober"):
        return output(["os-prober"]), True
    return "", False


class Installer:
    def __init__(self, prefix="", overrides=None):
        self.prefix = prefix
        self.layout = Layout(prefix)
        self.data = data_dir()
        self.settings = config.load(prefix, overrides=overrides)
        self.saved = dict(self.settings)
        self.words = texts(self.settings["THEME_LANG"], prefix, self.settings["TITLE"])
        self.grub = Grub(self.settings, self.layout, self.data, self.words)
        self.log = []

    def say(self, message=""):
        print(message)

    def resolve(self, sync=False):
        s = self.settings
        theme = Theme()
        self.resolution = desktop.resolution()
        if s["SCALE"] == "auto":
            width = self.resolution.partition("x")[0]
            s["SCALE"] = "2" if width.isdigit() and int(width) >= 3000 else "1"
        errors = config.validate(s, self.data, self.prefix)
        password_hash = os.environ.get("EDIT_PASSWORD_HASH", "")
        if password_hash and not HASH_PATTERN.fullmatch(password_hash):
            errors.append("EDIT_PASSWORD_HASH must come from grub-mkpasswd-pbkdf2")
        if errors:
            raise Error(errors[0])
        theme.scale = int(s["SCALE"])
        if s["BACKGROUND"] == "desktop":
            theme.background_file = desktop.wallpaper()
            if not theme.background_file:
                warn("desktop wallpaper not found: style background kept")
            theme.blur = True
        elif s["BACKGROUND"] and Path(s["BACKGROUND"]).is_dir():
            theme.background_file, theme.blur = state.rotate(self.prefix, s["BACKGROUND"], sync), False
            if not theme.background_file:
                warn(f"no image in {s['BACKGROUND']}: style background kept")
        else:
            theme.background_file, theme.blur = s["BACKGROUND"], False
        accent = s["ACCENT"]
        if accent == "auto":
            accent = desktop.distro_accent(self.prefix)
        elif accent == "wallpaper":
            if theme.background_file:
                accent = images.dominant_color_untrusted(theme.background_file)
            if not accent.startswith("#"):
                accent = desktop.distro_accent(self.prefix)
        theme.accent_hex = ""
        if accent.startswith("#"):
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
                raise Error("ACCENT color must look like #3584e4")
            if not images.can_recolor():
                raise Error("a custom color needs ImageMagick (apt install imagemagick) or Pillow (apt install python3-pil)")
            theme.accent_hex, theme.accent_src = accent, "violet"
        else:
            if not (self.data / "grub" / "accent" / accent).is_dir():
                raise Error(f"unknown ACCENT '{accent}' (auto, wallpaper, violet, bleu, vert, orange, rose or #rrggbb)")
            theme.accent_src = accent
        theme.accent = accent
        if not s["GFXMODE"]:
            s["GFXMODE"] = f"{self.resolution},auto" if self.resolution else "auto"
        theme.version_label = version_label(s, self.layout)
        theme.password_hash = password_hash
        return theme

    def check_default(self):
        wanted = self.settings["DEFAULT_ENTRY"]
        if not wanted:
            return
        try:
            found = list_entries(self.prefix)
        except Error:
            return
        if found and wanted not in found:
            warn(f"DEFAULT_ENTRY '{wanted}' is not in the menu yet: GRUB will start the first entry instead. "
                 "See 'moderne-boot entries'.")

    def signature(self, theme):
        if not theme.background_file:
            return ""
        try:
            digest = hashlib.sha256(Path(theme.background_file).read_bytes()).hexdigest()[:16]
        except OSError:
            digest = ""
        return f"{target_user()}|{theme.background_file}|{digest}|{theme.accent}"

    def setup_other_systems(self):
        cfg, s = self.layout.cfg, self.settings
        remove(self.layout.grubd / "25_moderne_windows")
        if s["OS_PROBER"] != "1":
            set_option(cfg, "GRUB_DISABLE_OS_PROBER", "true")
            return False
        set_option(cfg, "GRUB_DISABLE_OS_PROBER", "false")
        if s["SHORT_NAMES"] != "1":
            return False
        found, available = other_systems()
        if not available:
            warn("os-prober is not installed: other systems (Windows...) will not be listed. "
                 "Install it (apt install os-prober) and run this script again.")
            return False
        if not found:
            return False
        lines = [line for line in found.splitlines() if line]
        if len(lines) != 1 or not found.endswith(":Windows:efi"):
            self.say("Several systems detected: keeping os-prober's automatic names.")
            return True
        device, _, rest = found.partition("@")
        loader = rest.partition(":")[0]
        uuid = os.environ.get("OS_PROBER_UUID") or output(
            [self.layout.tool("probe"), "--target=fs_uuid", "--device", device]).strip()
        self.grub.windows_entry(uuid, loader)
        set_option(cfg, "GRUB_DISABLE_OS_PROBER", "true")
        self.say(f"Windows entry: short name (EFI partition {device}).")
        return True

    def configure_grub(self, theme, other_os):
        cfg, s = self.layout.cfg, self.settings
        set_option(cfg, "GRUB_THEME", f'"{self.layout.theme_boot_path}/{s["STYLE"]}/theme.txt"')
        if s["HIDE_MENU"] == "1" and not other_os:
            set_option(cfg, "GRUB_TIMEOUT_STYLE", "hidden")
            set_option(cfg, "GRUB_TIMEOUT", "2")
            self.say("Single system: menu hidden, press Esc during startup to show it.")
        else:
            set_option(cfg, "GRUB_TIMEOUT_STYLE", "menu")
            set_option(cfg, "GRUB_TIMEOUT", s["TIMEOUT"])
        set_option(cfg, "GRUB_GFXMODE", s["GFXMODE"])
        if s["SEAMLESS"] == "1":
            set_option(cfg, "GRUB_GFXPAYLOAD_LINUX", "keep")
        else:
            comment_option(cfg, "GRUB_GFXPAYLOAD_LINUX")
        set_option(cfg, "GRUB_TERMINAL_OUTPUT", "gfxterm")
        cfg.write_text(re.sub(r"^(GRUB_TERMINAL=console)", r"#\1", cfg.read_text(), flags=re.M))
        if s["REMEMBER"] == "auto":
            if can_save_default():
                s["REMEMBER"] = "1"
            else:
                s["REMEMBER"] = "0"
                self.say("/boot is on Btrfs/ZFS/LVM/RAID/LUKS: GRUB cannot remember the last choice, option disabled.")
        if s["DEFAULT_ENTRY"]:
            set_option(cfg, "GRUB_DEFAULT", "'" + re.sub(r"['\"\\$`]", "", s["DEFAULT_ENTRY"]) + "'")
            comment_option(cfg, "GRUB_SAVEDEFAULT")
        elif s["REMEMBER"] == "1":
            set_option(cfg, "GRUB_DEFAULT", "saved")
            set_option(cfg, "GRUB_SAVEDEFAULT", "true")
        else:
            set_option(cfg, "GRUB_DEFAULT", "0")
            comment_option(cfg, "GRUB_SAVEDEFAULT")
        if s["RECOVERY"] == "0":
            set_option(cfg, "GRUB_DISABLE_RECOVERY", "true")
        else:
            comment_option(cfg, "GRUB_DISABLE_RECOVERY")
        if s["TUNE"] == "1":
            set_option(cfg, "GRUB_INIT_TUNE", TUNE)
        else:
            comment_option(cfg, "GRUB_INIT_TUNE")

    def install(self, sync=False):
        layout, s = self.layout, self.settings
        if not self.prefix and os.geteuid() != 0:
            raise Error("run as root: sudo moderne-boot install")
        if not layout.cfg.is_file():
            raise Error(f"{layout.cfg} not found (is GRUB installed?)")
        theme = self.resolve(sync)
        no_update = env_flag("NO_UPDATE") == "1"
        if sync:
            if not config.dynamic_background(s["BACKGROUND"]) or not theme.background_file:
                return
            current = layout.signature.read_text().strip() if layout.signature.is_file() else ""
            if self.signature(theme) == current:
                return
            self.say("Desktop wallpaper changed: updating the boot menu background.")
        backup = Path(f"{layout.cfg}.bak-before-moderne")
        if not backup.is_file():
            shutil.copy(layout.cfg, backup)
        if theme.background_file and not Path(theme.background_file).is_file():
            raise Error(f"BACKGROUND file not found: {theme.background_file}")
        self.grub.install_theme(theme)
        self.grub.setup_power_entries()
        other_os = self.setup_other_systems()
        self.configure_grub(theme, other_os)
        self.grub.setup_style_menu()
        self.grub.setup_password(theme.password_hash)
        self.grub.setup_entry_scripts()
        plymouth.install(s, layout, self.data, theme, activate=not (no_update or sync))
        if not no_update and not self.grub.mkconfig():
            warn("grub-mkconfig failed with the shortened or hidden entries: restoring the original entry scripts.")
        for message in self.grub.finalize(theme.scale, self.resolution):
            self.say(message)
        signature = self.signature(theme)
        if signature:
            layout.signature.write_text(signature + "\n")
        else:
            remove(layout.signature)
        if sync:
            return
        conf = config.conf_path(self.prefix)
        old = conf.read_text() if conf.is_file() else ""
        if old != config.dump(self.saved):
            state.record(self.prefix, old)
        config.save(self.saved, self.prefix)
        install_app = env_flag("INSTALL_APP", "1") == "1"
        if install_app:
            app.install(self.prefix)
        app.setup_sync(self.settings, layout, install_app)
        app.install_hooks(self.prefix, install_app)
        self.check_default()
        self.say()
        self.say(f"Theme installed: {layout.theme_dir} (style {s['STYLE']}, font {s['FONT']}, scale {s['SCALE']}x, "
                 f"accent {theme.accent}, gfxmode {s['GFXMODE']})")
        if install_app:
            self.say("Settings manager: run 'moderne-boot' (terminal) or 'Moderne Boot' from the applications menu.")
        if s["STYLE_MENU"] == "1":
            self.say(f'Switch style at boot: menu entry "{self.words["theme"]}".')
        self.say(f"Backup of your GRUB settings: {backup}  -  undo with: sudo moderne-boot uninstall")


def remove_theme_files(folder):
    if not folder.is_dir():
        return
    for pattern in ("icons/*.png", "*.png", "*.pf2", "theme.txt", "custom-background.*", ".custom-background.png",
                    ".custom-background.src", "moderne.script", "moderne.plymouth"):
        remove(*folder.glob(pattern))
    rmdir(folder / "icons")
    try:
        folder.rmdir()
    except OSError:
        print(f"Kept {folder} (it contains files not created by the installer).")


def uninstall(prefix=""):
    layout = Layout(prefix)
    if not prefix and os.geteuid() != 0:
        raise Error("run as root: sudo moderne-boot uninstall")
    no_update = env_flag("NO_UPDATE") == "1"
    backup = Path(f"{layout.cfg}.bak-before-moderne")
    if backup.is_file():
        shutil.copy(backup, layout.cfg)
        backup.unlink()
        print(f"Restored {layout.cfg}")
    else:
        warn(f"no backup found, {layout.cfg} left as is (remove GRUB_THEME by hand if needed).")
    Grub({}, layout, Path("."), {}).uninstall_scripts()
    app.disable_sync(layout)
    if layout.theme_dir.is_dir():
        for folder in sorted(layout.theme_dir.iterdir()):
            if (folder / EXTERNAL_MARK).is_file():
                shutil.rmtree(folder)
            elif folder.is_dir() and folder.name != "icons":
                remove_theme_files(folder)
    remove_theme_files(layout.theme_dir)
    rmdir(layout.theme_dir.parent)
    grubenv = layout.grub_dir / "grubenv"
    if grubenv.is_file() and which(layout.tool("editenv")):
        subprocess.run([layout.tool("editenv"), str(grubenv), "unset", "moderne_style"])
    if layout.plymouth.is_dir():
        plymouth.uninstall(layout, update=not no_update)
        remove_theme_files(layout.plymouth)
    remove(config.conf_path(prefix))
    if state.state_dir(prefix).is_dir():
        shutil.rmtree(state.state_dir(prefix))
    app.remove_hooks(prefix)
    app.uninstall(prefix)
    if not no_update:
        subprocess.run([layout.tool("mkconfig"), "-o", str(layout.grub_dir / "grub.cfg")], check=True)
    print("Moderne theme removed.")


def list_entries(prefix=""):
    cfg = Layout(prefix).grub_dir / "grub.cfg"
    if not os.access(cfg, os.R_OK):
        raise Error(f"cannot read {cfg}")
    return entries.list_entries(cfg.read_text(errors="replace"))


def filter_entries(text, prefix=""):
    settings = config.load(prefix)
    return entries.filter_text(text, settings, texts(settings["THEME_LANG"], prefix, settings["TITLE"]))
