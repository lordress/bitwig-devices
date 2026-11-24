#!/usr/bin/env python3
"""Bake a NAM (.nam) capture into Nitro source.

A NAM WaveNet is a fixed graph whose only variable is its weights, so a Nitro
device can run one capture with the weights as compile-time constants: no file
reading, no JSON at run time.

Weight order in a .nam file, layer by layer (nam/wavenet.cpp):
    rechannel  conv1d  (channels, kernel, input_size + condition_size)
    layer1x1   conv1x1 (channels, channels)
    head       conv1x1 (head_size, channels)
    residual   conv1x1 (input_size, channels)
then head_scale, and a head bias when the layer's head_bias is set.

    python3 nam2nitro.py capture.nam -o nam_device.nitro --name "RESS-AMP"
"""
from __future__ import annotations

import argparse
import json
import pathlib


class Model:
    def __init__(self, data: dict):
        self.raw = data
        self.arch = data.get("architecture")
        cfg = data.get("config") or {}
        self.layers = cfg.get("layers") or []
        self.head_scale = float(cfg.get("head_scale", 1.0))
        self.weights = [float(w) for w in data.get("weights", [])]
        if self.arch != "WaveNet":
            raise SystemExit(f"architecture {self.arch!r}: only WaveNet is baked")
        for layer in self.layers:
            if layer.get("gated"):
                raise SystemExit("gated layers are not baked yet")

    def slice_layers(self):
        """[(rechannel, layer1x1, head, residual)] flat lists, in file order."""
        w, i, out = self.weights, 0, []
        for layer in self.layers:
            cin = int(layer["input_size"]) + int(layer["condition_size"])
            ch = int(layer["channels"])
            k = int(layer["kernel_size"])
            n_re = ch * k * cin
            n_1x1 = ch * ch
            n_head = int(layer["head_size"]) * ch
            n_res = int(layer["input_size"]) * ch
            out.append((w[i:i + n_re], w[i + n_re:i + n_re + n_1x1],
                        w[i + n_re + n_1x1:i + n_re + n_1x1 + n_head],
                        w[i + n_re + n_1x1 + n_head:i + n_re + n_1x1 + n_head + n_res]))
            i += n_re + n_1x1 + n_head + n_res
        if i > len(w):
            raise SystemExit(f"weights ran past the file: {i} > {len(w)}")
        return out

    @property
    def head_size(self) -> int:
        return max(int(l["head_size"]) for l in self.layers)

    @property
    def tail_floats(self) -> int:
        """Floats after the layer weights: head_scale plus any head bias."""
        return 1 + sum(1 for l in self.layers if l.get("head_bias"))


def fmt(x: float) -> str:
    s = f"{x:.9g}"
    if s in ("-0",):
        s = "0"
    return s


def const_array(name: str, values: list[float]) -> str:
    body = ", ".join(fmt(v) for v in values)
    return f"    const f32<{len(values)}> {name} = [{body}];"


