#!/usr/bin/env bash
# Sets up on first run, then starts the orchestra.
cd "$(dirname "$(readlink -f "$0")")" || exit 1

fail() {
    echo; echo "$1"
    [ -t 0 ] && read -rp "Press Enter to close..."
    exit 1
}

if [ ! -f .venv/.ready ]; then
    echo "First run: setting up (needs internet)..."
    rm -rf .venv
    python3 -m venv .venv || fail "Run this once, then try again:  sudo apt install python3-venv"
    .venv/bin/pip install -r requirements.txt || fail "Could not install the Python packages (see above)."
    touch .venv/.ready

    # Add an entry to the applications menu
    apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
    mkdir -p "$apps" && printf '[Desktop Entry]\nType=Application\nName=Cathedral Orchestra\nExec="%s/run.sh"\nTerminal=true\nCategories=AudioVideo;\n' "$PWD" > "$apps/cathedral-orchestra.desktop"
fi

.venv/bin/python cathedral.py "$@" || fail "The cathedral closed with an error (see above)."
