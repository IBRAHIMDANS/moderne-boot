import re
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path

from .config import STYLES, external_styles, themes_dir
from .system import Error

MAX_SIZE = 100 * 1024 * 1024


def safe_name(name):
    name = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-")
    if not name:
        raise Error("could not derive a theme name: pass --name")
    if name in STYLES:
        raise Error(f"'{name}' is a built-in style: pass another --name")
    return name


def inside(base, member):
    target = (base / member).resolve()
    return target == base or base in target.parents


def extract(archive, dest):
    total = 0
    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as bundle:
            for info in bundle.infolist():
                total += info.file_size
                if total > MAX_SIZE or not inside(dest, info.filename):
                    raise Error(f"refusing {archive}: too large or unsafe paths")
            bundle.extractall(dest)
        return
    if not tarfile.is_tarfile(archive):
        raise Error(f"{archive} is not a folder, a .zip or a .tar archive")
    with tarfile.open(archive) as bundle:
        members = []
        for member in bundle.getmembers():
            if member.issym() or member.islnk() or member.isdev():
                continue
            total += member.size
            if total > MAX_SIZE or not inside(dest, member.name):
                raise Error(f"refusing {archive}: too large or unsafe paths")
            members.append(member)
        try:
            bundle.extractall(dest, members=members, filter="data")
        except TypeError:
            bundle.extractall(dest, members=members)


def find_theme(folder):
    found = sorted(folder.rglob("theme.txt"), key=lambda p: len(p.parts))
    if not found:
        raise Error("no theme.txt found: this is not a GRUB theme")
    return found[0].parent


def add(source, name="", prefix=""):
    source = Path(source).expanduser()
    if not source.exists():
        raise Error(f"{source} not found")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        if source.is_dir():
            folder = find_theme(source)
        else:
            extract(source, work)
            folder = find_theme(work)
        default = folder.name if folder != work else source.name.split(".")[0]
        name = safe_name(name or default)
        target = themes_dir(prefix) / name
        if target.exists():
            shutil.rmtree(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(folder, target, symlinks=False, ignore=shutil.ignore_patterns("*.sh", "install*", ".git"))
    print(f"Theme '{name}' added. Use it with: sudo moderne-boot install STYLE={name}")
    print("It also appears in the boot-time Theme menu, next to the built-in styles.")
    return name


def remove(name, prefix=""):
    target = themes_dir(prefix) / name
    if name not in external_styles(prefix):
        raise Error(f"no imported theme named '{name}' (see: moderne-boot theme list)")
    shutil.rmtree(target)
    print(f"Theme '{name}' removed. Run 'sudo moderne-boot install' to update the boot menu.")


def listing(prefix=""):
    print("Built-in: " + ", ".join(STYLES))
    imported = external_styles(prefix)
    print("Imported: " + (", ".join(imported) if imported else "none (add one: sudo moderne-boot theme add <folder|archive>)"))
