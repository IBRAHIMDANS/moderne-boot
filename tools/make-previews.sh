#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR=$(cd "$(dirname "$0")/.." && pwd)
SHOTS=$ROOT_DIR/docs/screenshots
OUT=$SHOTS/gui
mkdir -p "$OUT"

capture() {
  local file=$1; shift
  env TEST_ENTRIES="$ROOT_DIR/tools/sample-entries.cfg" THEME_LANG=en FONT=inter BACKGROUND= TITLE= \
    ICONS=color PANEL=center HIDE_ENTRIES= SHORT_NAMES=1 ACCENT=violet COUNTDOWN=bar "$@" \
    PYTHONPATH="$ROOT_DIR/src" /usr/bin/python3 -m moderne_boot test --screenshot "$file" >/dev/null
}

shot() {
  local name=$1; shift
  capture "$OUT/$name.png" "$@"
  if command -v convert >/dev/null; then
    convert "$OUT/$name.png" -resize 960x540 -quality 85 "$OUT/$name.jpg"
  else
    python3 -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').resize((960, 540)).save(sys.argv[2], quality=85)" "$OUT/$name.png" "$OUT/$name.jpg"
  fi
  rm -f "$OUT/$name.png"
  echo "$name"
}

full() {
  local name=$1; shift
  capture "$SHOTS/$name" "$@"
  echo "$name"
}

full default.png STYLE=moderne
full default-fr.png STYLE=moderne THEME_LANG=fr
full style-moderne-ring.png STYLE=moderne COUNTDOWN=ring
full style-light.png STYLE=light
full style-sidebar.png STYLE=sidebar
full style-hud.png STYLE=hud
full style-contrast.png STYLE=contrast
for accent in violet bleu vert orange rose; do
  shot "moderne-$accent" STYLE=moderne ACCENT=$accent
  shot "moderne-ring-$accent" STYLE=moderne COUNTDOWN=ring ACCENT=$accent
  shot "light-$accent" STYLE=light ACCENT=$accent
  shot "light-ring-$accent" STYLE=light COUNTDOWN=ring ACCENT=$accent
  shot "sidebar-$accent" STYLE=sidebar ACCENT=$accent
done
shot hud STYLE=hud
shot contrast STYLE=contrast
