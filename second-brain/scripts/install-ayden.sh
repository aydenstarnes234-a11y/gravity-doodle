#!/usr/bin/env bash
# Adds an `ayden` command to your shell (macOS / Linux).
#   ayden        -> start Second Brain if needed and open the dashboard
#   ayden stop   -> stop it
# Safe to run again: it replaces its own block instead of adding a second one.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="$DIR/.venv/bin/python"
if [ ! -x "$PY" ]; then
  PY="$(command -v python3 || true)"
fi
if [ -z "$PY" ]; then
  echo "Python 3 not found. Install it, then follow the README setup first." >&2
  exit 1
fi
if ! "$PY" -c "import flask, anthropic" 2>/dev/null; then
  echo "Note: $PY is missing the app's packages. Run the README setup (pip install -r requirements.txt) first." >&2
fi

# Which startup file to edit: AYDEN_RC overrides; otherwise follow your login shell.
if [ -n "${AYDEN_RC:-}" ]; then
  RC="$AYDEN_RC"
elif [ "$(basename "${SHELL:-bash}")" = "zsh" ]; then
  RC="$HOME/.zshrc"
elif [ "$(uname)" = "Darwin" ]; then
  RC="$HOME/.bash_profile"
else
  RC="$HOME/.bashrc"
fi
touch "$RC"

START="# >>> second-brain ayden >>>"
END="# <<< second-brain ayden <<<"
TMP="$(mktemp)"
awk -v s="$START" -v e="$END" '$0==s{skip=1} !skip{print} $0==e{skip=0}' "$RC" > "$TMP"
{
  cat "$TMP"
  echo "$START"
  echo "ayden() { (cd \"$DIR\" && \"$PY\" -m secondbrain \"\${@:-open}\"); }"
  echo "$END"
} > "$RC"
rm -f "$TMP"

echo "Added the 'ayden' command to $RC"
echo "Open a new terminal (or run: source \"$RC\"), then type: ayden"
