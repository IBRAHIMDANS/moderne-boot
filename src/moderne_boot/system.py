import os
import pwd
import shutil
import subprocess
import sys
from pathlib import Path


class Error(Exception):
    pass


def warn(message):
    print(f"WARNING: {message}", file=sys.stderr)


def which(name):
    return shutil.which(name)


def run(command, **kwargs):
    return subprocess.run(command, **kwargs)


def output(command):
    try:
        return subprocess.run(command, capture_output=True, text=True).stdout
    except OSError:
        return ""


class Layout:
    def __init__(self, prefix=""):
        self.prefix = prefix
        root = Path(prefix or "/")
        self.cfg = root / "etc/default/grub"
        self.grubd = root / "etc/grub.d"
        self.plymouth = root / "usr/share/plymouth/themes/moderne"
        self.state = root / "etc/moderne-boot.disabled"
        self.sync_unit = root / "etc/systemd/system/moderne-boot-sync.service"
        if (root / "boot/grub2").is_dir() and not (root / "boot/grub").is_dir():
            self.grub_dir, self.grub_cmd = root / "boot/grub2", "grub2"
        else:
            self.grub_dir, self.grub_cmd = root / "boot/grub", "grub"
        self.theme_dir = self.grub_dir / "themes/Moderne"
        self.theme_boot_path = str(self.theme_dir)[len(prefix):] if prefix else str(self.theme_dir)
        self.signature = self.theme_dir / ".custom-background.src"
        self.custom_background = self.theme_dir / ".custom-background.png"

    def tool(self, name):
        return f"{self.grub_cmd}-{name}"


def target_user():
    user = os.environ.get("SUDO_USER", "")
    if user and user != "root":
        return user
    uid = os.environ.get("PKEXEC_UID", "")
    if uid:
        try:
            return pwd.getpwuid(int(uid)).pw_name
        except (KeyError, ValueError):
            return ""
    return ""


def as_user(user, command):
    if pwd.getpwuid(os.getuid()).pw_name == user:
        return command
    if which("runuser"):
        return ["runuser", "-u", user, "--", *command]
    return ["sudo", "-u", user, *command]


def home_of(user):
    try:
        return Path(pwd.getpwnam(user).pw_dir)
    except KeyError:
        return None


def remove(*paths):
    for path in paths:
        try:
            Path(path).unlink()
        except FileNotFoundError:
            pass


def rmdir(path):
    try:
        Path(path).rmdir()
    except OSError:
        pass


def self_command():
    from .resources import PACKAGE, archive
    bundle = archive()
    if bundle:
        return [sys.executable, str(bundle)]
    loader = f"import sys; sys.path.insert(0, {str(PACKAGE.parent)!r}); from moderne_boot.cli import main; sys.exit(main())"
    return [sys.executable, "-c", loader]


def as_root(command):
    if os.geteuid() == 0 or os.environ.get("PREFIX"):
        return subprocess.run(command).returncode
    return subprocess.run(["sudo", *command]).returncode


def password_hash(password):
    tool = which("grub-mkpasswd-pbkdf2") or which("grub2-mkpasswd-pbkdf2")
    if not tool:
        return ""
    result = subprocess.run([tool], input=f"{password}\n{password}\n", capture_output=True, text=True)
    for line in result.stdout.splitlines():
        if " is " in line:
            return line.split(" is ", 1)[1].strip()
    return ""
