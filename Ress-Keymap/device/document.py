"""Build the Ress-Keymap device document.

The device is a Note FX (``note_to_note``): the root publishes an audio
passthrough and a note input, one Nitro core reads the incoming ``NoteEvent``
stream, remaps the key, and emits a new ``NoteEvent`` to the single root note
output. Two four-lane vectors feed the panel drawing.

Modelled on the reviewed note shell (proxy classes 242 then 61 in, one 61 out)
and on the Ress-Amp builder in this workspace.
"""
from __future__ import annotations

import hashlib

import bwui.emit as bwui_emit

from panel_spec import PANEL
from spec import ITEMS, NOTE_NAMES, PANEL_HEIGHT, PANEL_WIDTH, PARAMS, SLOTS

NATIVE_NOTE_EVENT = "{i32, i32, i32, float, i32, i32, i32, [ 16 x i8 ]}"

PARAMS_BY_KEY = {row[0]: row for row in PARAMS}


def v(kind, data=None):
    return {"type": kind} if kind == "NullObject" else {"type": kind, "value": data}


def obj(cid, name, fields):
    return {"class_id": cid, "class_name": name, "fields": fields}


def owned(*objects):
    return [{"Object": item} for item in objects]


def connection(port=0):
    return {"Object": obj(105, "inport_connection", {
        "source_component#248": v("NullObject"),
        "outport_index#249": v("Byte", port),
        "unconnected_value#6443": v("Double", 0.0),
    })}


def settings(connections=(), polyphonic=False):
    desktop = obj(17, "desktop_settings", {
        "x#17": v("Int16", 0), "y#18": v("Int16", 0),
        "color#19": v("Color", [0.5, 0.5, 0.5, 1.0]),
    })
    return v("Object", obj(236, "component_settings", {
        "desktop_settings#612": v("Object", desktop),
        "inport_connections#614": v("ObjectList", list(connections)),
        "is_polyphonic#615": v("Bool", polyphonic),
    }))


def proxy(*, output=False, note=False):
    if note:
        caption = " Note out" if output else " Note in"
        port = obj(61, "note_port", {
            "name#498": v("String", ""), "description#4741": v("String", ""),
            "decorated_name#499": v("String", caption),
            "is_inport#500": v("Bool", not output),
            "is_optional#1384": v("Bool", False),
            "exclude_from_graph#7174": v("Bool", False),
            "oversampling#13326": v("Byte", 0),
        })
    else:
        port = obj(242, "audio_port", {
            "name#498": v("String", ""), "description#4741": v("String", ""),
            "decorated_name#499": v("String", " Audio out (PARENT)"),
            "is_inport#500": v("Bool", False),
            "is_optional#1384": v("Bool", False),
            "exclude_from_graph#7174": v("Bool", False),
            "channel_count#372": v("Byte", 3),
            "oversampling#13324": v("Int32", 0),
        })
    return obj(50 if output else 154, "proxy_out_port_component" if output else "proxy_in_port_component", {
        "settings#6194": settings(), "port#301": v("Object", port),
    })


def indexed_atom(title, preset, names, default=0):
    items = [obj(258, "indexed_value_item", {
        "id#650": v("Byte", index), "name#651": v("String", name), "icon#9823": v("String", ""),
    }) for index, name in enumerate(names)]
    value_type = obj(155, "indexed_value_type", {
        "items#393": v("ObjectList", owned(*items)),
        "default_value#6958": v("Int32", default),
        "is_periodic#16667": v("Bool", False),
    })
    return obj(180, "indexed_value_atom", {
        "settings#6194": settings(), "channel_count#607": v("Byte", 0),
        "oversampling#608": v("Byte", 0), "name#374": v("String", title),
        "short_name#821": v("String", title), "preset_identifier#701": v("String", preset),
        "should_inherit_name#10561": v("Bool", False),
        "modulations_to_ignore#3826": v("String", ""),
        "value_type#702": v("Object", value_type),
        "allow_automation#7489": v("Bool", True), "allow_modulation#7490": v("Bool", False),
        "value#457": v("Int32", default),
    })


