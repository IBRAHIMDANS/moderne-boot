import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from moderne_boot import config, entries, i18n

FIXTURE = ROOT / "tests" / "fixtures" / "root"
GOLDEN = ROOT / "tests" / "golden"
CFG = (FIXTURE / "boot/grub/grub.cfg").read_text()


def filtered(**values):
    settings = config.load(str(FIXTURE), environ=values)
    return entries.filter_text(CFG, settings, i18n.texts(settings["THEME_LANG"], str(FIXTURE)))


class FilterTest(unittest.TestCase):
    def test_short_names(self):
        self.assertEqual(filtered(THEME_LANG="en"), (GOLDEN / "filter-en.txt").read_text())

    def test_hidden_and_password(self):
        result = filtered(THEME_LANG="fr", HIDE_ENTRIES="memtest advanced", EDIT_PASSWORD="1")
        self.assertEqual(result, (GOLDEN / "filter-fr-hidden.txt").read_text())

    def test_untouched(self):
        self.assertEqual(filtered(THEME_LANG="de", SHORT_NAMES="0"), (GOLDEN / "filter-off.txt").read_text())

    def test_list(self):
        self.assertEqual("\n".join(entries.list_entries(CFG)) + "\n", (GOLDEN / "entries.txt").read_text())

    def test_count(self):
        self.assertEqual(entries.count_entries(CFG), 5)
        self.assertEqual(entries.count_entries(""), 6)

    def test_busybox_compatible(self):
        self.assertNotIn("/{/", entries.FILTER)
        self.assertNotIn("'", entries.FILTER)


class ConfigTest(unittest.TestCase):
    def test_round_trip(self):
        settings = config.load("/nonexistent", environ={"TITLE": "a\nb", "STYLE": "hud"})
        self.assertEqual(settings["STYLE"], "hud")
        dumped = config.dump(settings)
        self.assertIn("TITLE=a b\n", dumped)
        self.assertEqual(len(dumped.splitlines()), len(config.KEYS) + 1)

    def test_empty_means_default(self):
        self.assertEqual(config.load("/nonexistent", environ={"STYLE": ""})["STYLE"], "moderne")

    def test_credit_is_not_a_setting(self):
        self.assertNotIn("CREDIT", config.DEFAULTS)


class LanguageTest(unittest.TestCase):
    def test_fallback(self):
        self.assertEqual(i18n.texts("xx")["reboot"], "Reboot")
        self.assertEqual(i18n.texts("fr_FR.UTF-8")["reboot"], "Redémarrer")

    def test_custom_title(self):
        self.assertEqual(i18n.texts("de", title="Hallo")["title"], "Hallo")


if __name__ == "__main__":
    unittest.main()
