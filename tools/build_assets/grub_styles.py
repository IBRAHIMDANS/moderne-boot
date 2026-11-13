from PIL import Image, ImageDraw

from backgrounds import background, constellation_background, hud_background, light_background
from common import ACCENTS, ASSETS, CONTRAST, DARK, HUD_MONO, HUD_MONO_BOLD, LIGHT, SCALES, SS, rounded, slice9
from fonts import build_font
from icons import DARK_INK, build_icons


def theme_template(s, pal=DARK):
    return f"""title-text: ""
@DESKTOP@
desktop-color: "{pal['desktop']}"
terminal-font: "Moderne Regular {16 * s}"
terminal-box: "term_*.png"
terminal-left: "{48 * s}"
terminal-top: "{48 * s}"
terminal-width: "100%-{96 * s}"
terminal-height: "100%-{96 * s}"
terminal-border: "0"

+ label {{
  top = 20%
  left = @PANEL_LEFT@
  width = 40%
  height = {60 * s}
  align = "center"
  text = "@TITLE@"
  font = "Moderne Bold {40 * s}"
  color = "{pal['title']}"
}}

+ boot_menu {{
  left = @PANEL_LEFT@
  top = 30%
  width = 40%
  height = @MENU_H@
  menu_pixmap_style = "menu_*.png"
  item_font = "Moderne Regular {22 * s}"
  item_color = "{pal['item']}"
  selected_item_font = "Moderne Bold {22 * s}"
  selected_item_color = "{pal['selected']}"
  item_pixmap_style = "item_*.png"
  selected_item_pixmap_style = "select_*.png"
  item_height = {40 * s}
  item_padding = {24 * s}
  item_spacing = {16 * s}
  item_icon_space = {14 * s}
  icon_width = {32 * s}
  icon_height = {32 * s}
  scrollbar = @SCROLLBAR@
  scrollbar_frame = "scroll_frame_*.png"
  scrollbar_thumb = "scroll_thumb_*.png"
  scrollbar_width = {4 * s}
  scrollbar_slice = "east"
}}

@COUNTDOWN@
+ label {{
  top = 92%
  left = 0
  width = 100%
  height = {24 * s}
  align = "center"
  text = "@HINTS@"
  font = "Moderne Regular {16 * s}"
  color = "{pal['hints']}"
}}

+ label {{
  top = 92%+{28 * s}
  left = 0
  width = 100%
  height = {24 * s}
  align = "center"
  text = "@SHORTCUTS@"
  font = "Moderne Regular {16 * s}"
  color = "{pal['shortcuts']}"
}}

+ label {{
  top = 92%
  left = 100%-{220 * s}
  width = {200 * s}
  height = {24 * s}
  align = "right"
  text = "@VERSION@"
  font = "Moderne Regular {16 * s}"
  color = "{pal['version']}"
}}

+ label {{
  top = 92%
  left = {20 * s}
  width = {460 * s}
  height = {24 * s}
  align = "left"
  text = "Made by @ibrahimdans (Ibrahima DANSOKO)"
  font = "Moderne Regular {16 * s}"
  color = "{pal['version']}"
}}
"""


def countdown_bar(s, pal=DARK):
    return f"""+ progress_bar {{
  id = "__timeout__"
  left = @BAR_LEFT@
  top = @BAR_TOP@
  width = 24%
  height = {28 * s}
  show_text = false
  bar_style = "progress_bg_*.png"
  highlight_style = "progress_fg_*.png"
}}

+ label {{
  id = "__timeout__"
  top = @LABEL_TOP@
  left = @PANEL_LEFT@
  width = 40%
  height = {24 * s}
  align = "center"
  text = "@TIMEOUT@"
  font = "Moderne Regular {16 * s}"
  color = "{pal['timeout']}"
}}
"""


