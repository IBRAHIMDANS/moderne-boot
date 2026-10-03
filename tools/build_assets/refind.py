from PIL import Image, ImageDraw, ImageFont

from backgrounds import background
from common import ACCENTS, FONT_MONO, OUT, SCALES, SS, WHITE, rounded
from icons import render_icon


REFIND_BIG = {
    "os_ubuntu": "ubuntu", "os_kubuntu": "ubuntu", "os_xubuntu": "ubuntu", "os_lubuntu": "ubuntu",
    "os_win": "windows", "os_win8": "windows", "os_debian": "debian", "os_fedora": "fedora",
    "os_redhat": "fedora", "os_arch": "arch", "os_linuxmint": "linuxmint", "os_manjaro": "manjaro",
    "os_opensuse": "opensuse", "os_suse": "opensuse", "os_elementary": "elementary",
    "os_linux": "linux", "os_unknown": "os", "os_uefi": "efi", "boot_linux": "linux", "boot_win": "windows",
}
REFIND_SMALL = {
    "func_reset": "reboot", "func_shutdown": "shutdown", "func_firmware": "efi", "func_exit": "os",
    "func_about": "efi", "func_bootorder": "efi", "func_hidden": "efi", "tool_shell": "linux",
    "tool_memtest": "memtest", "tool_rescue": "recovery", "tool_windows_rescue": "recovery",
    "tool_mok_tool": "efi", "tool_part": "efi", "tool_fwupdate": "efi",
}


def refind_font(out, size):
    cell = (size * 6 + 5) // 10
    chars = "".join(chr(c) for c in range(32, 127)) + "?"
    img = Image.new("RGBA", (cell * len(chars), size), (0, 0, 0, 0))
    font = ImageFont.truetype(FONT_MONO, int(size * 0.95))
    d = ImageDraw.Draw(img)
    for i, ch in enumerate(chars):
        d.text((i * cell + cell / 2, size / 2), ch, font=font, fill=(0, 0, 0, 255), anchor="mm")
    img.save(out / f"font-{size}.png")


def refind_arrows(icons, size):
    big = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    c, h, w = size * SS / 2, size * SS * 0.22, size * SS * 0.07
    d.line([(c - h / 2, c - h), (c + h / 2, c), (c - h / 2, c + h)], fill=WHITE, width=int(w), joint="curve")
    for x, y in ((c - h / 2, c - h), (c - h / 2, c + h), (c + h / 2, c)):
        d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=WHITE)
    right = big.resize((size, size), Image.LANCZOS)
    right.save(icons / "arrow_right.png")
    right.transpose(Image.FLIP_LEFT_RIGHT).save(icons / "arrow_left.png")


def refind_about(icons, size):
    tile = rounded(size, size, size // 4, (255, 255, 255, 22), (255, 255, 255, 50), max(1, size // 96))
    big = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    n, w = size * SS, size * SS * 0.045
    r = n * 0.27
    d.ellipse((n / 2 - r, n / 2 - r, n / 2 + r, n / 2 + r), outline=WHITE, width=int(w))
    d.ellipse((n / 2 - w * 0.8, n * 0.36 - w * 0.8, n / 2 + w * 0.8, n * 0.36 + w * 0.8), fill=WHITE)
    d.rounded_rectangle((n / 2 - w / 2, n * 0.45, n / 2 + w / 2, n * 0.64), radius=w / 2, fill=WHITE)
    tile.alpha_composite(big.resize((size, size), Image.LANCZOS))
    tile.save(icons / "func_about.png")


def build_refind():
    root = OUT / "refind"
    icons = root / "icons"
    icons.mkdir(parents=True, exist_ok=True)
    for mapping, size in ((REFIND_BIG, 256), (REFIND_SMALL, 96)):
        for name, ours in mapping.items():
            tile = rounded(size, size, size // 4, (255, 255, 255, 22), (255, 255, 255, 50), max(1, size // 96))
            glyph = render_icon(ours, int(size * 0.6), chip=False)
            tile.alpha_composite(glyph, ((size - glyph.width) // 2, (size - glyph.height) // 2))
            tile.save(icons / f"{name}.png")
    refind_arrows(icons, 64)
    refind_about(icons, 96)
    for name, s in SCALES.items():
        background(1920 * s, 1080 * s, s).save(root / f"background-{name}.png", optimize=True)
        refind_font(root, 22 * s)
        for accent, rgb in ACCENTS.items():
            acc = root / "accent" / accent
            acc.mkdir(parents=True, exist_ok=True)
            rounded(144 * s, 144 * s, 28 * s, rgb + (110,), rgb + (255,), 2 * s).save(acc / f"selection-big-{name}.png")
            rounded(64 * s, 64 * s, 16 * s, rgb + (110,), rgb + (255,), 2 * s).save(acc / f"selection-small-{name}.png")
