import io
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

import snapshot

sys.path.insert(0, str(snapshot.ROOT / "src"))

from moderne_boot import vmtest
from moderne_boot.system import Error


def only(*names):
    return lambda name: f"/usr/bin/{name}" if name in names else None


class TestToolsTest(unittest.TestCase):
    def setUp(self):
        self.find_tools = self.patch("find_tools", return_value={"mkrescue": None, "lib": None, "ovmf": None})
        self.as_root = self.patch("as_root", return_value=0)

    def patch(self, name, **kwargs):
        patcher = mock.patch.object(vmtest, name, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def use(self, *names):
        self.patch("which", side_effect=only(*names))

    def test_lists_what_is_missing(self):
        self.use("apt-get", "xorriso")
        self.assertEqual(vmtest.missing(), ["grub-mkrescue", "mtools", "qemu-system-x86_64", "GRUB EFI modules", "OVMF"])

    def test_install_command_follows_the_package_manager(self):
        for manager, first in (("apt-get", "apt-get"), ("dnf", "dnf"), ("pacman", "pacman"), ("zypper", "zypper")):
            self.use(manager)
            command = vmtest.install_command()
            self.assertEqual(command[0], first)
            self.assertEqual(command[len(vmtest.INSTALL[manager]):], vmtest.PACKAGES[manager])
        self.use()
        self.assertIsNone(vmtest.install_command())

    def test_without_a_terminal_it_only_prints_the_command(self):
        self.use("apt-get")
        with mock.patch.object(sys, "stdin", io.StringIO("y\n")):
            with self.assertRaises(Error) as raised:
                vmtest.requirements(interactive=True)
        self.assertIn("sudo apt-get install -y qemu-system-x86", str(raised.exception))
        self.as_root.assert_not_called()

    def test_terminal_answer_yes_installs(self):
        self.use("apt-get")
        stdin = mock.Mock(isatty=lambda: True)
        with mock.patch.object(sys, "stdin", stdin), mock.patch("builtins.input", return_value=""), \
                redirect_stdout(io.StringIO()), self.assertRaises(Error):
            vmtest.requirements(interactive=True)
        self.assertEqual(self.as_root.call_args_list,
                         [mock.call(["apt-get", "update"]), mock.call(vmtest.install_command())])

    def test_only_apt_refreshes_its_lists_first(self):
        # Old apt lists give 404s; dnf and zypper refresh stale metadata themselves,
        # and pacman -Sy without -u would be a partial upgrade.
        for manager in ("dnf", "zypper", "pacman"):
            self.use(manager)
            self.as_root.reset_mock()
            vmtest.install_requirements()
            self.as_root.assert_called_once_with(vmtest.install_command())

    def test_terminal_answer_no_installs_nothing(self):
        self.use("dnf")
        stdin = mock.Mock(isatty=lambda: True)
        with mock.patch.object(sys, "stdin", stdin), mock.patch("builtins.input", return_value="n"), \
                redirect_stdout(io.StringIO()), self.assertRaises(Error):
            vmtest.requirements(interactive=True)
        self.as_root.assert_not_called()

    def test_install_deps_option(self):
        self.use("pacman")
        with redirect_stdout(io.StringIO()), self.assertRaises(Error):
            vmtest.main(["--install-deps"])
        self.as_root.assert_called_once_with(["pacman", "-S", "--needed", "--noconfirm", *vmtest.PACKAGES["pacman"]])

    def test_failed_install_is_reported(self):
        self.use("zypper")
        self.as_root.return_value = 1
        with self.assertRaises(Error) as raised:
            vmtest.install_requirements()
        self.assertIn("installing the test tools failed", str(raised.exception))

    def test_nothing_to_install_when_everything_is_there(self):
        self.use("apt-get", "xorriso", "mformat", "qemu-system-x86_64")
        self.find_tools.return_value = {"mkrescue": "/usr/bin/grub-mkrescue", "lib": "/usr/lib/grub/x86_64-efi",
                                        "ovmf": "/usr/share/OVMF/OVMF_CODE_4M.fd"}
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(vmtest.main(["--install-deps"]), 0)
        self.assertIn("installed", out.getvalue())
        self.as_root.assert_not_called()


if __name__ == "__main__":
    unittest.main()
