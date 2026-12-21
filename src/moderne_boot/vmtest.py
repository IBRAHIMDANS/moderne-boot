import argparse
import contextlib
import io
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

from . import config, entries
from .i18n import texts
from .system import Error, as_root, which

OVMF = ["/usr/share/OVMF/OVMF_CODE_4M.fd", "/usr/share/OVMF/OVMF_CODE.fd", "/usr/share/ovmf/OVMF.fd",
        "/usr/share/edk2/ovmf/OVMF_CODE.fd", "/usr/share/edk2/x64/OVMF_CODE.4m.fd",
        "/usr/share/edk2-ovmf/x64/OVMF_CODE.fd", "/usr/share/qemu/ovmf-x86_64-4m.bin"]
GRUB_EFI = ["/usr/lib/grub/x86_64-efi", "/usr/lib/grub2/x86_64-efi", "/usr/share/grub2/x86_64-efi"]
SAMPLE = ["menuentry 'Ubuntu' --class ubuntu --class gnu-linux --class os { true }",
          "submenu 'Advanced options for Ubuntu' { menuentry '…' { true } }",
          "menuentry 'Windows' --class windows --class os { true }"]
FAKE_ENV = {"NO_UPDATE": "1", "INSTALL_APP": "0", "PLYMOUTH": "0", "OS_PROBER_OUTPUT": "", "BOOT_STORAGE": "plain",
            "EDIT_PASSWORD": "0", "EDIT_PASSWORD_HASH": "", "GFXMODE": "1920x1080", "SCALE": "1"}
SKIP = re.compile(r"^### BEGIN .*moderne_(style|styles|power) ###")
ID_OPTION = re.compile(r"\$menuentry_id_option '[^']*'")


PACKAGES = {
    "apt-get": ["qemu-system-x86", "ovmf", "xorriso", "mtools", "grub-efi-amd64-bin", "grub-common"],
    "dnf": ["qemu-system-x86", "edk2-ovmf", "xorriso", "mtools", "grub2-efi-x64-modules", "grub2-tools",
            "grub2-tools-extra"],
    "pacman": ["qemu-system-x86", "edk2-ovmf", "libisoburn", "mtools", "grub"],
    "zypper": ["qemu-x86", "qemu-ovmf-x86_64", "xorriso", "mtools", "grub2-x86_64-efi"],
}
INSTALL = {
    "apt-get": ["apt-get", "install", "-y"],
    "dnf": ["dnf", "install", "-y"],
    "pacman": ["pacman", "-S", "--needed", "--noconfirm"],
    "zypper": ["zypper", "--non-interactive", "install"],
}
# apt installs from its local lists, which 404 once they are old: refresh them first.
# dnf and zypper refresh stale metadata themselves; pacman -Sy alone is a partial upgrade.
REFRESH = {"apt-get": ["apt-get", "update"]}


def find_tools():
    return {
        "mkrescue": which("grub-mkrescue") or which("grub2-mkrescue"),
        "lib": next((d for d in GRUB_EFI if Path(d).is_dir()), None),
        "ovmf": next((f for f in OVMF if Path(f).is_file()), None),
    }


def missing():
    tools = find_tools()
    return [name for name, ok in (("grub-mkrescue", tools["mkrescue"]), ("xorriso", which("xorriso")),
                                  ("mtools", which("mformat")), ("qemu-system-x86_64", which("qemu-system-x86_64")),
                                  ("GRUB EFI modules", tools["lib"]), ("OVMF", tools["ovmf"])) if not ok]


def install_command():
    manager = next((name for name in INSTALL if which(name)), None)
    return [*INSTALL[manager], *PACKAGES[manager]] if manager else None


def install_requirements():
    command = install_command()
    if not command:
        raise Error("no supported package manager found (apt, dnf, pacman, zypper): install the tools by hand")
    if command[0] in REFRESH:
        as_root(REFRESH[command[0]])  # offline, the install may still work from the cache
    if as_root(command) != 0:
        raise Error(f"installing the test tools failed: {' '.join(command)}")


