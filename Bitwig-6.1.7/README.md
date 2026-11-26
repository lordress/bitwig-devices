# Bitwig Studio 6.1.7 and later

This folder contains the compressed Nitro build for Bitwig Studio 6.1.7 and
later.

| Name | Type |
| --- | --- |
| [Ress-Amp](Ress-Amp.bwdevice) | Audio FX (native NAM player, four captures, built-in FX chain) |
| [Ress-Keymap](Ress-Keymap.bwdevice) | Note FX (72-note key remapper, six octave pages) |

Ress-Keymap is a Note FX device: place it before an instrument, pick an octave page
on the left, and set what each chromatic key of that page sends.

Ress-Amp is a single audio device: four NAM A2 captures are compiled into it and
picked with the switch in the middle of the panel. No plug-in is involved, so it
appears in Bitwig's own device browser once Patchbay's **Framework: Nitro Devices**
is enabled and this folder is listed under **Tools → Device Folders**.