def countdown_ring(s, pal=DARK):
    return f"""+ circular_progress {{
  id = "__timeout__"
  left = @RING_LEFT@-{36 * s}
  top = @BAR_TOP@
  width = {72 * s}
  height = {72 * s}
  num_ticks = 48
  ticks_disappear = true
  center_bitmap = "ring_center.png"
  tick_bitmap = "ring_tick.png"
}}

+ label {{
  id = "__timeout__"
  top = @RING_LABEL_TOP@
  left = @RING_LEFT@-{36 * s}
  width = {72 * s}
  height = {32 * s}
  align = "center"
  text = "%d"
  font = "Moderne Bold {22 * s}"
  color = "{pal['ring']}"
}}
"""


def ring_center(size, radius, color, width):
    img = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
    c = size * SS / 2
    r = radius * SS
    ImageDraw.Draw(img).ellipse((c - r, c - r, c + r, c + r), outline=color, width=width * SS)
    return img.resize((size, size), Image.LANCZOS)


def dot(size, color):
    return rounded(size, size, size // 2, color)


def build_scale(name, s):
    out = ASSETS / name
    out.mkdir(parents=True, exist_ok=True)
    background(1920 * s, 1080 * s, s).save(out / "background.png", optimize=True)
    slice9(rounded(64 * s, 64 * s, 20 * s, (255, 255, 255, 14), (255, 255, 255, 32), s), out, "menu", 22 * s)
    slice9(Image.new("RGBA", (32 * s, 32 * s), (0, 0, 0, 0)), out, "item", 8 * s)
    slice9(Image.new("RGBA", (144 * s, 144 * s), (0, 0, 0, 255)), out, "term", 48 * s)
    slice9(rounded(8 * s, 28 * s, 2 * s, (255, 255, 255, 34), band=(12 * s, 4 * s)), out, "progress_bg", 3 * s, 12 * s)
    slice9(Image.new("RGBA", (3 * s, 3 * s), (0, 0, 0, 0)), out, "scroll_frame", s)
    build_icons(out / "icons", 32 * s)
    build_icons(out / "icons-mono", 32 * s, brand=False)
    style = ASSETS / "styles" / "moderne" / name
    style.mkdir(parents=True, exist_ok=True)
    (style / "theme.txt.in").write_text(theme_template(s).replace("@COUNTDOWN@", countdown_bar(s)))
    (style / "theme-ring.txt.in").write_text(theme_template(s).replace("@COUNTDOWN@", countdown_ring(s)))
    ring_center(72 * s, 30 * s, (255, 255, 255, 30), 2 * s).save(style / "ring_center.png")
    for accent, rgb in ACCENTS.items():
        acc = ASSETS / "accent" / accent / name
        acc.mkdir(parents=True, exist_ok=True)
        slice9(rounded(32 * s, 32 * s, 8 * s, rgb + (220,)), acc, "select", 8 * s)
        slice9(rounded(6 * s, 4 * s, 2 * s, rgb + (255,)), acc, "progress_fg", 2 * s, 1 * s)
        slice9(rounded(4 * s, 8 * s, 2 * s, rgb + (200,)), acc, "scroll_thumb", 1 * s, 3 * s)
        dot(6 * s, rgb + (255,)).save(acc / "ring_tick.png")


def build_light(name, s):
    out = ASSETS / "styles" / "light" / name
    out.mkdir(parents=True, exist_ok=True)
    light_background(1920 * s, 1080 * s, s).save(out / "background.png", optimize=True)
    slice9(rounded(64 * s, 64 * s, 20 * s, (255, 255, 255, 170), (40, 50, 90, 30), s), out, "menu", 22 * s)
    slice9(rounded(8 * s, 28 * s, 2 * s, (40, 50, 90, 40), band=(12 * s, 4 * s)), out, "progress_bg", 3 * s, 12 * s)
    build_icons(out / "icons", 32 * s, DARK_INK)
    build_icons(out / "icons-mono", 32 * s, DARK_INK, brand=False)
    ring_center(72 * s, 30 * s, (40, 50, 90, 40), 2 * s).save(out / "ring_center.png")
    (out / "theme.txt.in").write_text(theme_template(s, LIGHT).replace("@COUNTDOWN@", countdown_bar(s, LIGHT)))
    (out / "theme-ring.txt.in").write_text(theme_template(s, LIGHT).replace("@COUNTDOWN@", countdown_ring(s, LIGHT)))


YELLOW = (255, 212, 0)


def contrast_template(s, countdown):
    text = theme_template(s, CONTRAST).replace("@COUNTDOWN@", countdown)
    text = text.replace(f'item_font = "Moderne Regular {22 * s}"', f'item_font = "Moderne Bold {22 * s}"')
    text = text.replace(f'font = "Moderne Regular {16 * s}"', f'font = "Moderne Regular {20 * s}"')
    return text.replace(f"item_height = {40 * s}", f"item_height = {44 * s}")


def build_contrast(name, s):
    out = ASSETS / "styles" / "contrast" / name
    out.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (1920 * s, 1080 * s), (0, 0, 0)).save(out / "background.png", optimize=True)
    slice9(rounded(64 * s, 64 * s, 20 * s, (0, 0, 0, 255), (255, 255, 255, 255), 2 * s), out, "menu", 22 * s)
    slice9(rounded(32 * s, 32 * s, 8 * s, YELLOW + (255,)), out, "select", 8 * s)
    slice9(rounded(8 * s, 28 * s, 2 * s, (255, 255, 255, 90), band=(12 * s, 4 * s)), out, "progress_bg", 3 * s, 12 * s)
    slice9(rounded(6 * s, 4 * s, 2 * s, YELLOW + (255,)), out, "progress_fg", 2 * s, 1 * s)
    slice9(rounded(4 * s, 8 * s, 2 * s, YELLOW + (255,)), out, "scroll_thumb", 1 * s, 3 * s)
    dot(6 * s, YELLOW + (255,)).save(out / "ring_tick.png")
    ring_center(72 * s, 30 * s, (255, 255, 255, 90), 2 * s).save(out / "ring_center.png")
    build_icons(out / "icons", 32 * s)
    build_icons(out / "icons-mono", 32 * s, brand=False)
    (out / "theme.txt.in").write_text(contrast_template(s, countdown_bar(s, CONTRAST)))
    (out / "theme-ring.txt.in").write_text(contrast_template(s, countdown_ring(s, CONTRAST)))


