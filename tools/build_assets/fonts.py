import subprocess

from common import ASSETS, BOLD_SIZES, FAMILIES, REGULAR_SIZES, SCALES


def build_font(out, ttf, size, style, family="Moderne"):
    path = out / f"{family.lower()}_{style.lower()}_{size}.pf2"
    subprocess.run(["grub-mkfont", "-n", family, "-s", str(size), "-o", str(path), ttf], check=True)
    expected = f"{family} {style} {size}".encode()
    if expected not in path.read_bytes():
        raise SystemExit(f"{path.name}: GRUB font name is not '{expected.decode()}' (check the TTF style)")


def build_fonts():
    for family, (regular, bold) in FAMILIES.items():
        for name, s in SCALES.items():
            out = ASSETS / "fonts" / family / name
            out.mkdir(parents=True, exist_ok=True)
            for size in REGULAR_SIZES:
                build_font(out, str(regular), size * s, "Regular")
            for size in BOLD_SIZES:
                build_font(out, str(bold), size * s, "Bold")
