import os

from .installer import list_entries
from .system import Error, Layout, as_root, which


def tool():
    found = which("grub-reboot") or which("grub2-reboot")
    if not found:
        raise Error("grub-reboot not found")
    return found


def match(text):
    needle = text.lower()
    for entry in list_entries():
        if needle in entry.lower():
            return entry
    raise Error(f"no entry matches '{text}'")


def reboot_to(entry):
    if as_root([tool(), entry]) == 0:
        return as_root(["systemctl", "reboot"])
    return 1


def reboot_into(text):
    entry = match(text)
    print(f"Next boot: {entry}")
    return reboot_to(entry)


def reboot_firmware():
    if not os.path.isdir("/sys/firmware/efi"):
        raise Error("this computer boots in BIOS mode: there are no UEFI settings to open")
    print("Next boot: UEFI settings")
    return as_root(["systemctl", "reboot", "--firmware-setup"])


def cancel():
    layout = Layout()
    grubenv = layout.grub_dir / "grubenv"
    if not grubenv.is_file() or "next_entry=" not in grubenv.read_text(errors="replace"):
        print("No one-time boot is planned.")
        return 0
    if as_root([layout.tool("editenv"), str(grubenv), "unset", "next_entry"]) == 0:
        print("One-time boot cancelled: the usual default boots next.")
        return 0
    return 1
