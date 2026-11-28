"""Panel for Ress-Keymap: octave selector, twelve fixed origins, twelve destinations.

The origin labels and the detect readout are drawn by the shader (SkSL has no
text, so panel_head.sksl carries a 3x5 bitmap font): origins follow the octave
parameter, and the detect box shows the last key pressed.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # workspace root

from bwui import Panel  # noqa: E402

from spec import CHOOSER_HEIGHT, CHOOSER_Y, COLUMN_STEP, COLUMN_WIDTH, COLUMN_X, OCTAVE_CHOICES, PAGES, PANEL_HEIGHT, PANEL_WIDTH, SLOTS  # noqa: E402


PANEL = Panel(PANEL_WIDTH, PANEL_HEIGHT, title="Ress-Keymap")
PANEL.display()

PANEL.label("PAGE", 5, 5, 9, 3.6)
PANEL.segments("octave", 3, 10, 13, 32, wrap=1, choices=OCTAVE_CHOICES)
PANEL.label("DETECT", 78, 2, 20, 2.4)

# One page per octave: page p owns notes (p + 1) * 12 .. + 11. The variants
# share the same rectangles; Bitwig shows only the page the selector points at.
for page in range(PAGES):
    with PANEL.variant("OCTAVE", page):
        for slot in range(1, SLOTS + 1):
            PANEL.chooser(f"dst_p{page + 1}_{slot:02}",
                          COLUMN_X + (slot - 1) * COLUMN_STEP, CHOOSER_Y,
                          COLUMN_WIDTH, CHOOSER_HEIGHT,
                          tooltip=f"Page {page - 1}: destination for "
                                  f"{slot - 1} semitones above the page root")

PANEL.container(23, 30, 134, 11)
PANEL.gap(19, 3, 2, 47)
