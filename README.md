<p align="center">
  <img src="src/moderne_boot/icon.svg" alt="Moderne Boot logo" width="112" height="112">
</p>

<h1 align="center">Moderne Boot</h1>

<p align="center">
  <b>A modern boot theme for GRUB, Plymouth and rEFInd, and the app to set it up.</b><br>
  Preview it before it touches anything, keep it after every GRUB update, undo it in one command.
</p>

<p align="center">
  <a href="https://github.com/IBRAHIMDANS/moderne-boot/releases/latest"><img src="https://img.shields.io/github/v/release/IBRAHIMDANS/moderne-boot?label=release&color=7c5cff" alt="Latest release"></a>
  <a href="https://github.com/IBRAHIMDANS/moderne-boot/releases"><img src="https://img.shields.io/github/downloads/IBRAHIMDANS/moderne-boot/total?color=2f80ed" alt="Downloads"></a>
  <a href="https://github.com/IBRAHIMDANS/moderne-boot/actions/workflows/ci.yml"><img src="https://github.com/IBRAHIMDANS/moderne-boot/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <img src="https://img.shields.io/badge/tested%20on-GRUB%202.12-27ae60" alt="Tested on GRUB 2.12">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
</p>

<p align="center">
  <a href="README.fr.md">Version française</a>
</p>

<p align="center">
  <img src="docs/screenshots/default.png" alt="The Moderne GRUB menu: a translucent panel on a dark violet gradient, Ubuntu selected" width="820"><br>
  <sub>Gradient background, translucent menu, one icon per system, an accent color for the selection and the countdown.</sub>
</p>

| Custom background | Plymouth (disk unlock) | rEFInd variant |
| --- | --- | --- |
| ![](docs/screenshots/custom-background.png) | ![](docs/screenshots/plymouth.png) | ![](docs/screenshots/refind.png) |

<p align="center">
  <a href="https://github.com/IBRAHIMDANS/moderne-boot/releases/latest"><img src="https://img.shields.io/badge/Download-.deb%20%C2%B7%20single%20file-7c5cff?style=for-the-badge&logo=linux&logoColor=white" alt="Download the latest release"></a>
</p>

<p align="center">
  <a href="#install-grub--plymouth">Install</a>
  ·
  <a href="#styles">Styles</a>
  ·
  <a href="#troubleshooting">Troubleshooting</a>
  ·
  <a href="CHANGELOG.md">Changelog</a>
  ·
  <a href="https://github.com/IBRAHIMDANS/moderne-boot/issues/new/choose">Report a bug</a>
</p>

<p align="center">
  <sub>If it made your boot screen nicer, a ⭐ on GitHub helps other people find it.</sub>
</p>

## Quick start

```bash
sudo apt install ./moderne-boot_1.0.1_all.deb   # Debian, Ubuntu, Mint, Pop!_OS…
moderne-boot install --dry-run                  # see what would change, nothing is touched
moderne-boot                                    # pick a style, then « Apply »
```

