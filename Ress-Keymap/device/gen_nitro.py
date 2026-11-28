"""Generate keymap.nitro for six pages of twelve destinations.

Every page maps one chromatic octave (page p -> notes (p+1)*12 .. (p+1)*12+11),
and all 72 mappings are live at once. The page parameter only decides which
twelve destinations the panel shows, plus which LEDs light.
"""
from __future__ import annotations

from pathlib import Path

from spec import PAGES, SLOTS

HERE = Path(__file__).resolve().parent


def key(page, slot):
    return f"dst_p{page}_{slot:02}"


ports = "\n".join(
    f"    value_inport i32 {key(p, s)};"
    for p in range(1, PAGES + 1) for s in range(1, SLOTS + 1))

mapping = "\n".join(
    f"        map[{(p) * 12 + s - 1}] = key_of({key(p, s)});"
    for p in range(1, PAGES + 1) for s in range(1, SLOTS + 1))

bits = "\n".join(
    "        if (octave == %d)\n        {\n%s\n        }" % (
        p - 1,
        "\n".join(
            f"            if (((key_of({key(p, s)}) != {(p) * 12 + s - 1}))) "
            f"{{ bits = (bits | (1 << {s - 1})); }}"
            for s in range(1, SLOTS + 1)))
    for p in range(1, PAGES + 1))

TEMPLATE = """// Ress-Keymap: 72 mappable notes across six pages, Note FX for Bitwig 6.1.7.
// Page p maps one chromatic octave: (p + 1) * 12 .. (p + 1) * 12 + 11.
// All pages are live; the page parameter only selects what the panel shows.
component keymap
{{
    value_inport i32 octave;
{ports}

    audio_outport f32<4> ui_state;
    audio_outport f32<4> ui_map;
    event_outport NoteEvent note_out;

    i32[128] map;
    i32[128] sent;
    i32[64] q_type;
    i32[64] q_key;
    i32[64] q_ch;
    f32[64] q_vel;
    i32 q_count = 0;
    i32 state_magic = 0;
    i32 last_in = -1;
    i32 last_out = -1;
    i32 held = 0;

    i32 key_of(i32 k)
    {{
        if ((k < 0))
        {{
            k = 0;
        }}
        if ((k > 127))
        {{
            k = 127;
        }}
        return k;
    }}

    i32 page_base()
    {{
        i32 base = ((octave + 1) * 12);
        if ((base < 0))
        {{
            base = 0;
        }}
        if ((base > 72))
        {{
            base = 72;
        }}
        return base;
    }}

    void clear_map()
    {{
        for (i32 k = 0; (k < 128); ++k)
        {{
            map[k] = k;
        }}
    }}

    void reset_sent()
    {{
        for (i32 k = 0; (k < 128); ++k)
        {{
            sent[k] = -1;
        }}
    }}

    void reset_queues()
    {{
        q_count = 0;
        for (i32 i = 0; (i < 64); ++i)
        {{
            q_type[i] = 0;
            q_key[i] = 0;
            q_ch[i] = 0;
            q_vel[i] = 0.0;
        }}
    }}

    void push(i32 kind, i32 key, i32 channel, f32 velocity)
    {{
        if ((q_count < 64))
        {{
            q_type[q_count] = kind;
            q_key[q_count] = key;
            q_ch[q_count] = channel;
            q_vel[q_count] = velocity;
            q_count = (q_count + 1);
        }}
    }}

    event_inport NoteEvent note_thru
    {{
        if (state_magic != 7717)
        {{
            clear_map();
            reset_queues();
            reset_sent();
            state_magic = 7717;
        }}
        i32 incoming = note_thru.key;
        if (((incoming >= 0) && (incoming < 128)))
        {{
            if (((note_thru.type == note_thru.NOTE_ON) && (note_thru.v > 0.0)))
            {{
                i32 outgoing = map[incoming];
                sent[incoming] = outgoing;
                last_in = incoming;
                last_out = outgoing;
                held++;
                push(1, outgoing, note_thru.channel, note_thru.v);
            }}
            if (((note_thru.type == note_thru.NOTE_OFF) || ((note_thru.type == note_thru.NOTE_ON) && (note_thru.v <= 0.0))))
            {{
                i32 outgoing = sent[incoming];
                if ((outgoing < 0))
                {{
                    outgoing = map[incoming];
                }}
                sent[incoming] = -1;
                if ((held > 0))
                {{
                    held--;
                }}
                push(0, outgoing, note_thru.channel, 0.0);
            }}
        }}
    }}

    process
    {{
        if (state_magic != 7717)
        {{
            clear_map();
            reset_queues();
            reset_sent();
            state_magic = 7717;
        }}
        clear_map();
{mapping}
        for (i32 i = 0; (i < q_count); ++i)
        {{
            if ((q_type[i] == 1))
            {{
                send_emplace note_out note
                {{
                    note.type = note.NOTE_ON;
                    note.channel = q_ch[i];
                    note.key = q_key[i];
                    note.v = q_vel[i];
                }}
            }}
            else
            {{
                send_emplace note_out note
                {{
                    note.type = note.NOTE_OFF;
                    note.channel = q_ch[i];
                    note.key = q_key[i];
                    note.v = 0.0;
                }}
            }}
        }}
        q_count = 0;
        i32 bits = 0;
{bits}
        ui_state = <cast(last_in, f32), cast(last_out, f32), cast(held, f32), cast(octave, f32)>;
        ui_map = <cast(bits, f32), cast(page_base(), f32), 0.0, 0.0>;
    }}
}}
"""

(HERE / "keymap.nitro").write_text(
    TEMPLATE.format(ports=ports, mapping=mapping, bits=bits), encoding="utf-8")
print(f"wrote keymap.nitro: {PAGES * SLOTS} destinations")
