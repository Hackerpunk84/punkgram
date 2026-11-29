#!/usr/bin/env bash
# Live demo PunkGram → @Team1914_official
set -euo pipefail
cd "$(dirname "$0")/../.."
# ensure venv python
if [[ -f venv/bin/activate ]]; then
  # shellcheck disable=SC1091
  source venv/bin/activate
fi

TARGET='@Team1914_official'
export TERM=xterm-256color
export COLUMNS=100
export LINES=40

pause() {
  local sec="${1:-2}"
  echo
  echo "────────────────────────────────────────────────────────────"
  sleep "$sec"
}

banner() {
  clear
  echo
  echo "  ╔══════════════════════════════════════════════════════╗"
  echo "  ║   PunkGram LIVE DEMO  —  target: ${TARGET}   ║"
  echo "  ║   HackerPunk Lab · Telegram OSINT Toolkit            ║"
  echo "  ╚══════════════════════════════════════════════════════╝"
  echo
  sleep 2
}

run_mod() {
  local title="$1"
  shift
  echo
  echo "▶▶▶  ${title}"
  echo "\$ $*"
  echo
  sleep 1
  "$@"
  pause 2
}

banner

run_mod "[1] PROFILE — scheda entità" \
  python punkgram.py profile -t "$TARGET" --no-save

run_mod "[2] MEMBERS — owner/admin/membri (max 15)" \
  python punkgram.py members -t "$TARGET" --max-members 15 --preview 15 --no-intel --no-save

run_mod "[3] MESSAGES — ultimi 8 post" \
  python punkgram.py messages -t "$TARGET" --limit 8 --preview 8 --no-save

run_mod "[4] MEDIA — download 2 file" \
  python punkgram.py media -t "$TARGET" --limit 2 --no-save

run_mod "[5] CHANNEL-INTEL — pivot map" \
  python punkgram.py channel-intel -t "$TARGET" --limit 30 --no-save

run_mod "[8] TRACK add — fingerprint" \
  python punkgram.py track add -t "$TARGET" -L demo --save

run_mod "[8] TRACK list — vault fingerprint" \
  python punkgram.py track list

echo
echo "  ╔══════════════════════════════════════════════════════╗"
echo "  ║   DEMO COMPLETATA  ·  @Team1914_official             ║"
echo "  ║   python punkgram.py                                 ║"
echo "  ╚══════════════════════════════════════════════════════╝"
echo
sleep 3
