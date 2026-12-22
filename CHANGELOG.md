# Changelog

## 1.0.1 — 2026-12-22

### Fixes
- An empty `GFXMODE` (the default) no longer fails the settings check: the detected resolution is used.
- Installing the `.deb`, RPM or Arch package removes an older archive install from `/usr/local`,
  which used to shadow the packaged command, and points the apt, pacman and systemd hooks to `/usr/bin`.
- Background images are decoded as the desktop user instead of root.
- `test --install-deps` refreshes the apt lists before installing the test tools.
- The RPM declares its `awk` dependency.

### Development
- Snapshot tests compare GRUB fonts by header and characters, so they pass with GRUB 2.12 and 2.14.
- The archive install tests no longer depend on the package installed on the machine.
- The asset build hides the grub-mkfont font feature warnings.

## 1.0.0 — 2026-12-21

First public release.

### Theme
- Five styles: `moderne`, `light`, `sidebar`, `hud` and `contrast` (black background, larger bold text,
  yellow selection), all at 1x and 2x (HiDPI / 4K).
- Accent colors, three fonts (Inter, Noto Sans, DejaVu Sans), bar or ring countdown, panel position,
  colored or monochrome system logos.
- Background from an image, a folder (a different image at each boot) or the desktop wallpaper.
- GRUB version and the shortcuts shown at the bottom of the menu; texts in English, French, Spanish,
  German, Italian and Portuguese.
- Matching Plymouth splash, with password prompt for encrypted disks, and a rEFInd variant.

### Boot menu
- Short entry names, hidden entries (memory test, advanced options, UEFI settings), Reboot and
  Shut down entries, last choice remembered where GRUB can save it.
- Rename any entry and give it an icon (`ENTRY_NAMES`, `ENTRY_ICONS`).
- Btrfs snapshots (grub-btrfs, Timeshift) get a short entry with its own icon.
- Theme switch from the GRUB menu itself.
- Password for editing entries and the GRUB console; `PROTECT_ENTRIES` also locks recovery mode,
  UEFI settings, Windows, memory test or advanced options.

### Tools
- `moderne-boot` terminal menu and GTK settings window, translated in six languages.
- `install --dry-run` and `uninstall --dry-run` show every change before touching the system.
- `status`, `doctor` (GRUB, UEFI / Secure Boot, hidden menu, os-prober, `/boot` space, last boot time),
  `repair`, `history` and `rollback`.
- A package manager hook (apt, pacman) applies the theme again after GRUB updates.
- `theme add` imports any GRUB theme from a folder or an archive, with all the features above.
- `preset export` / `preset import`: share a look as a short `mb1:` code.
- `reboot <entry>`, `reboot --firmware`, `reboot --cancel`.
- `test` opens the real menu in a virtual machine.
- Shell completion for bash and zsh, man page.

### Packages
- Single-file binary (Python 3 only), Debian package, Arch PKGBUILD and Fedora spec, AppStream
  metadata and app icon.

### Security
- Settings that end up in root-run files (`/etc/default/grub`, GRUB scripts) are validated or quoted.
- Shared codes cannot set file paths or private values.
- The desktop wallpaper is read with the permissions of its owner and must be a PNG, JPEG or WebP image.
- Imported archives are checked for size, links and paths outside the theme folder; scripts shipped
  with a theme are never copied or run.
