"""Ress-Keymap parameters: one octave selector and twelve destination notes.

The origin keys are not parameters: they follow the selected octave, one
chromatic key per column (C, C#, ... B). Only the destination is editable.
"""

SLOTS = 12
PAGES = 6

PITCH_CLASSES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
OCTAVE_CHOICES = ["-1", "0", "1", "2", "3", "4"]   # six pages, one per octave
FIRST_OCTAVE_INDEX = 2                      # index into OCTAVE_CHOICES -> octave 1


def note_name(number):
    """Bitwig's default naming: MIDI 60 is C3, so MIDI 0 is C-2."""
    return f"{PITCH_CLASSES[number % 12]}{number // 12 - 2}"


NOTE_NAMES = [note_name(number) for number in range(128)]

# key, panel title, preset id, min, max, default
# Six pages of twelve slots: page p holds the twelve origins of one octave, and
# every destination is an absolute note. All 72 mappings are live at once; the
# page selector only chooses which twelve are on screen.
PARAMS = [("octave", "Page", "OCTAVE", 0.0, float(PAGES - 1), float(FIRST_OCTAVE_INDEX))]
for _page in range(PAGES):
    for _slot in range(1, SLOTS + 1):
        _note = (_page + 1) * 12 + _slot - 1
        PARAMS.append((f"dst_p{_page + 1}_{_slot:02}",
                       f"{PITCH_CLASSES[_slot - 1]}{_page - 1} out",
                       f"DST_P{_page + 1}_{_slot:02}",
                       0.0, 127.0, float(_note)))

# item lists per parameter: octaves are short, destinations list every note
ITEMS = {"octave": OCTAVE_CHOICES}
for _page in range(PAGES):
    for _slot in range(1, SLOTS + 1):
        ITEMS[f"dst_p{_page + 1}_{_slot:02}"] = NOTE_NAMES

PANEL_WIDTH = 160
PANEL_HEIGHT = 53

# Column geometry, from the panel layout (one column per pitch class).
COLUMN_X = 25.0
COLUMN_STEP = 11.0
COLUMN_WIDTH = 9.0
CHOOSER_Y = 32.0
CHOOSER_HEIGHT = 7.4
ORIGIN_LABEL_Y = 23.0
DETECT_BOX = (78.0, 5.0, 26.0, 10.8)
