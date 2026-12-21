import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

import snapshot

sys.path.insert(0, str(snapshot.ROOT / "src"))

from moderne_boot import app, config, entries, health, i18n, preset, state, themes
from moderne_boot.system import Error, Layout

SNAPSHOTS = """menuentry 'Ubuntu' --class ubuntu --class os $menuentry_id_option 'gnulinux-simple' {
\tlinux /vmlinuz
}
submenu 'Ubuntu snapshots' {
\tmenuentry 'Ubuntu (2026-12-01)' { true }
}
menuentry 'Windows Boot Manager (on /dev/sda1)' --class windows --class os {
\tchainloader /efi
}
"""


def cli(root, *args, env=None):
    full = {**os.environ, **snapshot.COMMON, "THEME_LANG": "en", "PREFIX": str(root), **(env or {})}
    return subprocess.run([*snapshot.PYTHON, *args], env=full, capture_output=True, text=True)


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "root"
        shutil.copytree(snapshot.FIXTURE, self.root, symlinks=True)

    def tearDown(self):
        self.tmp.cleanup()

    def install(self, *pairs, env=None):
        result = cli(self.root, "install", *pairs, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout


class EntryFilterTest(unittest.TestCase):
    def run_filter(self, **values):
        settings = config.load("/nonexistent", environ={"THEME_LANG": "en", **values})
        return entries.filter_text(SNAPSHOTS, settings, i18n.texts("en"))

    def test_snapshots_get_a_short_name_and_icon(self):
        out = self.run_filter()
        self.assertIn("submenu 'Snapshots' --class snapshot {", out)

    def test_snapshots_icon_without_short_names(self):
        out = self.run_filter(SHORT_NAMES="0")
        self.assertIn("submenu 'Ubuntu snapshots' --class snapshot {", out)

    def test_rename_and_icon(self):
        out = self.run_filter(ENTRY_NAMES="Ubuntu=My Linux;Windows Boot Manager (on /dev/sda1)=Win 11",
                              ENTRY_ICONS="My Linux=arch")
        self.assertIn("menuentry 'My Linux' --class arch --class ubuntu", out)
        self.assertIn("menuentry 'Win 11' --class windows", out)

    def test_quotes_in_names_are_dropped(self):
        settings = config.load("/nonexistent", environ={"ENTRY_NAMES": "Ubuntu=It's \"mine\""})
        out = entries.filter_text(SNAPSHOTS, settings, i18n.texts("en"))
        self.assertIn("menuentry 'Its mine'", out)

    def test_protected_entries_need_the_password(self):
        out = self.run_filter(EDIT_PASSWORD="1", PROTECT_ENTRIES="windows")
        self.assertIn("menuentry 'Ubuntu' --class ubuntu --class os $menuentry_id_option 'gnulinux-simple' --unrestricted {", out)
        self.assertRegex(out, r"menuentry 'Windows[^\n]*--class windows --class os \{")

    def test_protection_is_off_without_password(self):
        out = self.run_filter(PROTECT_ENTRIES="windows")
        self.assertNotIn("--unrestricted", out)


class DoctorChecksTest(unittest.TestCase):
    def test_missing_theme_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            theme = Path(tmp) / "theme.txt"
            theme.write_text('desktop-image: "bg.png"\n+ boot_menu { item_pixmap_style = "item_*.png" }\n')
            (Path(tmp) / "item_c.png").touch()
            self.assertEqual(health.theme_files(theme), ["bg.png"])


class ExternalThemeTest(Sandbox):
    def make_theme(self):
        folder = Path(self.tmp.name) / "Cyber Theme"
        (folder / "icons").mkdir(parents=True)
        (folder / "theme.txt").write_text('desktop-image: "bg.png"\n')
        (folder / "icons" / "ubuntu.png").write_bytes(b"own icon")
        (folder / "install.sh").write_text("rm -rf /\n")
        return folder

    def test_import_install_and_uninstall(self):
        name = themes.add(self.make_theme(), prefix=str(self.root))
        self.assertEqual(name, "cyber-theme")
        stored = config.themes_dir(str(self.root)) / name
        self.assertFalse((stored / "install.sh").exists())
        self.install(f"STYLE={name}")
        target = Layout(str(self.root)).theme_dir / name
        self.assertEqual((target / "icons" / "ubuntu.png").read_bytes(), b"own icon")
        self.assertTrue((target / "icons" / "reboot.png").is_file())
        self.assertIn("Cyber Theme", (self.root / "etc/grub.d/41_moderne_styles").read_text())
        self.assertIn(f"/themes/Moderne/{name}/theme.txt", (self.root / "etc/default/grub").read_text())
        result = cli(self.root, "uninstall")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(target.exists())

    def test_builtin_names_are_refused(self):
        with self.assertRaises(Error):
            themes.safe_name("hud")

    def test_unsafe_archive_is_refused(self):
        archive = Path(self.tmp.name) / "evil.tar"
        with tarfile.open(archive, "w") as bundle:
            info = tarfile.TarInfo("../../escape/theme.txt")
            info.size = 3
            bundle.addfile(info, io.BytesIO(b"abc"))
        with self.assertRaises(Error):
            themes.add(archive, prefix=str(self.root))


class HistoryTest(Sandbox):
    def test_rollback_restores_previous_settings(self):
        self.install("STYLE=hud")
        self.install("STYLE=sidebar")
        self.install("STYLE=sidebar")
        self.assertEqual(len(state.history(str(self.root))), 1)
        listing = cli(self.root, "history")
        self.assertIn("style=hud", listing.stdout)
        result = cli(self.root, "rollback")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(config.load(str(self.root), environ={})["STYLE"], "hud")

    def test_history_is_trimmed(self):
        for n in range(state.KEEP + 3):
            state.record(str(self.root), f"STYLE=hud\n# {n}\n")
        self.assertEqual(len(state.history(str(self.root))), state.KEEP)


class RepairTest(Sandbox):
    def test_repair_after_grub_update(self):
        self.install()
        layout = Layout(str(self.root))
        self.assertEqual(health.drift(layout), [])
        linux = self.root / "etc/grub.d/10_linux"
        linux.chmod(0o755)
        self.assertTrue(health.drift(layout))
        result = cli(self.root, "repair", "--quiet")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(os.access(linux, os.X_OK))
        self.assertEqual(health.drift(layout), [])
        quiet = cli(self.root, "repair", "--quiet")
        self.assertEqual(quiet.stdout, "")

    def test_repair_does_nothing_when_not_installed(self):
        self.assertEqual(cli(self.root, "repair", "--quiet").stdout, "")

    def test_hooks(self):
        (self.root / "etc/apt/apt.conf.d").mkdir(parents=True)
        app.install_hooks(str(self.root), True)
        hook = (self.root / app.APT_HOOK).read_text()
        self.assertIn("moderne-boot repair --quiet", hook)
        app.remove_hooks(str(self.root))
        self.assertFalse((self.root / app.APT_HOOK).exists())

    def test_status_and_doctor(self):
        self.assertEqual(cli(self.root, "status").returncode, 1)
        self.install()
        status = cli(self.root, "status")
        self.assertIn("health         ok", status.stdout)
        doctor = cli(self.root, "doctor")
        self.assertIn("theme file /boot/grub/themes/Moderne/moderne/theme.txt", doctor.stdout)


class DryRunUninstallTest(Sandbox):
    def test_uninstall_dry_run_changes_nothing(self):
        self.install()
        before = snapshot.manifest(self.root)
        result = cli(self.root, "uninstall", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(snapshot.manifest(self.root), before)
        out = result.stdout.replace(str(self.root), "<root>")
        self.assertIn("remove  <root>/boot/grub/themes/Moderne/", out)
        self.assertIn("enable  <root>/etc/grub.d/10_linux", out)


class PresetTest(unittest.TestCase):
    def test_round_trip_keeps_only_shareable_values(self):
        settings = config.load("/nonexistent", environ={
            "STYLE": "hud", "ACCENT": "#ff3366", "BACKGROUND": "/home/me/secret.png", "DEFAULT_ENTRY": "Windows",
            "EDIT_PASSWORD": "1", "TIMEOUT": "9"})
        code = preset.encode(settings)
        self.assertTrue(code.startswith("mb1:"))
        self.assertEqual(preset.decode(code), {"STYLE": "hud", "ACCENT": "#ff3366", "TIMEOUT": "9"})

    def test_damaged_code(self):
        with self.assertRaises(Error):
            preset.decode("mb1:not-a-code")
        with self.assertRaises(Error):
            preset.decode("hello")


class PresetSafetyTest(unittest.TestCase):
    def code(self, values):
        import base64, json, zlib
        return "mb1:" + base64.urlsafe_b64encode(zlib.compress(json.dumps(values).encode())).decode()

    def test_paths_and_private_values_are_dropped(self):
        values = preset.decode(self.code({"BACKGROUND": "/root", "DEFAULT_ENTRY": "x", "STYLE": "light", "EVIL": "1"}))
        self.assertEqual(values, {"STYLE": "light"})

    def test_not_an_object(self):
        with self.assertRaises(Error):
            preset.decode(self.code(["STYLE"]))


class WallpaperCopyTest(unittest.TestCase):
    def test_only_images_are_copied(self):
        import getpass
        from moderne_boot import desktop
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["XDG_CACHE_HOME"] = tmp
            text = Path(tmp) / "notes.jpg"
            text.write_text("root:x:0:0")
            self.assertEqual(desktop.copy_as_user(getpass.getuser(), str(text)), "")
            image = Path(tmp) / "a.png"
            image.write_bytes(b"\x89PNG\r\n" + bytes(32))
            copy = desktop.copy_as_user(getpass.getuser(), str(image))
            self.assertTrue(copy.endswith("wallpaper.png"))
            self.assertEqual(Path(copy).read_bytes(), image.read_bytes())


class BackgroundFolderTest(unittest.TestCase):
    def test_rotation(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "walls"
            folder.mkdir()
            for name in ("b.jpg", "a.png", "notes.txt"):
                (folder / name).write_bytes(b"x")
            first = state.rotate(tmp, folder, advance=False)
            second = state.rotate(tmp, folder, advance=True)
            third = state.rotate(tmp, folder, advance=True)
            self.assertEqual([Path(p).name for p in (first, second, third)], ["a.png", "b.jpg", "a.png"])
            self.assertTrue(config.dynamic_background(str(folder)))


class ValidationTest(Sandbox):
    def test_bad_timeout(self):
        result = cli(self.root, "install", "TIMEOUT=abc")
        self.assertEqual(result.returncode, 1)
        self.assertIn("TIMEOUT", result.stderr)

    def test_unknown_protected_entry(self):
        result = cli(self.root, "install", "PROTECT_ENTRIES=windows kitchen")
        self.assertEqual(result.returncode, 1)
        self.assertIn("kitchen", result.stderr)

    def test_install_app_is_accepted_as_argument(self):
        result = cli(self.root, "install", "--dry-run", "INSTALL_APP=0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("/usr/local/bin", result.stdout)
        self.assertNotIn("package manager hook", result.stdout)

    def test_values_written_as_root_are_checked(self):
        for pair in ("FONT=../../../etc", "GFXMODE=1920x1080;id", "TITLE=a\"b", "THEME_LANG=xx", "SEAMLESS=yes"):
            result = cli(self.root, "install", pair)
            self.assertEqual(result.returncode, 1, pair)

    def test_empty_gfxmode_uses_the_detected_resolution(self):
        # The default GFXMODE is empty: install must pass the settings check and fill it in.
        result = cli(self.root, "install", env={"GFXMODE": ""})
        self.assertEqual(result.returncode, 0, result.stderr)
        text = (Path(self.root) / "etc/default/grub").read_text()
        self.assertRegex(text, r"GRUB_GFXMODE=\S*auto")

    def test_default_entry_cannot_run_commands(self):
        cli(self.root, "install", "DEFAULT_ENTRY=Win$(touch /tmp/x)`id`'")
        text = (Path(self.root) / "etc/default/grub").read_text()
        self.assertIn("GRUB_DEFAULT='Win(touch /tmp/x)id'", text)

    def test_unknown_style_lists_choices(self):
        result = cli(self.root, "install", "STYLE=nope")
        self.assertIn("contrast", result.stderr)


class CompletionTest(unittest.TestCase):
    def test_scripts_parse(self):
        from moderne_boot.completion import BASH, ZSH
        self.assertEqual(subprocess.run(["bash", "-n"], input=BASH, text=True).returncode, 0)
        if shutil.which("zsh"):
            self.assertEqual(subprocess.run(["zsh", "-n"], input=ZSH, text=True).returncode, 0)

    def test_every_command_is_completed(self):
        from moderne_boot import cli
        from moderne_boot.completion import COMMANDS
        for command in COMMANDS:
            self.assertIn(command, cli.USAGE)


class TranslationTest(unittest.TestCase):
    def test_catalog_covers_every_label(self):
        import ast
        from moderne_boot.catalog import CATALOG
        for name in ("tui.py", "gui.py"):
            tree = ast.parse((snapshot.ROOT / "src/moderne_boot" / name).read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "t" and len(node.args) == 2:
                    english = node.args[1]
                    if isinstance(english, ast.Constant):
                        for lang in CATALOG:
                            self.assertIn(english.value, CATALOG[lang], f"{lang}: {english.value}")


if __name__ == "__main__":
    unittest.main()
