import json
import unittest

import snapshot


class InstallTest(unittest.TestCase):
    def check(self, name):
        installed, before, after = snapshot.scenario(name, snapshot.INSTALL, snapshot.UNINSTALL)
        golden = json.loads((snapshot.GOLDEN / f"{name}.json").read_text())
        changed = sorted(k for k in set(golden) | set(installed) if golden.get(k) != installed.get(k))
        self.assertEqual(changed, [])
        self.assertEqual(before, after)

    def test_defaults(self):
        self.check("defaults")

    def test_custom(self):
        self.check("custom")

    def test_minimal(self):
        self.check("minimal")

    def test_background(self):
        self.check("background")


if __name__ == "__main__":
    unittest.main()
