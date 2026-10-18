from .installer import list_entries
from .system import Error, as_root, which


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