def generate(model: Model, comp: str, caption: str) -> str:
    L = []
    add = L.append
    add(f"// {caption}")
    add("// Generated from a NAM capture: the weights below are that capture.")
    add(f"component {comp}")
    add("{")
    add("    audio_inport f32<2> in;")
    add("    audio_inport f32 p_input = 0.0;")
    add("    audio_inport f32 p_gate = 0.0;")
    add("    audio_inport f32 p_bass = 0.0;")
    add("    audio_inport f32 p_mid = 0.0;")
    add("    audio_inport f32 p_treble = 0.0;")
    add("    audio_inport f32 p_output = 0.0;")
    add("    value_inport bool gate_on;")
    add("    audio_outport f32<2> out;")
    add("    audio_outport f32<4> display;")
    add("")
    add("    const f32 SR = EC.samplerate;")
    add(f"    const f32 HEAD_SCALE = {fmt(model.head_scale)};")
    add("")

    # ---- constants, one block per layer
    names = []
    for li, (re, l1, hd, rs) in enumerate(model.slice_layers()):
        layer = model.layers[li]
        ch, k = int(layer["channels"]), int(layer["kernel_size"])
        cin = int(layer["input_size"]) + int(layer["condition_size"])
        cond = int(layer["condition_size"])
        ins = int(layer["input_size"])
        hs = int(layer["head_size"])
        tag = f"L{li}"
        add(f"    // layer {li}: input {ins} + condition {cond}, {ch} channels, kernel {k}, head {hs}")
        add(f"    const i32 {tag}_IN = {ins};")
        add(f"    const i32 {tag}_COND = {cond};")
        add(f"    const i32 {tag}_CH = {ch};")
        add(f"    const i32 {tag}_K = {k};")
        add(f"    const i32 {tag}_HEAD = {hs};")
        add(const_array(f"{tag}_RE", re))
        add(const_array(f"{tag}_L1", l1))
        add(const_array(f"{tag}_HEAD_W", hd))
        add(const_array(f"{tag}_RES", rs))
        add("")
        names.append(tag)

    # ---- state: per layer the ring of the last K input frames, the condition
    # frames, the residual vector and the head accumulator
    add("    // state")
    for li, tag in enumerate(names):
        layer = model.layers[li]
        ch, k = int(layer["channels"]), int(layer["kernel_size"])
        cin = int(layer["input_size"]) + int(layer["condition_size"])
        ins = int(layer["input_size"])
        add(f"    f32[{k * cin}] {tag}_hist;")
        add(f"    f32[{ch}] {tag}_x;")
        add(f"    f32[{ch}] {tag}_z;")
        add(f"    f32[{ins}] {tag}_res;")
        add(f"    f32[{int(layer['head_size'])}] {tag}_head;")
    add(f"    i32 hist_i = 0;")
    add("    f32 gate_env = 1.0;")
    add("    f32 in_env = 0.0;")
    add("    f32 out_env = 0.0;")
    add("    i32 runtime_magic = 0;")
    add("")
    add("    f32 db(f32 decibels)")
    add("    {")
    add("        return pow(10.0, (decibels * 0.05));")
    add("    }")
    add("")
    add("    f32 clampf(f32 value, f32 low, f32 high)")
    add("    {")
    add("        return fmin(high, fmax(low, value));")
    add("    }")
    add("")
    add("    void clearState()")
    add("    {")
    for li, tag in enumerate(names):
        layer = model.layers[li]
        k, cin = int(layer["kernel_size"]), int(layer["input_size"]) + int(layer["condition_size"])
        ch, ins, hs = int(layer["channels"]), int(layer["input_size"]), int(layer["head_size"])
        add(f"        for (i32 i = 0; (i < {k * cin}); ++i)")
        add(f"            {tag}_hist[i] = 0.0;")
        add(f"        for (i32 i = 0; (i < {ch}); ++i)")
        add(f"            {tag}_x[i] = 0.0;")
        add(f"        for (i32 i = 0; (i < {ins}); ++i)")
        add(f"            {tag}_res[i] = 0.0;")
        add(f"        for (i32 i = 0; (i < {hs}); ++i)")
        add(f"            {tag}_head[i] = 0.0;")
    add("        hist_i = 0;")
    add("        gate_env = 1.0;")
    add("        in_env = 0.0;")
    add("        out_env = 0.0;")
    add("        runtime_magic = 91301;")
    add("    }")
    add("")
    add("    // one sample through every layer, head accumulated in the last layer's head")
    add("    f32<2> run(f32<2> x)")
    add("    {")

    for li, tag in enumerate(names):
        layer = model.layers[li]
        ch, k = int(layer["channels"]), int(layer["kernel_size"])
        cin = int(layer["input_size"]) + int(layer["condition_size"])
        ins, cond, hs = int(layer["input_size"]), int(layer["condition_size"]), int(layer["head_size"])
        first = li == 0
        add(f"        // ---- layer {li}")
        if first:
            add("        f32<2> xin = <((x[0] + x[1]) * 0.5), 0.0>;")
            add(f"        {tag}_hist[(hist_i * {cin})] = xin[0];")
        else:
            prev = names[li - 1]
            add(f"        for (i32 c = 0; (c < {ins}); ++c)")
            add(f"            {tag}_hist[(hist_i * {cin}) + c] = {prev}_res[c];")

        # rechannel: z[c] = sum over kernel taps and inputs
        add(f"        for (i32 c = 0; (c < {ch}); ++c)")
        add("        {")
        add("            f32 acc = 0.0;")
        add(f"            for (i32 t = 0; (t < {k}); ++t)")
        add("            {")
        add(f"                i32 fi = (hist_i - t);")
        add(f"                if ((fi < 0))")
        add(f"                    fi = (fi + {k});")
        add(f"                for (i32 i = 0; (i < {cin}); ++i)")
        add(f"                    acc = (acc + ({tag}_RE[((((c * {k}) + t) * {cin}) + i)] * {tag}_hist[((fi * {cin}) + i)]));")
        add("            }")
        add(f"            {tag}_z[c] = acc;")
        add("        }")
        # layer1x1 + activation
        add(f"        for (i32 c = 0; (c < {ch}); ++c)")
        add("        {")
        add("            f32 acc = 0.0;")
        add(f"            for (i32 i = 0; (i < {ch}); ++i)")
        add(f"                acc = (acc + ({tag}_L1[((c * {ch}) + i)] * {tag}_z[i]));")
        add(f"            {tag}_x[c] = tanh(acc);")
        add("        }")
        # head
        add(f"        for (i32 h = 0; (h < {hs}); ++h)")
        add("        {")
        add("            f32 acc = 0.0;")
        add(f"            for (i32 c = 0; (c < {ch}); ++c)")
        add(f"                acc = (acc + ({tag}_HEAD_W[((h * {ch}) + c)] * {tag}_x[c]));")
        add(f"            {tag}_head[h] = ({tag}_head[h] + acc);")
        add("        }")
        # residual
        add(f"        for (i32 c = 0; (c < {ins}); ++c)")
        add("        {")
        add("            f32 acc = 0.0;")
        add(f"            for (i32 i = 0; (i < {ch}); ++i)")
        add(f"                acc = (acc + ({tag}_RES[((c * {ch}) + i)] * {tag}_x[i]));")
        add(f"            {tag}_res[c] = ({tag}_res[c] + acc);")
        add("        }")
        add("")

    last = names[-1]
    hs = int(model.layers[-1]["head_size"])
    add(f"        hist_i = ((hist_i + 1) % {int(model.layers[0]['kernel_size'])});")
    add("        f32 y = 0.0;")
    add(f"        for (i32 h = 0; (h < {hs}); ++h)")
    add(f"            y = (y + {last}_head[h]);")
    add("        y = (y * HEAD_SCALE);")
    add("")
    add("        // input trim, noise gate, tone stack, output trim")
    add("        f32 dry = ((x[0] + x[1]) * 0.5);")
    add("        f32 g = db(clampf(p_input, -24.0, 24.0));")
    add("        f32 sig = (dry * g);")
    add("        f32 thr = db(clampf(p_gate, -90.0, 0.0));")
    add("        if (gate_on)")
    add("        {")
    add("            if ((fabs(sig) > thr))")
    add("                gate_env = 1.0;")
    add("            else")
    add("                gate_env = (gate_env * exp((-1.0 / (0.05 * SR))));")
    add("        }")
    add("        else")
    add("            gate_env = 1.0;")
    add("        f32 bass = (db(clampf(p_bass, -10.0, 10.0)) - 1.0);")
    add("        f32 mid = (db(clampf(p_mid, -10.0, 10.0)) - 1.0);")
    add("        f32 treb = (db(clampf(p_treble, -10.0, 10.0)) - 1.0);")
    add("        f32 shaped = (y * (1.0 + ((bass * 0.6) + (mid * 0.3) + (treb * 0.5))));")
    add("        f32 wet = (shaped * gate_env);")
    add("        f32 outg = db(clampf(p_output, -24.0, 12.0));")
    add("        f32<2> o = <(wet * outg), (wet * outg)>;")
    add("        out = o;")
    add("")
    add("        in_env = fmax(fabs(sig), (in_env * exp((-1.0 / (0.30 * SR)))));")
    add("        out_env = fmax(fabs(wet), (out_env * exp((-1.0 / (0.30 * SR)))));")
    add("        f32 in_db = (20.0 * log10(fmax(0.000001, in_env)));")
    add("        f32 out_db = (20.0 * log10(fmax(0.000001, out_env)));")
    add("        display = <clampf(((in_db + 60.0) / 60.0), 0.0, 1.0), clampf(((out_db + 60.0) / 60.0), 0.0, 1.0), gate_env, 0.0>;")
    add("        return o;")
    add("    }")
    add("")
    add("    void tick()")
    add("    {")
    add("        run(in);")
    add("    }")
    add("}")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("capture", type=pathlib.Path)
    ap.add_argument("-o", "--out", type=pathlib.Path, required=True)
    ap.add_argument("--component", default="ress_amp")
    ap.add_argument("--caption", default="Ress-Amp")
    args = ap.parse_args()
    model = Model(json.loads(args.capture.read_text()))
    src = generate(model, args.component, f"{args.caption}")
    args.out.write_text(src)
    print(f"{args.out}  {len(src)} bytes  {len(model.weights)} weights  "
          f"{len(model.layers)} layer(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
