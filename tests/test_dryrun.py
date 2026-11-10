import contextlib
import io
import os
import sys
import unittest
from pathlib import Path

import snapshot

sys.path.insert(0, str(snapshot.ROOT / "src"))

from moderne_boot import dryrun


class DryRunTest(unittest.TestCase):
    def test_reports_without_changing_anything(self):
        before = snapshot.manifest(snapshot.FIXTURE)
        out = io.StringIO()
        env = {**snapshot.COMMON, "THEME_LANG": "en", "INSTALL_APP": "1"}
        saved = dict(os.environ)
        os.environ.update(env)
        try:
            with contextlib.redirect_stdout(out):
                dryrun.run(str(snapshot.FIXTURE), {"HIDE_ENTRIES": "memtest", "STYLE": "hud"})
        finally:
            os.environ.clear()
            os.environ.update(saved)
        self.assertEqual(snapshot.manifest(snapshot.FIXTURE), before)
        root = snapshot.FIXTURE
        text = out.getvalue().replace(str(root), "<root>")
        self.assertIn("create  <root>/etc/grub.d/42_moderne_power", text)
        self.assertIn("disable <root>/etc/grub.d/20_memtest86+", text)
        self.assertIn('+GRUB_THEME="/boot/grub/themes/Moderne/hud/theme.txt"', text)
        self.assertIn("install <root>/boot/grub/themes/Moderne/", text)
        self.assertIn("  Theme\n", text)
        self.assertIn("copy moderne-boot to /usr/local/bin", text)
        self.assertNotIn("Backup of", text)


if __name__ == "__main__":
    unittest.main()