def sidebar_template(s):
    return f"""title-text: ""
@DESKTOP@
desktop-color: "#04050f"
terminal-font: "Moderne Regular {16 * s}"
terminal-box: "term_*.png"
terminal-left: "{48 * s}"
terminal-top: "{48 * s}"
terminal-width: "100%-{96 * s}"
terminal-height: "100%-{96 * s}"
terminal-border: "0"

+ boot_menu {{
  left = 0
  top = 0
  width = {SIDEBAR_W * s}
  height = 100%
  menu_pixmap_style = "menu_*.png"
  item_font = "Moderne Regular {20 * s}"
  item_color = "#aab2d6"
  selected_item_font = "Moderne Bold {20 * s}"
  selected_item_color = "#ffffff"
  item_pixmap_style = "item_*.png"
  selected_item_pixmap_style = "select_*.png"
  item_height = {40 * s}
  item_padding = 0
  item_spacing = {16 * s}
  item_icon_space = {14 * s}
  icon_width = {32 * s}
  icon_height = {32 * s}
  scrollbar = @SCROLLBAR@
  scrollbar_frame = "scroll_frame_*.png"
  scrollbar_thumb = "scroll_thumb_*.png"
  scrollbar_width = {4 * s}
  scrollbar_slice = "east"
}}

+ label {{
  top = {56 * s}
  left = {40 * s}
  width = {400 * s}
  height = {24 * s}
  text = "@VERSION@"
  font = "Moderne Regular {16 * s}"
  color = "#7f88b8"
}}

+ label {{
  top = 100%-{48 * s}
  left = 100%-{500 * s}
  width = {460 * s}
  height = {24 * s}
  align = "right"
  text = "Made by @ibrahimdans (Ibrahima DANSOKO)"
  font = "Moderne Regular {16 * s}"
  color = "#5c6488"
}}

+ label {{
  top = 100%-{96 * s}
  left = {40 * s}
  width = {(SIDEBAR_W - 64) * s}
  height = {24 * s}
  text = "@HINTS@"
  font = "Moderne Regular {16 * s}"
  color = "#8f97c4"
}}

+ label {{
  top = 100%-{68 * s}
  left = {40 * s}
  width = {(SIDEBAR_W - 64) * s}
  height = {24 * s}
  text = "@SHORTCUTS@"
  font = "Moderne Regular {16 * s}"
  color = "#6f77a4"
}}

+ label {{
  top = 40%
  left = {SIDEBAR_W * s}
  width = 100%-{SIDEBAR_W * s}
  height = {60 * s}
  align = "center"
  text = "@TITLE@"
  font = "Moderne Bold {40 * s}"
  color = "#ffffff"
}}

+ progress_bar {{
  id = "__timeout__"
  left = 50%+{(SIDEBAR_W // 2 - 240) * s}
  top = 40%+{84 * s}
  width = {480 * s}
  height = {28 * s}
  show_text = false
  bar_style = "progress_bg_*.png"
  highlight_style = "progress_fg_*.png"
}}

+ label {{
  id = "__timeout__"
  top = 40%+{116 * s}
  left = {SIDEBAR_W * s}
  width = 100%-{SIDEBAR_W * s}
  height = {24 * s}
  align = "center"
  text = "@TIMEOUT@"
  font = "Moderne Regular {16 * s}"
  color = "#b8c0e6"
}}
"""


