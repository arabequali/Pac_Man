#!/bin/sh
# Build the itch.io archive from the PyInstaller output (run by `make package`).
set -e

OS_NAME=$(uname -s | tr '[:upper:]' '[:lower:]')
OUT="dist/pac-man-$OS_NAME"

rm -rf "$OUT" "$OUT.zip"
mkdir -p "$OUT"
cp -r dist/pac-man "$OUT/"
cp config.json "$OUT/"

cat > "$OUT/play.sh" <<'LAUNCHER'
#!/bin/sh
# Start the game with the bundled configuration.
cd "$(dirname "$0")"
./pac-man/pacman config.json
LAUNCHER
chmod +x "$OUT/play.sh" "$OUT/pac-man"

cat > "$OUT/README.txt" <<'TXT'
PAC-MAN
=======

Start:   ./play.sh        (or: ./pac-man config.json)

Controls
  Arrows / WASD / ZQSD   move
  Escape                 pause menu
  Menus                  Up/Down, Enter to confirm, Escape to go back
  End of game            type your name, Enter to save

Rules
  Eat every pellet to finish a level. Big pellets in the corners make the
  ghosts edible for a few seconds. A ghost touching you costs a life.
  Each level has a time limit. Clear all levels to win.

Configuration
  Edit config.json (lines starting with # are comments). Invalid values are
  replaced by safe defaults. Set "cheat_mode": true to enable the cheats:
  N next level, I invincible, F freeze ghosts, L extra life, P power-up,
  T +30 seconds.
  Highscores are saved in highscore.json next to the game.
TXT

(cd dist && zip -qr "pac-man-$OS_NAME.zip" "pac-man-$OS_NAME")
echo "Archive ready: $OUT.zip"
