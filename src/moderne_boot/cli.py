import argparse
import os
import sys

from . import __version__, config
from .system import Error

USAGE = """moderne-boot [command]

  (no command)                 settings menu in the terminal
  gui                          settings window
  install [--dry-run] [K=v...] apply the theme (as root); --dry-run shows the changes only
  uninstall [--dry-run]        restore the original boot menu (as root)
  status                       what is installed and whether it is healthy
  doctor                       check this computer for boot menu problems
  repair [--quiet]             apply the theme again if a GRUB update undid part of it
  history                      previous settings, newest first
  rollback [N] [--dry-run]     go back to the Nth previous settings (default 1)
  theme list|add|remove        import any GRUB theme as an extra style
  preset export|import CODE    share your settings as a short code
  test [--screenshot F]        open the real menu in a virtual machine
  test --install-deps          install what the test needs (qemu, OVMF, xorriso…)
  entries                      list the boot menu entries
  reboot <entry>               boot <entry> once, then the usual default
  reboot --firmware|--cancel   open the UEFI settings at next boot / cancel a one-time boot
  refind [--uninstall]         rEFInd theme (as root)
  config                       print the current settings
  completion bash|zsh          shell completion script
"""


def parse_overrides(pairs):
    overrides = {}
    for pair in pairs:
        key, sep, value = pair.partition("=")
        if sep and key == "INSTALL_APP" and value in ("0", "1"):
            os.environ[key] = value
            continue
        if not sep or key not in config.DEFAULTS:
            raise Error(f"unknown setting '{pair}' (expected KEY=value, see 'moderne-boot config')")
        overrides[key] = value
    return overrides


def prefix():
    return os.environ.get("PREFIX", "")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="moderne-boot", usage=USAGE, add_help=True)
    parser.add_argument("--version", action="version", version=f"moderne-boot {__version__}")
    parser.add_argument("command", nargs="?", default="")
    parser.add_argument("args", nargs=argparse.REMAINDER)
    options = parser.parse_args(argv)
    try:
        code = run(options.command, options.args) or 0
    except Error as error:
        print(f"ERROR: {error}", file=sys.stderr)
        code = 1
    except KeyboardInterrupt:
        code = 130
    sys.exit(code)


def run(command, args):
    if command == "install":
        if "--dry-run" in args:
            from .dryrun import run as dry_run
            dry_run(prefix(), parse_overrides([a for a in args if a != "--dry-run"]))
        else:
            from .installer import Installer
            Installer(prefix(), parse_overrides(args)).install()
    elif command == "sync":
        from .installer import Installer
        if args[:1] == ["--user"] and len(args) > 1:
            os.environ["SUDO_USER"] = args[1]
        os.environ.setdefault("NO_UPDATE", "1")
        Installer(prefix()).install(sync=True)
    elif command == "uninstall":
        if "--dry-run" in args:
            from .dryrun import run as dry_run
            dry_run(prefix(), action="uninstall")
        else:
            from .installer import uninstall
            uninstall(prefix())
    elif command == "status":
        from .health import status
        return status(prefix())
    elif command == "doctor":
        from .health import doctor
        return doctor(prefix())
    elif command == "repair":
        from .health import repair
        return repair(prefix(), quiet="--quiet" in args)
    elif command == "history":
        from .state import describe, history
        found = history(prefix())
        if not found:
            print("No previous settings yet: they are kept each time the settings change.")
        for n, path in enumerate(found, 1):
            when, summary = describe(path)
            print(f"{n:>2}  {when}  {summary}")
    elif command == "rollback":
        return rollback(args)
    elif command == "theme":
        return theme(args)
    elif command == "preset":
        return preset(args)
    elif command == "completion":
        from .completion import BASH, ZSH
        if args[:1] not in (["bash"], ["zsh"]):
            raise Error("usage: moderne-boot completion bash|zsh")
        sys.stdout.write(BASH if args[0] == "bash" else ZSH)
    elif command == "entries":
        from .installer import list_entries
        print("\n".join(list_entries(prefix())))
    elif command == "filter-entries":
        from .installer import filter_entries
        sys.stdout.write(filter_entries(sys.stdin.read(), prefix()))
    elif command == "reboot":
        from .reboot import cancel, reboot_firmware, reboot_into
        if args == ["--firmware"]:
            return reboot_firmware()
        if args == ["--cancel"]:
            return cancel()
        if not args:
            raise Error("usage: moderne-boot reboot <entry>|--firmware|--cancel   (see: moderne-boot entries)")
        return reboot_into(" ".join(args))
    elif command == "config":
        settings = config.load(prefix(), environ={})
        print("\n".join(f"{key}={settings[key]}" for key in sorted(settings)))
    elif command == "test":
        from .vmtest import main as test
        return test(args)
    elif command == "refind":
        from .refind import main as refind
        return refind(args)
    elif command == "image-worker":
        from .images import worker
        worker(args)
    elif command == "remove-archive-copy":
        from .app import remove_archive_copy
        if remove_archive_copy(prefix()):
            print("moderne-boot: removed the copy installed from the archive in /usr/local (boot theme kept).")
    elif command == "gui":
        from .gui import main as gui
        return gui(args)
    elif command in ("", "tui"):
        from .tui import main as tui
        return tui()
    else:
        raise Error(f"unknown command '{command}'\n\n{USAGE}")
    return 0


def rollback(args):
    from .state import describe, history
    dry = "--dry-run" in args
    numbers = [a for a in args if a != "--dry-run"]
    n = int(numbers[0]) if numbers and numbers[0].isdigit() else 1
    found = history(prefix())
    if not 1 <= n <= len(found):
        raise Error(f"no settings number {n} in the history (see: moderne-boot history)")
    when, summary = describe(found[n - 1])
    print(f"Back to the settings of {when}: {summary}")
    values = config.read_file(found[n - 1])
    overrides = {key: values.get(key, config.DEFAULTS[key]) for key in config.KEYS}
    if dry:
        from .dryrun import run as dry_run
        dry_run(prefix(), overrides)
    else:
        from .installer import Installer
        Installer(prefix(), overrides).install()
    return 0


def theme(args):
    from . import themes
    action = args[0] if args else "list"
    if action == "list":
        themes.listing(prefix())
    elif action == "add" and len(args) >= 2:
        name = args[args.index("--name") + 1] if "--name" in args[:-1] else ""
        themes.add(args[1], name, prefix())
    elif action == "remove" and len(args) == 2:
        themes.remove(args[1], prefix())
    else:
        raise Error("usage: moderne-boot theme list | add <folder|archive> [--name N] | remove <name>")
    return 0


def preset(args):
    from . import preset as codes
    if args[:1] == ["export"]:
        return codes.export(prefix())
    if args[:1] == ["import"] and len(args) >= 2:
        return codes.import_code(args[1], prefix(), dry_run="--dry-run" in args)
    raise Error("usage: moderne-boot preset export | import <code> [--dry-run]")
