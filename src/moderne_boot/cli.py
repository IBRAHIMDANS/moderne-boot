import argparse
import os
import sys

from . import __version__, config
from .system import Error

USAGE = """moderne-boot [command]

  (no command)            settings menu in the terminal
  gui                     settings window
  install [KEY=value...]  apply the theme (as root)
  install --dry-run [...] show what install would change, without changing anything
  uninstall               restore the original boot menu (as root)
  test [--screenshot F]   open the real menu in a virtual machine
  entries                 list the boot menu entries
  reboot <entry>          boot <entry> once, then the usual default
  refind [--uninstall]    rEFInd theme (as root)
  config                  print the current settings
"""


def parse_overrides(pairs):
    overrides = {}
    for pair in pairs:
        key, sep, value = pair.partition("=")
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
        from .installer import uninstall
        uninstall(prefix())
    elif command == "entries":
        from .installer import list_entries
        print("\n".join(list_entries(prefix())))
    elif command == "filter-entries":
        from .installer import filter_entries
        sys.stdout.write(filter_entries(sys.stdin.read(), prefix()))
    elif command == "reboot":
        from .reboot import reboot_into
        if not args:
            raise Error("usage: moderne-boot reboot <entry>   (see: moderne-boot entries)")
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
    elif command == "gui":
        from .gui import main as gui
        return gui(args)
    elif command in ("", "tui"):
        from .tui import main as tui
        return tui()
    else:
        raise Error(f"unknown command '{command}'\n\n{USAGE}")
    return 0
