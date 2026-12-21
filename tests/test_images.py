import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import snapshot

sys.path.insert(0, str(snapshot.ROOT / "src"))

from moderne_boot import images

WALLPAPER = snapshot.ROOT / "tests" / "fixtures" / "wallpaper.png"


@unittest.skipUnless(images.can_recolor(), "needs ImageMagick or Pillow")
class ImageWorkerTest(unittest.TestCase):
    """The worker decodes an image read on stdin, as the user it runs as."""

    def worker(self, *args):
        return subprocess.run([*snapshot.PYTHON, "image-worker", *args], input=WALLPAPER.read_bytes(),
                              capture_output=True, check=True).stdout

    def test_darken_returns_a_png(self):
        self.assertTrue(self.worker("darken", "1").startswith(b"\x89PNG"))

    def test_dominant_returns_a_color(self):
        self.assertRegex(self.worker("dominant").decode(), r"^#[0-9a-f]{6}$")


class UntrustedImageTest(unittest.TestCase):
    """Root never decodes the user's image itself: the desktop user's process does."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: [p.unlink() for p in self.tmp.iterdir()] and None)
        self.src = self.tmp / "wallpaper.png"
        self.src.write_bytes(WALLPAPER.read_bytes())

    def as_root_for(self, user):
        for patcher in (mock.patch.object(images.os, "geteuid", return_value=0),
                        mock.patch.object(images, "target_user", return_value=user)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_root_hands_the_decoding_to_the_desktop_user(self):
        self.as_root_for("alice")
        done = subprocess.CompletedProcess([], 0, stdout=b"\x89PNG darkened")
        with mock.patch.object(images.subprocess, "run", return_value=done) as run, \
                mock.patch.object(images, "darken") as darken:
            images.darken_untrusted(self.src, self.tmp / "out.png", blur=True)
        command = run.call_args.args[0]
        self.assertEqual(command[:4], ["runuser", "-u", "alice", "--"])
        self.assertEqual(command[-3:], ["image-worker", "darken", "1"])
        self.assertEqual(run.call_args.kwargs["input"], WALLPAPER.read_bytes())
        self.assertEqual((self.tmp / "out.png").read_bytes(), b"\x89PNG darkened")
        darken.assert_not_called()

    def test_worker_failure_is_reported(self):
        self.as_root_for("alice")
        failed = subprocess.CompletedProcess([], 1, stdout=b"", stderr=b"boom")
        with mock.patch.object(images.subprocess, "run", return_value=failed):
            with self.assertRaises(images.Error):
                images.darken_untrusted(self.src, self.tmp / "out.png")

    def test_without_root_the_image_is_decoded_in_place(self):
        with mock.patch.object(images.os, "geteuid", return_value=1000), \
                mock.patch.object(images, "darken") as darken, mock.patch.object(images, "dominant_color",
                                                                                 return_value="#123456"):
            images.darken_untrusted(self.src, self.tmp / "out.png", blur=False)
            self.assertEqual(images.dominant_color_untrusted(self.src), "#123456")
        darken.assert_called_once_with(self.src, self.tmp / "out.png", False)

    def test_root_dominant_color_comes_from_the_user_process(self):
        self.as_root_for("alice")
        done = subprocess.CompletedProcess([], 0, stdout=b"#a1b2c3")
        with mock.patch.object(images.subprocess, "run", return_value=done), \
                mock.patch.object(images, "dominant_color") as dominant:
            self.assertEqual(images.dominant_color_untrusted(self.src), "#a1b2c3")
        dominant.assert_not_called()


if __name__ == "__main__":
    unittest.main()
