#!/bin/sh
# Regenerate the panel + DSP, build the device, install it, and run the preflight.
set -e
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DEVKIT="${DEVKIT:-$HERE/../ress-vocal/devkit}"
if [ ! -d "$DEVKIT" ]; then
  echo "Set DEVKIT to the Bitwig device devkit checkout (the directory holding .venv, build.py and scripts/)." >&2
  echo "  DEVKIT=~/path/to/devkit ./build.sh" >&2
  exit 1
fi
PY="$DEVKIT/.venv/bin/python"
INPUTS="$DEVKIT/local/host-tools/macos-arm64-bitwig-6.1.7/compiler-inputs.json"
DEST="${DEST:-$HOME/Documents/Bitwig Devices}"

cd "$HERE/device"
python3 gen_project.py
python3 gen_panel_body.py
PYTHONPATH="$HERE/device:$DEVKIT" "$PY" gen_panel.py
PYTHONPATH="$HERE/device:$DEVKIT" "$PY" build.py --compiler-inputs "$INPUTS"
mkdir -p "$DEST"
cp "build/macos-6.1.7/Ress-Keymap.bwdevice" "$DEST/"
echo "installed to $DEST"
cd "$DEVKIT"
"$PY" scripts/device_preflight.py "$HERE/device" \
  --project-file "$HERE/device/keymap.json" --compiler-inputs "$INPUTS" 2>&1 | tail -20