def nitro_port(name, index, channels, *, output, kind=1, event_size=0, event_type=""):
    return obj(2428, "nitro_port_info", {
        "name#8557": v("String", name), "desc#8558": v("String", ""),
        "channel_count#8559": v("Byte", channels), "index#8560": v("Byte", index),
        "kind#8561": v("Byte", kind), "is_input#8562": v("Bool", not output),
        "is_double_precision#10071": v("Bool", False), "is_compressed_mask#8563": v("Int32", 16777215),
        "is_compressable#8564": v("Bool", False),
        "event_size#8565": v("Byte", event_size), "event_type#8566": v("String", event_type),
    })


def main_panel(items, expressions=()):
    grid = obj(1681, "grid_panel_item", {
        "layout_settings#6226": v("NullObject"), "items#6221": v("ObjectList", owned(*items)),
        "border_style#6228": v("Byte", 0), "title#6242": v("String", ""),
        "show_title#6243": v("Bool", False), "title_color#6522": v("Byte", 6),
        "brightness#6245": v("Byte", 0),
    })
    return obj(1680, "panel", {
        "name#6211": v("String", "Main"), "root_item#6212": v("Object", grid),
        "width#6232": v("Int16", PANEL_WIDTH), "height#6233": v("Byte", PANEL_HEIGHT),
        "expressions#6277": v("ObjectList", owned(*expressions)),
    })


def metadata(project, revision):
    identity = project["identity"]
    fields = {
        "application_version_name": v("String", project["target"]["bitwigVersion"]),
        "creator": v("String", identity["creator"]), "device_creator": v("String", identity["creator"]),
        "device_category": v("String", identity["category"]),
        "device_description": v("String", project["presentation"]["description"]),
        "device_id": v("String", identity["uuid"]), "device_uuid": v("Uuid", identity["uuid"]),
        "device_name": v("String", project["name"]), "device_type": v("String", "note_to_note"),
        "has_audio_input": v("Bool", True), "has_audio_output": v("Bool", True),
        "has_note_input": v("Bool", True), "has_note_output": v("Bool", True),
        "preset_name": v("String", project["name"]), "revision_id": v("String", revision),
        "revision_no": v("Int32", 1), "suggest_for_audio_input": v("Bool", False),
        "suggest_for_note_input": v("Bool", True), "tags": v("String", project["presentation"]["tags"]),
        "type": v("String", "application/bitwig-device"),
    }
    return {**obj(4, "meta", fields), "wide_names": [False] * len(fields)}


