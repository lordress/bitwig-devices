"""Write the Ress-Keymap project manifest and note-profile preflight."""
from __future__ import annotations

import json
from pathlib import Path

from spec import ITEMS, NOTE_NAMES, OCTAVE_CHOICES, PARAMS

HERE = Path(__file__).resolve().parent
UUID = "6f2a4c1e-7d95-4e0b-9a63-1c8f5b2d7e41"


def states(count):
    return [index / (count - 1) for index in range(count)]


controls = []
for key, _title, preset, _minimum, _maximum, default in PARAMS:
    items = ITEMS.get(key, NOTE_NAMES)
    widget = 1712 if key == "octave" else 1714
    controls.append({
        "parameter": preset,
        "widgetClass": widget,
        "drawOwners": ["native"],
        "inputOwner": "native",
        "gestures": ["select"],
        "statesNormalized": states(len(items)),
        "defaultNormalized": int(default) / (len(items) - 1),
    })

project = {
    "schemaVersion": 1,
    "projectId": "ress.ress-keymap",
    "name": "Ress-Keymap",
    "surface": "device",
    "target": {"bitwigVersion": "6.1.7", "platform": "macos-arm64"},
    "identity": {"uuid": UUID, "creator": "Ressa", "category": "Note FX"},
    "presentation": {
        "type": "note-fx",
        "description": "One octave of MIDI key remapping: pick the octave on the left, then set "
                       "the destination of each chromatic key. Keys outside the octave pass through.",
        "tags": "midi key remap transpose octave mapping note",
    },
    "sources": {"nitro": ["keymap.nitro"], "sksl": ["panel.sksl"]},
    "adapter": {"type": "external-builder",
                "argv": ["python", "{workspace}/build.py", "--out", "{output}"]},
    "output": {"path": "build/macos-6.1.7/Ress-Keymap.bwdevice",
               "libraryPath": "Ress-Keymap.bwdevice"},
    "preflight": {
        "profile": "bitwig-6.1.3-note-hybrid",
        "expectedSkSLShaders": 1,
        "requireSkiaCompiler": True,
        "expectedNitroInputs": 6 * 12 + 1 + 1,
        "expectedNitroOutputs": 3,
        "maxDrawingVectors": 2,
        "requiredDeviceType": 1,
        "requiredProxyInputCount": 2,
        "requiredProxyInputPortClasses": [242, 61],
        "requiredNoteOutputCount": 1,
        "requiredDrawingAudioOutputs": 2,
        "requireMainCoreScheduled": True,
        "requireNativeNoteThru": True,
        "recallSafety": {
            "canary": "state_magic",
            "arrays": [
                {"name": "map", "initialization": "explicit-clear",
                 "requiredBeforeFirstAccess": ["clear_map()"]},
                {"name": "sent", "initialization": "explicit-clear",
                 "requiredBeforeFirstAccess": ["reset_sent()"]},
                {"name": "q_type", "initialization": "explicit-clear",
                 "requiredBeforeFirstAccess": ["reset_queues()"]},
                {"name": "q_key", "initialization": "explicit-clear",
                 "requiredBeforeFirstAccess": ["reset_queues()"]},
                {"name": "q_ch", "initialization": "explicit-clear",
                 "requiredBeforeFirstAccess": ["reset_queues()"]},
                {"name": "q_vel", "initialization": "explicit-clear",
                 "requiredBeforeFirstAccess": ["reset_queues()"]},
            ],
        },
        "controlContract": {"schema": 1, "shaderRole": "non-interactive-display",
                            "controls": controls},
    },
}

(HERE / "keymap.json").write_text(json.dumps(project, indent=2) + "\n", encoding="utf-8")
print(f"wrote {HERE / 'keymap.json'}")
