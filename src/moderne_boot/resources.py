import os
import sys
import zipfile
from pathlib import Path

from . import __version__

PACKAGE = Path(__file__).resolve().parent


def archive():
    path = Path(sys.argv[0]).resolve()
    if path.is_file() and zipfile.is_zipfile(path) and not (PACKAGE / "data").is_dir():
        return path
    return None


def cache_root():
    if os.geteuid() == 0:
        return Path("/var/cache/moderne-boot")
    return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "moderne-boot"


def extract(path):
    target = cache_root() / f"data-{__version__}-{int(path.stat().st_mtime)}"
    done = target / ".complete"
    if not done.exists():
        with zipfile.ZipFile(path) as bundle:
            for name in bundle.namelist():
                if name.startswith("moderne_boot/data/") and not name.endswith("/"):
                    dest = target / name[len("moderne_boot/data/"):]
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(bundle.read(name))
        done.touch()
    return target


def data_dir():
    override = os.environ.get("MODERNE_DATA")
    if override:
        return Path(override)
    if (PACKAGE / "data").is_dir():
        return PACKAGE / "data"
    bundle = archive()
    if bundle:
        return extract(bundle)
    raise SystemExit("ERROR: theme data not found: run 'make assets' first")