def ask_install(needed):
    command = install_command()
    if not command or not sys.stdin.isatty():
        return False
    print(f"The test needs: {', '.join(needed)}")
    print(f"They can be installed with: sudo {' '.join(command)}")
    try:
        answer = input("Install them now? [Y/n] ").strip().lower()
    except EOFError:
        return False
    return answer in ("", "y", "yes", "o", "oui")


def requirements(interactive=False):
    needed = missing()
    if needed and interactive and ask_install(needed):
        install_requirements()
        needed = missing()
    if needed:
        command = install_command()
        hint = (f"Install them with: sudo {' '.join(command)}\nor run: moderne-boot test --install-deps" if command
                else "Install them with your package manager (qemu, OVMF, xorriso, mtools, GRUB EFI modules).")
        raise Error(f"missing: {', '.join(needed)}\n{hint}")
    return find_tools()


def stub_entries(text):
    out, depth, skip = [], 0, False
    for line in text.splitlines():
        if SKIP.match(line):
            skip = True
            continue
        if line.startswith("### END "):
            skip = False
            continue
        if skip:
            continue
        if depth > 0:
            depth += entries.braces(line)
            continue
        if re.match(r"(menuentry|submenu)\s", line):
            head = ID_OPTION.sub("", re.sub(r"\s*\{\s*$", "", line))
            out.append(head + (' { menuentry "…" { true } }' if line.startswith("submenu") else " { true }"))
            depth = entries.braces(line)
    return "\n".join(out) + "\n" if out else ""


def prepare_root(root):
    for folder in ("etc/default", "etc/grub.d", "boot/grub"):
        (root / folder).mkdir(parents=True, exist_ok=True)
    grub = Path("/etc/default/grub")
    if os.access(grub, os.R_OK):
        shutil.copy(grub, root / "etc/default/grub")
    else:
        (root / "etc/default/grub").touch()
    for name in ("etc/moderne-boot.conf", "etc/moderne-boot.disabled"):
        (root / name).unlink(missing_ok=True)
    for name in ("/etc/os-release", "/etc/default/locale", "/etc/locale.conf", "/etc/moderne-boot.conf"):
        if os.access(name, os.R_OK):
            target = root / name.lstrip("/")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(name, target)


def menu_entries(root):
    settings = config.load(str(root))
    words = texts(settings["THEME_LANG"], str(root), settings["TITLE"])
    sample = os.environ.get("TEST_ENTRIES")
    if sample:
        return entries.filter_text(Path(sample).read_text(), settings, words)
    for cfg in (Path("/boot/grub/grub.cfg"), Path("/boot/grub2/grub.cfg")):
        if os.access(cfg, os.R_OK):
            return stub_entries(entries.filter_text(cfg.read_text(errors="replace"), settings, words))
    return "\n".join(SAMPLE) + "\n"


def build_theme(root, log):
    from .installer import Installer
    buffer = io.StringIO()
    try:
        with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
            Installer(str(root)).install()
    except Exception:
        print(buffer.getvalue())
        raise
    finally:
        log.write_text(buffer.getvalue())


def script_output(path):
    if os.access(path, os.X_OK):
        return subprocess.run(["sh", str(path)], capture_output=True, text=True).stdout
    return ""