def document(project, binary, shader):
    bindings = []

    def ref(target, *, list_entry=False):
        wrapper = {"ObjectRef": 0} if list_entry else v("ObjectRef", 0)
        bindings.append((wrapper, "ObjectRef" if list_entry else "value", target))
        return wrapper

    def wire(target, port=0):
        entry = connection(port)
        entry["Object"]["fields"]["source_component#248"] = ref(target)
        return entry

    audio_in = proxy()
    note_in = proxy(note=True)
    note_out = proxy(output=True, note=True)

    params = {}
    param_atoms = []
    for key, title, preset, _minimum, _maximum, default in PARAMS:
        items = ITEMS.get(key, NOTE_NAMES)
        atom = indexed_atom(title, preset, items, int(default))
        params[key] = atom
        param_atoms.append(atom)

    # Nitro inputs: the 32 slot values, then the incoming note stream.
    port_inputs = []
    connections = []
    index = 0
    for key, *_rest in PARAMS:
        port_inputs.append(nitro_port(key, index, 1, output=False, kind=3))
        connections.append(wire(params[key]))
        index += 1
    port_inputs.append(nitro_port("note_thru", index, 0, output=False, kind=2,
                                  event_size=44, event_type=NATIVE_NOTE_EVENT))
    connections.append(wire(note_in))

    dsp = obj(1721, "nitro_atom", {
        "settings#6194": settings(connections),
        "channel_count#607": v("Byte", 0), "oversampling#608": v("Byte", 0),
        "fft_order#6567": v("Byte", 0), "code_storage#10421": v("ByteArray", [0, *binary]),
        "is_code_storage_binary_ast#14616": v("Bool", True),
        "use_code_path#11360": v("Bool", False), "code_path#11357": v("String", ""),
        "nitro_inputs#15756": v("ObjectList", owned(*port_inputs)),
        "nitro_outputs#15757": v("ObjectList", owned(
            nitro_port("ui_state", 0, 4, output=True),
            nitro_port("ui_map", 1, 4, output=True),
            nitro_port("note_out", 2, 0, output=True, kind=2,
                       event_size=44, event_type=NATIVE_NOTE_EVENT),
        )),
    })

    drawing = obj(5512, "", {
        "settings#6194": settings([wire(dsp, 0), wire(dsp, 1),
                                   *(connection() for _ in range(7))]),
        "channel_count#607": v("Byte", 0), "name#374": v("String", ""),
        "prevent_parent_from_sleeping#11002": v("Bool", False),
        "preset_identifier#701": v("String", "PANEL_DRAWING"), "#16316": v("WideString", shader),
    })

    variant_pairs = []
    items = bwui_emit.items(PANEL, lambda key: ref(params[key]),
                            display=lambda: ref(drawing), variants=variant_pairs)
    # Each page's choosers are visible only while OCTAVE holds that page index.
    expressions = []
    for item, node in variant_pairs:
        param, value = node.visible_if
        expressions.append(obj(1728, "panel_expression", {
            "expression#6274": v("String", f"{param.upper()}=={value}"),
            "panel_item#6275": ref(item),
            "attribute_id#6316": v("Int16", 6309),
        }))
    panel = main_panel(items, expressions)

    identity = project["identity"]
    # Field order is object order: the note input proxy must be owned before the
    # core that reads it, and the note output proxy after it, so every connection
    # references an earlier object.
    body = obj(151, "device_contents", {
        "proxy_in_ports#177": v("ObjectList", owned(audio_in, note_in)),
        "child_components#173": v("ObjectList", owned(*param_atoms, dsp, drawing)),
        "panels#6213": v("ObjectList", owned(panel)),
        "proxy_out_ports#178": v("ObjectList", owned(note_out)),
        "device_UUID#385": v("Uuid", identity["uuid"]), "device_name#386": v("String", project["name"]),
        "description#2057": v("String", project["presentation"]["description"]),
        "creator#387": v("String", identity["creator"]), "category#390": v("String", identity["category"]),
        "suggest_for_note_input#4846": v("Bool", True), "suggest_for_audio_input#4847": v("Bool", False),
        "settings#6194": v("NullObject"), "fft_order#6566": v("Byte", 0),
        "analysis_fft_order#11047": v("Byte", 11), "analysis_fft_fall_speed#11110": v("Byte", 1),
        "device_revision#13647": v("Byte", 1), "sleep_level_threshold#1977": v("Double", -96.0),
        "sleep_level_timeout#1978": v("Double", 0.05), "prevent_sleep#14608": v("Bool", True),
        "comment#388": v("String", ""), "keywords#389": v("String", project["presentation"]["tags"]),
        "device_type#391": v("Byte", 1), "has_been_modified#392": v("Bool", True),
        "color_tint#13354": v("Color", [0.0, 0.0, 0.0, 0.0]),
    })
    # The root note output reads the core's third output (the NoteEvent).
    note_out["fields"]["settings#6194"] = settings([wire(dsp, 2)])

    objects = list(iter_owned(body))
    object_ids = {id(item): index for index, item in enumerate(objects, 1)}
    for wrapper, key, target in bindings:
        wrapper[key] = object_ids[id(target)]

    revision = hashlib.sha1(f"{identity['uuid']}/v1".encode("utf-8")).hexdigest()
    return {
        "header": {"format_version": 3, "serialization_format": 2, "document_version": 207,
                   "object_offset": 0, "resources_offset": 0, "flags": 0},
        "metadata": metadata(project, revision), "body": body,
        "meta_nonce": "0" * 32, "body_nonce": "0" * 32,
    }


def iter_owned(root):
    yield root
    for entry in root.get("fields", {}).values():
        kind = entry.get("type")
        value = entry.get("value")
        if kind == "Object" and isinstance(value, dict):
            yield from iter_owned(value)
        elif kind == "ObjectList" and isinstance(value, list):
            for item in value:
                child = item.get("Object") if isinstance(item, dict) else None
                if isinstance(child, dict):
                    yield from iter_owned(child)
