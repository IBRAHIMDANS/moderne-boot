import re
import sys
import unittest
import xml.etree.ElementTree as ET

import snapshot

sys.path.insert(0, str(snapshot.ROOT / "src"))

from moderne_boot import __version__

ROOT = snapshot.ROOT


def found(path, pattern):
    return re.findall(pattern, (ROOT / path).read_text(), re.M)


class VersionTest(unittest.TestCase):
    def test_packages(self):
        self.assertEqual(found("packaging/arch/PKGBUILD", r"^pkgver=(\S+)$"), [__version__])
        self.assertEqual(found("packaging/rpm/moderne-boot.spec", r"^Version:\s+(\S+)$"), [__version__])
        self.assertEqual(found("packaging/rpm/moderne-boot.spec", r"^\* .* - (\S+)-\d+$")[0], __version__)

    def test_appstream_release(self):
        tree = ET.parse(ROOT / "packaging/io.github.ibrahimdans.ModerneBoot.metainfo.xml")
        self.assertEqual(tree.find("releases/release").get("version"), __version__)

    def test_readme_commands(self):
        for name in ("README.md", "README.fr.md"):
            versions = found(name, r"moderne-boot_([^_\s]+)_all\.deb")
            self.assertTrue(versions, name)
            self.assertEqual(set(versions), {__version__}, name)


if __name__ == "__main__":
    unittest.main()
