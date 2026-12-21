#!/bin/sh
set -eu
SRC=$(cd "$(dirname "$0")/.." && pwd)
OUT=${1:-$SRC/dist}
VERSION=$(sed -n 's/__version__ = "\(.*\)"/\1/p' "$SRC/src/moderne_boot/__init__.py")
BIN=$OUT/moderne-boot
[ -x "$BIN" ] || { echo "build the binary first: make bin" >&2; exit 1; }
STAGE=$(mktemp -d)
trap 'rm -r "$STAGE"' EXIT
ROOT=$STAGE/moderne-boot_${VERSION}_all

mkdir -p "$ROOT/DEBIAN" "$ROOT/usr/bin" "$ROOT/usr/share/applications" "$ROOT/usr/share/doc/moderne-boot"
install -m 755 "$BIN" "$ROOT/usr/bin/moderne-boot"
install -m 644 "$SRC/LICENSE" "$ROOT/usr/share/doc/moderne-boot/copyright"
install -m 644 "$SRC/README.md" "$ROOT/usr/share/doc/moderne-boot/"
cp -r "$SRC/licenses" "$ROOT/usr/share/doc/moderne-boot/fonts"
APP_ID=io.github.ibrahimdans.ModerneBoot
install -Dm644 "$SRC/src/moderne_boot/app.desktop" "$ROOT/usr/share/applications/$APP_ID.desktop"
install -Dm644 "$SRC/packaging/$APP_ID.metainfo.xml" "$ROOT/usr/share/metainfo/$APP_ID.metainfo.xml"
install -Dm644 "$SRC/src/moderne_boot/icon.svg" "$ROOT/usr/share/icons/hicolor/scalable/apps/$APP_ID.svg"
for size in 128 256; do
  install -Dm644 "$SRC/packaging/icons/$APP_ID-$size.png" "$ROOT/usr/share/icons/hicolor/${size}x$size/apps/$APP_ID.png"
done
mkdir -p "$ROOT/usr/share/man/man1" "$ROOT/usr/share/bash-completion/completions" "$ROOT/usr/share/zsh/vendor-completions"
gzip -9n < "$SRC/packaging/moderne-boot.1" > "$ROOT/usr/share/man/man1/moderne-boot.1.gz"
"$BIN" completion bash > "$ROOT/usr/share/bash-completion/completions/moderne-boot"
"$BIN" completion zsh > "$ROOT/usr/share/zsh/vendor-completions/_moderne-boot"
cat > "$ROOT/DEBIAN/control" <<CONTROL
Package: moderne-boot
Version: $VERSION
Architecture: all
Maintainer: Ibrahima DANSOKO <25392908+IBRAHIMDANS@users.noreply.github.com>
Homepage: https://github.com/IBRAHIMDANS/moderne-boot
Installed-Size: $(du -sk "$ROOT/usr" | cut -f1)
Depends: python3 (>= 3.9), grub-common
Recommends: whiptail, python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1, pkexec | policykit-1, os-prober, imagemagick | python3-pil
Suggests: qemu-system-x86, ovmf, xorriso, mtools, grub-efi-amd64-bin
Section: admin
Priority: optional
Description: Modern theme for the GRUB boot menu, Plymouth and rEFInd
 Moderne Boot gives the whole boot sequence one consistent look: a dark
 gradient background, a translucent menu with one icon per system, an accent
 color for the selection and the countdown, and a matching Plymouth splash.
 .
 Features:
  - five styles (moderne, light, sidebar, hud, high contrast) and any
    imported GRUB theme, with a theme switch in the boot menu
  - accent colors, fonts, custom backgrounds or the desktop wallpaper
  - short, renamed or hidden entries, a default system, an edit password
  - preview with "moderne-boot install --dry-run" or in a virtual machine
  - kept after GRUB updates, rollback and clean uninstall
 .
 The package installs the tools only: open "Moderne Boot" from the
 applications menu, or run "moderne-boot" in a terminal, to apply the theme.
CONTROL
cat > "$ROOT/DEBIAN/postinst" <<'POSTINST'
#!/bin/sh
set -e
/usr/bin/moderne-boot remove-archive-copy || true
echo "moderne-boot installed: preview with 'moderne-boot install --dry-run', then run 'moderne-boot' or open 'Moderne Boot'."
POSTINST
cat > "$ROOT/DEBIAN/prerm" <<'PRERM'
#!/bin/sh
set -e
if [ "$1" = remove ] && [ -f /etc/moderne-boot.conf ]; then
  echo "Removing the Moderne theme and restoring the original GRUB menu..."
  /usr/bin/moderne-boot uninstall || echo "moderne-boot: uninstall failed, restore /etc/default/grub by hand." >&2
fi
PRERM
chmod 755 "$ROOT/DEBIAN/postinst" "$ROOT/DEBIAN/prerm"
dpkg-deb --root-owner-group --build "$ROOT" "$OUT/moderne-boot_${VERSION}_all.deb" >/dev/null
echo "$OUT/moderne-boot_${VERSION}_all.deb"
