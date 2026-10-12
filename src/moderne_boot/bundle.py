import zipapp
from pathlib import Path

from .resources import PACKAGE


def keep(path):
    return "__pycache__" not in path.parts and path.suffix != ".pyc"


def build(target):
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    zipapp.create_archive(PACKAGE.parent, target, interpreter="/usr/bin/python3",
                          main="moderne_boot.cli:main", filter=lambda p: p.parts[0] == "moderne_boot" and keep(p),
                          compressed=True)
    target.chmod(0o755)
    return target
