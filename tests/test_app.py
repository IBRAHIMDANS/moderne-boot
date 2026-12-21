import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import snapshot

sys.path.insert(0, str(snapshot.ROOT / "src"))

from moderne_boot import app

SOURCE = snapshot.ROOT / "src/moderne_boot/app.desktop"


class AppTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        # install() does nothing when the .deb/.rpm copy exists in /usr/bin: test the
        # archive install whatever is installed on the machine running the tests.
        patcher = mock.patch.object(app, "packaged", return_value=False)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_desktop_entry_is_the_packaged_one(self):
        legacy = self.root / app.LEGACY_DESKTOP_FILE
        legacy.parent.mkdir(parents=True)
        legacy.write_text("[Desktop Entry]\n")
        app.install(str(self.root))
        self.assertEqual((self.root / app.DESKTOP_FILE).read_bytes(), SOURCE.read_bytes())
        self.assertTrue((self.root / app.ICON_FILE).is_file())
        self.assertFalse(legacy.exists())
        app.uninstall(str(self.root))
        self.assertFalse((self.root / app.DESKTOP_FILE).exists())
        self.assertFalse((self.root / app.ICON_FILE).exists())

    def write(self, name, data=b"x"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_packages_remove_the_python_archive_copy(self):
        # /usr/local/bin comes first in PATH: a copy left by the archive hides the package.
        self.write("usr/local/bin/moderne-boot", b"#!/usr/bin/python3\nPK moderne_boot/cli.py")
        for name in (app.DESKTOP_FILE, app.ICON_FILE, app.BASH_COMPLETION, app.ZSH_COMPLETION):
            self.write(name)
        hook = self.write(app.APT_HOOK, b"if [ -x /usr/local/bin/moderne-boot ]; then /usr/local/bin/moderne-boot repair; fi")
        unit = self.write(app.SYNC_UNIT, b"ExecStop=/usr/local/bin/moderne-boot sync --user me\n")
        self.assertTrue(app.remove_archive_copy(str(self.root)))
        for name in ("usr/local/bin/moderne-boot", app.DESKTOP_FILE, app.ICON_FILE, app.BASH_COMPLETION, app.ZSH_COMPLETION):
            self.assertFalse((self.root / name).exists(), name)
        self.assertNotIn("/usr/local", hook.read_text())
        self.assertIn("/usr/bin/moderne-boot repair", hook.read_text())
        self.assertEqual(unit.read_text(), "ExecStop=/usr/bin/moderne-boot sync --user me\n")

    def test_packages_remove_the_shell_archive_copy(self):
        old = self.root / "usr/local/share/moderne-boot"
        self.write("usr/local/share/moderne-boot/install.sh")
        self.write("usr/local/share/moderne-boot/moderne-boot")
        for name in ("moderne-boot", *app.LEGACY_LINKS):
            link = self.root / "usr/local/bin" / name
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to("/usr/local/share/moderne-boot/" + name)
        self.write(app.LEGACY_DESKTOP_FILE)
        self.assertTrue(app.remove_archive_copy(str(self.root)))
        self.assertFalse(old.exists())
        self.assertEqual(list((self.root / "usr/local/bin").iterdir()), [])
        self.assertFalse((self.root / app.LEGACY_DESKTOP_FILE).exists())

    def test_another_program_in_usr_local_is_kept(self):
        other = self.write("usr/local/bin/moderne-boot", b"#!/bin/sh\necho someone else\n")
        self.assertFalse(app.remove_archive_copy(str(self.root)))
        self.assertTrue(other.exists())

    def test_desktop_entry_names_the_app(self):
        text = SOURCE.read_text()
        self.assertIn(f"Icon={app.APP_ID}\n", text)
        self.assertIn("Exec=moderne-boot gui\n", text)

    @unittest.skipUnless(shutil.which("desktop-file-validate"), "desktop-file-validate missing")
    def test_desktop_entry_is_valid(self):
        result = subprocess.run(["desktop-file-validate", str(SOURCE)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