def hud_template(s):
    return f"""title-text: ""
@DESKTOP@
desktop-color: "#030805"
terminal-font: "ModerneMono Regular {16 * s}"
terminal-box: "term_*.png"
terminal-left: "{48 * s}"
terminal-top: "{48 * s}"
terminal-width: "100%-{96 * s}"
terminal-height: "100%-{96 * s}"
terminal-border: "0"

+ label {{
  top = {64 * s}
  left = {72 * s}
  width = 50%
  height = {24 * s}
  text = "// @VERSION@"
  font = "ModerneMono Regular {16 * s}"
  color = "#4f9a5c"
}}

+ label {{
  top = 100%-{84 * s}
  left = 100%-{532 * s}
  width = {460 * s}
  height = {24 * s}
  align = "right"
  text = "Made by @ibrahimdans (Ibrahima DANSOKO)"
  font = "ModerneMono Regular {16 * s}"
  color = "#2f5e38"
}}

+ circular_progress {{
  id = "__timeout__"
  left = 30%-{150 * s}
  top = 48%-{150 * s}
  width = {300 * s}
  height = {300 * s}
  num_ticks = 60
  ticks_disappear = true
  center_bitmap = "ring_center.png"
  tick_bitmap = "ring_tick.png"
}}

+ label {{
  id = "__timeout__"
  top = 48%-{36 * s}
  left = 30%-{150 * s}
  width = {300 * s}
  height = {72 * s}
  align = "center"
  text = "%d"
  font = "ModerneMono Bold {56 * s}"
  color = "#b6ff9a"
}}

+ label {{
  top = 48%+{220 * s}
  left = 30%-{360 * s}
  width = {720 * s}
  height = {28 * s}
  align = "center"
  text = "@TITLE@"
  font = "ModerneMono Bold {22 * s}"
  color = "#b6ff9a"
}}

+ boot_menu {{
  left = 58%
  top = 28%
  width = 32%
  height = 44%
  menu_pixmap_style = "menu_*.png"
  item_font = "ModerneMono Regular {20 * s}"
  item_color = "#4f9a5c"
  selected_item_font = "ModerneMono Bold {20 * s}"
  selected_item_color = "#c8ffb0"
  item_pixmap_style = "item_*.png"
  selected_item_pixmap_style = "select_*.png"
  item_height = {36 * s}
  item_padding = 0
  item_spacing = {12 * s}
  item_icon_space = {14 * s}
  icon_width = {24 * s}
  icon_height = {24 * s}
  scrollbar = @SCROLLBAR@
  scrollbar_frame = "scroll_frame_*.png"
  scrollbar_thumb = "scroll_thumb_*.png"
  scrollbar_width = {3 * s}
  scrollbar_slice = "east"
}}

+ label {{
  top = 100%-{112 * s}
  left = {72 * s}
  width = 70%
  height = {24 * s}
  text = "@HINTS@"
  font = "ModerneMono Regular {16 * s}"
  color = "#3f7a4a"
}}

+ label {{
  top = 100%-{84 * s}
  left = {72 * s}
  width = 70%
  height = {24 * s}
  text = "@SHORTCUTS@"
  font = "ModerneMono Regular {16 * s}"
  color = "#2f5e38"
}}
"""