Or open **Moderne Boot** from the applications menu. No package? The single-file binary from the
Releases page runs as is: `chmod +x moderne-boot && ./moderne-boot` ([details](#install-grub--plymouth)).

## Contents

- [What sets it apart](#what-sets-it-apart) · [Features](#features) · [Settings manager](#settings-manager) · [Styles](#styles)
- [Install](#install-grub--plymouth) · [Keeping it healthy](#keeping-it-healthy) · [Share your setup](#share-your-setup) · [rEFInd variant](#refind-variant)
- [Troubleshooting](#troubleshooting) · [Development](#development) · [Technical notes](#technical-notes) · [License](#license)

## What sets it apart

Most GRUB themes are a folder of images and a `theme.txt` you copy by hand. moderne-boot manages the
whole boot menu around the theme:

- **Preview before touching anything**: `moderne-boot install --dry-run` shows every file it would
  change, the diff of `/etc/default/grub` and the menu as it will look; `moderne-boot test` opens the
  real menu in a virtual machine.
- **Survives GRUB updates**: a package manager hook puts the theme, short names and hidden entries
  back after each GRUB update (`apt` and `pacman`), and `moderne-boot doctor` explains what is wrong
  when the menu does not show up.
- **Any theme, with all the extras**: `moderne-boot theme add` imports any GRUB theme from a folder
  or an archive; it gets the short names, hidden entries, password, Reboot / Shut down entries and the
  boot-time theme switch like the built-in styles.
- **Undo in one command**: every change of settings is kept, `moderne-boot rollback` goes back.
- **Share a setup in one line**: `moderne-boot preset export` prints a short `mb1:` code that anyone
  can apply with `moderne-boot preset import`.
- **Clean entries**: rename any entry, give it an icon, hide the ones you never use, and Btrfs
  snapshots (grub-btrfs, Timeshift) get a short « Snapshots » entry with its own icon.
- **Accessible**: a high contrast style with larger text.

## Features

- **GRUB theme** with icons for Ubuntu, Windows, Debian, Fedora, Arch, Mint, Manjaro, Pop!_OS,
  openSUSE, Kali, elementary, firmware, recovery, memtest, reboot and shut down (system logos in
  their colors, or all monochrome)
- **Short entry names**: « Ubuntu · advanced options », « Linux 6.8.0-155 · recovery »,
  « Memory test » instead of the long default titles; memory test, advanced options and UEFI
  settings can be hidden
- **5 accent colors**: violet, blue (`bleu`), green (`vert`), orange, pink (`rose`)
- **HiDPI / 4K** variant, picked automatically from the screen resolution
- **6 languages** (en, fr, es, de, it, pt), detected from the system locale
- **Menu sized to its entries**, with a scrollbar only when needed
- **Windows detection** (os-prober) with a short « Windows » entry when it is the only other system
- **Reboot / Shut down** entries, **remember last choice** (only where GRUB can save it)
- **Custom background**, darkened automatically to keep the menu readable
- **Plymouth splash** matching the theme, with progress bar, messages and password prompt for
  encrypted disks
- **Background folder**: a different image at each boot
- **rEFInd variant** with large OS tiles
- One-command install and a clean uninstall that restores your previous settings

## Settings manager

After the first install, two tools are available on the system, so the downloaded folder is no longer
needed:

- **`moderne-boot`**: keyboard menus in the terminal (style, color, font, countdown, timeout,
  language, title, background, icons, panel position, default system, hidden entries, edit
  password, options, preview, test, export/import, apply, reboot into…, uninstall). Works over SSH.
- **Moderne Boot** (applications menu, or `moderne-boot gui`): GTK 4 / libadwaita window with a
  style preview and an « Exact preview » button that captures the real menu with the current
  settings. « Apply » asks for the administrator password.

<p align="center">
  <img src="docs/screenshots/gui-window.png" alt="The Moderne Boot window: a live preview of the boot menu on the left, style, color, font and menu options on the right" width="760">
</p>

- **`moderne-boot test`** (« Test » in both managers): builds the theme with the chosen settings
  and opens the real GRUB menu, with this computer's entries, in a QEMU window. Nothing is changed
  on the system. It needs QEMU, OVMF, xorriso, mtools and the GRUB EFI modules: when some are
  missing, both managers list them and offer to install them (or run `sudo moderne-boot test --install-deps`).

Settings can be exported to a file and imported on another computer.

**Reboot into another system once**, without changing the default (uses `grub-reboot`):

```bash
moderne-boot entries          # list the menu entries
moderne-boot reboot windows   # first entry containing "windows"
```

Also in the terminal menu and in the window's menu (« Reboot into… »).

Keyboard shortcuts in the GRUB menu: `x` Windows, `t` Theme, `r` Reboot, `s` Shut down (same keys
on QWERTY, AZERTY and QWERTZ keyboards). They are listed under the menu.

Both read and write `/etc/moderne-boot.conf`: running `moderne-boot install` again without options keeps the
previous settings. Variables given on the command line take priority over that file.

## Switching theme at boot

The menu has a **Theme** entry that opens Moderne / Moderne · Light / Sidebar / HUD. The choice reloads the menu
immediately and is remembered for the next boots (only where GRUB can save it, see
[Troubleshooting](#troubleshooting)). Disable with `STYLE_MENU=0`. The Plymouth splash keeps the
style chosen at install time.

## Styles

Five layouts, picked with `STYLE=` at install time, plus any imported theme. The Plymouth splash
follows the same style.

| `moderne` (here with `COUNTDOWN=ring`) | `light` |
| --- | --- |
| ![moderne](docs/screenshots/style-moderne-ring.png) | ![light](docs/screenshots/style-light.png) |
| **`sidebar`** | **`hud`** |
| ![sidebar](docs/screenshots/style-sidebar.png) | ![hud](docs/screenshots/style-hud.png) |
| **`contrast`** | |
| ![contrast](docs/screenshots/style-contrast.png) | |

- **moderne**: glass panel, gradient background (default). `PANEL=left` or `right` moves it aside.
- **light**: the same layout on a light background, dark text.
- **sidebar**: full-height glass column on the left, starry constellation background.
- **hud**: green terminal look, monospace font, circular countdown, corner brackets. `ACCENT` is ignored.
- **contrast**: black background, white bold text, yellow selection, larger hints. `ACCENT` is ignored.

### Imported themes

```bash
sudo moderne-boot theme add ~/Downloads/some-grub-theme.tar.gz   # a folder, .tar.* or .zip
sudo moderne-boot install STYLE=some-grub-theme
moderne-boot theme list
sudo moderne-boot theme remove some-grub-theme
```

The theme keeps its own look; moderne-boot adds its features around it and fills in missing icons
for the Reboot, Shut down, Theme and Snapshots entries. Install scripts shipped with the theme are
never copied or run.

## Install (GRUB + Plymouth)

**With the Debian/Ubuntu package** (from the Releases page), then apply the theme from the manager:

```bash
sudo apt install ./moderne-boot_1.0.1_all.deb && moderne-boot
```

**Arch Linux and Fedora**: `packaging/arch/PKGBUILD` (`makepkg -si`) and `packaging/rpm/moderne-boot.spec`
(`rpmbuild -ba`) package the release binary, with the man page and shell completion.

**With the single-file binary** (also on the Releases page, needs only Python 3):

```bash
chmod +x moderne-boot
sudo ./moderne-boot install       # also copies itself to /usr/local/bin/moderne-boot
```

**Portable, nothing installed but the theme**: the same file runs from anywhere, a USB stick
included. `./moderne-boot` and `./moderne-boot gui` open the managers straight from the file, and
`INSTALL_APP=0` applies the theme without copying the tool, the menu entry or the GRUB update hook
(the theme is then not put back by itself after a GRUB update: run the file again).

```bash
./moderne-boot install --dry-run                 # preview, no root needed
sudo ./moderne-boot install INSTALL_APP=0        # only the theme, the tool stays on the stick
sudo ./moderne-boot uninstall                    # back to the original menu
```

**From the sources**:

```bash
git clone https://github.com/IBRAHIMDANS/moderne-boot.git
cd moderne-boot
make bin                          # dist/moderne-boot
sudo dist/moderne-boot install
```

To see what would change first, without touching anything (no root needed):

```bash
moderne-boot install --dry-run STYLE=light
```

It lists the files created, modified or disabled, shows the diff of `/etc/default/grub` and the
boot menu as it will look.

After installing, reboot to see it. Options are given as `KEY=value` after `install`:

```bash
sudo moderne-boot install ACCENT=bleu TIMEOUT=10
sudo moderne-boot install STYLE=hud
sudo moderne-boot install BACKGROUND=~/Pictures/wallpaper.jpg TITLE="Welcome"
sudo moderne-boot install BACKGROUND=desktop ACCENT=wallpaper   # match the desktop wallpaper
sudo moderne-boot install ACCENT='#3584e4'                      # any color
```

| Option | Values (default first) | Effect |
| --- | --- | --- |
| `STYLE` | `moderne`, `light`, `sidebar`, `hud`, `contrast`, an imported theme | Layout (see [Styles](#styles)) |
| `COUNTDOWN` | `bar`, `ring` | Countdown shape for the `moderne`, `light` and `contrast` styles |
| `PANEL` | `center`, `left`, `right` | Panel position for the `moderne`, `light` and `contrast` styles |
| `ICONS` | `color`, `mono` | System logos in their colors (Windows blue, Ubuntu orange…) or all in the text color |
| `FONT` | `inter`, `noto`, `dejavu` | Text font (`hud` always uses JetBrains Mono) |
| `STYLE_MENU` | `1` / `0` | **Theme** entry in the GRUB menu to switch style at boot |
| `INSTALL_APP` | `1` / `0` | Install the `moderne-boot` settings manager |
| `ACCENT` | `violet`, `bleu`, `vert`, `orange`, `rose`, `auto`, `wallpaper`, `#rrggbb` | Selection and countdown color. `auto` follows the distribution (Ubuntu orange, Fedora blue…), `wallpaper` is taken from the background |
| `BACKGROUND` | path to a PNG/JPG, a folder, or `desktop` | Your own background (darkened automatically). A folder shows a different image at each boot. `desktop` uses the current GNOME, KDE or Xfce wallpaper, blurred, and follows it: when the wallpaper changes, the menu is updated at the next shutdown (`moderne-boot-sync.service`) |
| `SEAMLESS` | `1` / `0` | Keep GRUB's video mode for Linux (`GRUB_GFXPAYLOAD_LINUX=keep`): no flicker before the splash |
| `TITLE` | text | Custom title instead of « Choose an operating system » |
| `THEME_LANG` | `auto`, `en`, `fr`, `es`, `de`, `it`, `pt` | Language of the texts |
| `SCALE` | `auto`, `1`, `2` | `2` = 4K / HiDPI |
| `GFXMODE` | e.g. `1920x1080` | Force GRUB's resolution |
| `TIMEOUT` | `5` | Seconds before automatic boot |
| `REMEMBER` | `auto`, `1`, `0` | Boot the last chosen entry (`auto`: only if `/boot` allows it) |
| `OS_PROBER` | `1`, `0` | Detect other systems |
| `SHORT_NAMES` | `1`, `0` | Short entry names: « Windows » instead of « Windows Boot Manager (on /dev/…) », « Ubuntu · advanced options », « Linux 6.8.0 · recovery », « Memory test », « UEFI settings » |
| `HIDE_ENTRIES` | any of `memtest advanced firmware` | Entries to hide (space separated) |
| `ENTRY_NAMES` | `Old title=New title;…` | Rename entries (titles as listed by `moderne-boot entries`) |
| `ENTRY_ICONS` | `Title=icon;…` | Icon of an entry: `arch`, `debian`, `fedora`, `windows`, `linux`… |
| `DEFAULT_ENTRY` | an entry title, e.g. `Windows` | Always boot this entry by default (`moderne-boot entries` lists the titles). Empty: last choice or first entry |
| `EDIT_PASSWORD` | `0`, `1` | Ask for a password (user `admin`) before editing an entry (`e`) or opening the console (`c`). Booting stays free. The first time, give the hash in `EDIT_PASSWORD_HASH` (from `grub-mkpasswd-pbkdf2`); both managers do it for you |
| `PROTECT_ENTRIES` | any of `recovery firmware windows memtest advanced` | With `EDIT_PASSWORD=1`, these entries also ask for the password (recovery mode otherwise opens a root shell to anyone) |
| `POWER_ENTRIES` | `1`, `0` | Reboot / Shut down entries |
| `RECOVERY` | `1`, `0` | `0` hides the recovery mode entries |
| `HIDE_MENU` | `0`, `1` | `1` hides the menu when there is a single system (Esc shows it) |
| `MAX_VISIBLE` | `8` | Rows shown before scrolling |
| `SHOW_VERSION` | `1`, `0` | GRUB version in the bottom-right corner |
| `TUNE` | `0`, `1` | Short chime when the menu appears |
| `PLYMOUTH` | `1`, `0` | Install the matching boot splash (skipped if Plymouth is absent) |

Running `moderne-boot install` again replaces the previous install. Run it again after adding a system,
so the menu is resized.

### Uninstall

```bash
moderne-boot uninstall --dry-run   # what would be removed or restored
sudo moderne-boot uninstall
```

Restores `/etc/default/grub`, removes the theme, the added menu entries and the Plymouth theme, and
puts back the original GRUB scripts. With the package, `sudo apt remove moderne-boot` does the same.

Short names, hidden entries and the edit password work through small wrappers
(`/etc/grub.d/*.moderne`) that run the original scripts, which are made non-executable. If a GRUB
update makes an original executable again, its wrapper steps aside; the package manager hook then
runs `moderne-boot repair`, which applies the theme again. If `grub-mkconfig` fails with the wrappers,
the installer restores the originals by itself.

## Keeping it healthy

```bash
moderne-boot status           # what is installed, auto repair, background sync, next boot
moderne-boot doctor           # GRUB version, UEFI / Secure Boot, hidden menu, os-prober, /boot space, last boot time…
sudo moderne-boot repair      # apply the theme again if a GRUB update undid part of it
moderne-boot history          # previous settings, newest first
sudo moderne-boot rollback    # back to the previous settings (rollback 3: three changes back)
moderne-boot reboot --firmware   # restart into the UEFI settings
moderne-boot reboot --cancel     # forget a one-time boot planned with "reboot <entry>"
```

## Share your setup

```bash
moderne-boot preset export                  # prints mb1:eNo…
sudo moderne-boot preset import mb1:eNo…    # apply someone else's look (--dry-run to preview)
```

Codes hold the look only: background paths, the default entry, renamed entries and the password are
left out.

## rEFInd variant

rEFInd is another boot manager, showing large OS tiles side by side.

```bash
sudo apt install refind          # answer Yes to install it on the EFI partition
sudo moderne-boot refind         # options: --accent, --scale, --timeout
sudo moderne-boot refind --uninstall
```

rEFInd becomes the default boot entry; GRUB stays installed and reachable from it. To make GRUB
the default again, use the firmware boot menu or `efibootmgr -o`.

Limits: rEFInd is not translated and its fonts are ASCII only, so labels stay in English without
accents. Its Ubuntu package is not signed by Microsoft: with Secure Boot enabled, install it with
`sudo refind-install --shim /boot/efi/EFI/ubuntu/shimx64.efi` and enroll the key at the next boot.

## Troubleshooting

- **« error: sparse file not allowed » when choosing an entry**: GRUB cannot save its choice on
  this disk (Btrfs, ZFS, LVM, RAID or encrypted `/boot`). `REMEMBER=auto` detects it; otherwise
  reinstall with `REMEMBER=0`.
- **Black screen or tiny text**: force the resolution with `GFXMODE=1920x1080` or `SCALE=1`.
- **Windows missing**: install `os-prober` and run `moderne-boot install` again.
- **Icon missing for a system**: list the classes used by your menu with
  `sudo grep -o -- '--class [a-z0-9_-]*' /boot/grub/grub.cfg | sort -u`, then add
  `<class>.png` to `boot/grub/themes/Moderne/<style>/icons/`, or add an alias in
  `tools/build_assets/icons.py` and rebuild.
- **Test Plymouth without rebooting**, from a text console (Ctrl+Alt+F3):
  `sudo plymouthd; sudo plymouth --show-splash; sleep 5; sudo plymouth quit`

## Development

```
src/moderne_boot/      the application (installer, entry filter, terminal menu, GTK window, VM test)
tools/build_assets/    generates every image, font and icon into src/moderne_boot/data/
themes/plymouth/       Plymouth script and theme sources
packaging/             Debian, Arch and Fedora packages, man page
tests/                 unit tests and golden snapshots of a full install on a fake system
```

Requirements: Python 3 with Pillow 12.1.1 (`pip install Pillow==12.1.1`; other versions draw
slightly different pixels), `grub-mkfont` (package `grub-common`) and the DejaVu, Noto Sans and
JetBrains Mono fonts (Inter ships in `tools/fonts/`).

```bash
make test        # build the assets and run the tests
make dist        # dist/moderne-boot, the .deb and the source archive, copied to ~/moderne-boot-dist
make previews    # docs/screenshots, needs the `moderne-boot test` requirements
PYTHONPATH=src python3 -m moderne_boot entries   # run from the sources
```

`man moderne-boot` documents every command; `moderne-boot completion bash|zsh` prints the shell
completion (installed with the packages and by `moderne-boot install`).

`tests/snapshot.py` rewrites the golden snapshots after an intended change.
Pushing a `v*` tag builds the binary and the package and attaches them to a GitHub release.

## Technical notes

GRUB's theme engine has a few undocumented behaviours this theme works around:

- **Progress bars are at least 28 px tall** (hard-coded in `gui_progress_bar.c`). The bar images
  keep their top and bottom transparent so only a thin band is visible.
- **The selected row is shifted by its box padding.** GRUB offsets an item's content by the
  padding of its pixmap box; unselected items get a fully transparent box with the same padding
  (`item_*.png`) so rows do not move while scrolling.
- **Visible rows** = `(height + spacing - 2 × item_padding - item box pads - menu box pads) /
  (item_height + spacing)`. The installer counts the top-level entries of `grub.cfg` and sizes the
  menu with this formula.
- **`grub-mkfont` appends the style to the font name** (`-n "Name Bold"` gives
  « Name Bold Bold »), so fonts are generated with `-n Moderne`.
- **Image components are drawn above the menu**: a dimming overlay cannot be used, so custom
  backgrounds are darkened at install time instead.
- **Plymouth scripts**: assignments inside a function are local, so persistent sprites live in
  `global.*`. Images are scaled without 9-slicing, so the password field is drawn at its final size.
- **rEFInd fonts** must have black glyphs: rEFInd inverts them to white over dark backgrounds.

Tested in QEMU/OVMF with GRUB 2.12, Plymouth on Ubuntu 24.04 (kernel 6.8) and rEFInd 0.13.2.

## License

Made by [@ibrahimdans](https://github.com/IBRAHIMDANS) (Ibrahima DANSOKO).

[MIT](LICENSE). System icons are simplified line drawings, not the official logos, except the Windows logo, a trademark of Microsoft used to identify the system.
Fonts: Inter, Noto Sans and JetBrains Mono under the SIL Open Font License, DejaVu under the
Bitstream Vera license; their texts are in [`licenses/`](licenses).
