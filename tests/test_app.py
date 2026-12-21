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