SIDEBAR_W = 600
SIDEBAR_PADS = {"left": 40, "right": 24, "top": 120, "bottom": 120}
HUD_GREEN = (120, 255, 140)


def build_sidebar(name, s):
    out = ASSETS / "styles" / "sidebar" / name
    out.mkdir(parents=True, exist_ok=True)
    constellation_background(1920 * s, 1080 * s, s).save(out / "background.png", optimize=True)
    p = {k: v * s for k, v in SIDEBAR_PADS.items()}
    col = Image.new("RGBA", (p["left"] + p["right"] + 8 * s, p["top"] + p["bottom"] + 8 * s), (255, 255, 255, 14))
    ImageDraw.Draw(col).rectangle((col.width - s, 0, col.width - 1, col.height), fill=(255, 255, 255, 40))
    w, h = col.size
    xs, ys = (0, p["left"], w - p["right"], w), (0, p["top"], h - p["bottom"], h)
    names = (("nw", "n", "ne"), ("w", "c", "e"), ("sw", "s", "se"))
    for r in range(3):
        for c in range(3):
            col.crop((xs[c], ys[r], xs[c + 1], ys[r + 1])).save(out / f"menu_{names[r][c]}.png")
    (out / "theme.txt.in").write_text(sidebar_template(s))
    for accent, rgb in ACCENTS.items():
        acc = ASSETS / "styles" / "sidebar" / "accent" / accent / name
        acc.mkdir(parents=True, exist_ok=True)
        slice9(rounded(32 * s, 32 * s, 8 * s, rgb + (70,), rgb + (255,), s), acc, "select", 8 * s)


def build_hud(name, s):
    out = ASSETS / "styles" / "hud" / name
    out.mkdir(parents=True, exist_ok=True)
    hud_background(1920 * s, 1080 * s, s).save(out / "background.png", optimize=True)
    slice9(Image.new("RGBA", (24 * s, 24 * s), (0, 0, 0, 0)), out, "menu", 8 * s)
    slice9(rounded(32 * s, 32 * s, 2 * s, HUD_GREEN + (34,), HUD_GREEN + (230,), s), out, "select", 8 * s)
    slice9(rounded(4 * s, 8 * s, 2 * s, HUD_GREEN + (200,)), out, "scroll_thumb", 1 * s, 3 * s)
    ring_center(300 * s, 128 * s, HUD_GREEN + (60,), 2 * s).save(out / "ring_center.png")
    dot(6 * s, HUD_GREEN + (255,)).save(out / "ring_tick.png")
    for size in (16, 20):
        build_font(out, HUD_MONO, size * s, "Regular", "ModerneMono")
    for size in (20, 22, 56):
        build_font(out, HUD_MONO_BOLD, size * s, "Bold", "ModerneMono")
    build_icons(out / "icons", 24 * s, HUD_GREEN, brand=False)
    (out / "theme.txt.in").write_text(hud_template(s))


def build_dense_menu():
    for name, s in SCALES.items():
        out = ASSETS / "dense" / name
        out.mkdir(parents=True, exist_ok=True)
        slice9(rounded(64 * s, 64 * s, 20 * s, (8, 9, 18, 200), (255, 255, 255, 40), s), out, "menu", 22 * s)



def build_grub():
    for name, s in SCALES.items():
        build_scale(name, s)
        build_sidebar(name, s)
        build_light(name, s)
        build_hud(name, s)
        build_contrast(name, s)
    build_dense_menu()
