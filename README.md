# Bitwig devices

Native Bitwig devices, installed through Patchbay's **Framework: Nitro Devices**.

| Device | What it is |
| --- | --- |
| [Ress-Amp](Bitwig-6.1.7/Ress-Amp.bwdevice) | four NAM captures compiled into one device |
| [Ress-Keymap](Bitwig-6.1.7/Ress-Keymap.bwdevice) | 72-note MIDI key remapper in six octave pages |
| [Poly Grid Quick View](Bitwig-6.1.7/Poly%20Grid%20Quick%20View.bwdevice) | three quick module panels for a Poly Grid patch |

Sections below describe each device; Ress-Amp comes first, Ress-Keymap after the
captures list.

---

# Ress-Amp

![Ress-Amp in Bitwig](assets/ress-amp.png)

A native Bitwig device that plays four NAM captures with no plug-in in the chain:
the four models are compiled into the device itself.

- **One device, four captures.** A four-way switch in the middle of the panel
  picks the amp; the DSP runs the selected model with its weights baked in.
- **Real tone stack.** Bass / Mid / Treb are biquads — 100 Hz low shelf,
  800 Hz bell, 3.2 kHz high shelf — spanning **−30 … +30 dB**. The coefficients
  are baked as tables (1 dB steps, 44.1/48/96 kHz), so nothing is computed with
  trig at run time.
- **Built-in FX chain.** A `nested_device_chain_slot` in the top-right column
  hosts effects *inside* the device; the NAM output runs through it.
- **Input and output metering** on the device's own display (left = in, right = out).
- **Noise gate** with a threshold knob and an on/off button.
- **Output** trim, −24 … +24 dB.
- **Cab** filter and a post EQ (Press / Depth).

## Install with Patchbay

1. Copy `Ress-Amp.bwdevice` into a folder Patchbay scans, or add **this repository
   folder** itself as one:

   ```
   git clone https://github.com/lordress/bitwig-devices
   ```

2. In Patchbay, enable **Framework: Nitro Devices**.
3. **Tools → Device Folders** → add the folder you put `Ress-Amp.bwdevice` in.
4. Press **Load** and start Bitwig. Search **Ress-Amp** in the device browser.

A native device is compiled into the project when it is inserted. Replacing the
file does not update a device already on a track — delete it and insert a fresh one.

If the device is silent or missing after an update, check Bitwig's log
(`~/Library/Logs/Bitwig/BitwigStudio.log`) for `Error compiling nitro atom code`;
that is the device failing to compile, and the message names the type and line.

## The captures

The four `.nam` files the device was built from are in `captures/`, so the device
can be rebuilt from this repository alone:

```
captures/DZL V4 III Gain FAT CAB FREE.nam
captures/FNDR BFSR VB Edge WRM2 CAB FREE.nam
captures/Peavey 5150_4x12 MESA_TS9 BOOST_SM57.nam
captures/VX TB30 BR Edge0 BAL2 CAB FREE.nam
```

They are A2 `SlimmableContainer` files; the device bakes the full 8-channel
submodel (12,146 weights) of each.

## The four captures

| Slot | Capture | Loudness |
|---|---|---|
| 1 | DZL V4 III Gain FAT CAB FREE (Diezel VH4) | −12.0 dB |
| 2 | FNDR BFSR VB Edge WRM2 CAB FREE (Fender Super Reverb) | −15.8 dB |
| 3 | Peavey 5150_4x12 MESA_TS9 BOOST_SM57 | −16.4 dB |
| 4 | VX TB30 BR Edge0 BAL2 CAB FREE (Vox AC30) | −10.1 dB |

Each is the full 8-channel submodel of its A2 `SlimmableContainer`
(12,146 weights). The captures themselves are not in this repository: the
device contains their weights, and their `.nam` files belong to whoever
trained them (TONE3000 / amalgamaudio / autoguitarrig).

## Build from source

The device is generated, not hand-written:

```sh
./build.sh
```

That runs `tools/nam4nitro.py` (bake the captures into Nitro), then
`device/gen_project.py` (manifest), `device/gen_panel.py` (the panel shader,
from the spec) and `device/build.py` (compile and package), copies the result to `~/Documents/Bitwig Devices` and runs Bitwig's own
preflight.

Building needs a Bitwig device devkit (compiler, document codec, preflight) with
compiler inputs taken from an installed Bitwig 6.1.7; it is not included here.
Point `build.sh` at it:

```sh
DEVKIT=~/path/to/devkit ./build.sh
```

The prebuilt `.bwdevice` needs none of that — cloning the repository is enough to
install the device.

## Editing the panel

See [EDITING.md](EDITING.md): the face — sections, meters, widgets and their
coordinates — lives in `device/panel_spec.py`; custom drawing in
`device/panel_body.sksl`; parameters in `device/spec.py`. `panel.sksl` is
generated. With the devkit's Python on the path, `python -m bwui preview
device/panel_spec.py --png /tmp/panel.png` renders the panel without building it.

# Ress-Keymap

A native Note FX device that remaps MIDI keys: pick a page, and each chromatic key
of that octave sends a note you choose.

- **72 mappable notes.** Six pages, one per octave from −1 to 4, twelve slots each.
  Every page keeps its own twelve destinations, and all 72 mappings are live at
  once — the page selector chooses what is on screen, not what is active.
- **Fixed origins, editable destinations.** The origins follow the page
  (`C-1 … B-1`, `C0 … B0`, …), so only the destination is a parameter. Origins are
  drawn on the panel, so they move with the page.
- **MIDI detect.** The box at the top shows the key being pressed in amber and the
  note it produced in teal, with a held-note bar.
- **Presets.** All 73 parameters (page + 72 destinations) are native, so Bitwig's
  own preset workflow stores the whole map.

Pages are driven by per-item visibility expressions (`OCTAVE==0`, …), so the six
rows of choosers share one set of rectangles in a 160 × 53 panel.

Sources and build notes: [Ress-Keymap/](Ress-Keymap/README.md).

## Licence

MIT for this device's code and packaging. Neural Amp Modeler and Bitwig Studio
are their owners' products; neither is included. Capture metadata and weights
remain the property of their trainers.