def grub_cfg(root, screenshot):
    theme = root / "boot/grub/themes/Moderne"
    grubd = root / "etc/grub.d"
    default = (root / "etc/default/grub").read_text()
    style = re.search(r"^GRUB_THEME=.*/Moderne/([^/]+)/theme\.txt", default, re.M).group(1)
    timeout = "30" if screenshot else re.search(r"^GRUB_TIMEOUT=(.*)$", default, re.M).group(1)
    lines = ["insmod all_video", "insmod gfxterm", "insmod gfxmenu", "insmod png", "set gfxmode=1920x1080",
             "terminal_output gfxterm", f"set timeout={timeout}"]
    lines += [f"loadfont $prefix/themes/Moderne/{style}/{font.name}" for font in sorted((theme / style).glob("*.pf2"))]
    lines += [f"set theme=$prefix/themes/Moderne/{style}/theme.txt", "export theme"]
    text = "\n".join(lines) + "\n" + script_output(grubd / "05_moderne_style")
    text += (root / "boot/grub/grub.cfg").read_text().replace(
        "{ true }", '{ echo "Test: this entry would start now."; sleep 3 }')
    for name in ("41_moderne_styles", "42_moderne_power"):
        text += "".join(line + "\n" for line in script_output(grubd / name).splitlines() if "save_env" not in line)
    return text


def screenshot(command, work, target):
    sock = work / "monitor.sock"
    process = subprocess.Popen([*command, "-display", "none", "-monitor", f"unix:{sock},server,nowait"])
    time.sleep(float(os.environ.get("WAIT", "12")))
    shot = work / "shot.ppm"
    with socket.socket(socket.AF_UNIX) as monitor:
        monitor.connect(str(sock))
        time.sleep(0.5)
        monitor.recv(4096)
        monitor.sendall(f"screendump {shot}\n".encode())
        time.sleep(1.5)
        monitor.sendall(b"quit\n")
        time.sleep(0.5)
    process.wait()
    if which("convert"):
        subprocess.run(["convert", str(shot), str(target)], check=True)
    else:
        from PIL import Image
        Image.open(shot).save(target)
    print(target)


def main(args):
    parser = argparse.ArgumentParser(prog="moderne-boot test")
    parser.add_argument("--screenshot", type=Path)
    parser.add_argument("--install-deps", action="store_true")
    options = parser.parse_args(args)
    if options.install_deps:
        if missing():
            install_requirements()
            requirements()
        print("The test tools are installed.")
        return 0
    tools = requirements(interactive=not options.screenshot)
    work = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "moderne-boot/test"
    root = work / "root"
    prepare_root(root)
    (work / "iso").mkdir(parents=True, exist_ok=True)
    cfg = root / "boot/grub/grub.cfg"
    cfg.write_text(menu_entries(root))
    if not cfg.read_text().strip():
        raise Error("no menu entry found in grub.cfg")
    os.environ.update(FAKE_ENV, PREFIX=str(root), SUDO_USER=os.environ.get("USER", ""))
    build_theme(root, work / "install.log")
    saved = cfg.read_text()
    with cfg.open("a") as out:
        for name in ("41_moderne_styles", "42_moderne_power"):
            out.write(script_output(root / "etc/grub.d" / name))
    build_theme(root, work / "install.log")
    cfg.write_text(saved)
    (work / "grub.cfg").write_text(grub_cfg(root, options.screenshot))
    iso = work / "test.iso"
    result = subprocess.run([tools["mkrescue"], f"--directory={tools['lib']}", "-o", str(iso),
                             f"boot/grub/grub.cfg={work / 'grub.cfg'}",
                             f"boot/grub/themes/Moderne={root / 'boot/grub/themes/Moderne'}"],
                            capture_output=True, text=True)
    if result.returncode != 0:
        raise Error(f"grub-mkrescue failed\n{result.stdout}{result.stderr}")
    command = ["qemu-system-x86_64", "-m", "512", "-drive", f"file={iso},index=0,media=disk,format=raw",
               "-drive", f"if=pflash,format=raw,readonly=on,file={tools['ovmf']}", "-name", "Moderne Boot — test"]
    if os.access("/dev/kvm", os.W_OK):
        command.append("-enable-kvm")
    if options.screenshot:
        screenshot(command, work, options.screenshot.resolve())
        return 0
    print("Starting the test machine (1920×1080, nothing is changed on this computer)…")
    os.execvp(command[0], command)
