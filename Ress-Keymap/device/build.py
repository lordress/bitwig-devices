"""Compile the Nitro source and write the Bitwig device document."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WS = HERE.parents[1]                                   # workspace root (holds bwui)
ROOT = Path(os.environ.get("DEVKIT", HERE.parents[1] / "ress-vocal" / "devkit")).expanduser().resolve()
sys.path[:0] = [str(WS), str(ROOT), str(ROOT / "scripts"), str(HERE)]

import compiler_profiles  # noqa: E402
from document import document  # noqa: E402


def run(command):
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode:
        raise SystemExit(f"command failed ({completed.returncode}): {' '.join(map(str, command))}\n"
                         f"{completed.stdout}\n{completed.stderr}")


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--compiler-inputs", type=Path, required=True)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--project-file", type=Path, default=HERE / "keymap.json")
    args = cli.parse_args()

    project = json.loads(args.project_file.read_text(encoding="utf-8"))
    inputs, profile = compiler_profiles.validate_inputs(args.compiler_inputs)
    codec, _ = compiler_profiles.document_parser(inputs, profile)
    output = (args.out or HERE / project["output"]["path"]).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    nitro, = project["sources"]["nitro"]
    sksl, = project["sources"]["sksl"]
    with TemporaryDirectory(prefix="ress-keymap-", dir=output.parent) as temporary:
        staging = Path(temporary)
        compiled = staging / "keymap.nitrobin"
        compiler_profiles.compile_source(HERE / nitro, compiled, args.compiler_inputs)
        source = staging / "device.json"
        source.write_text(json.dumps(document(
            project, compiled.read_bytes(), (HERE / sksl).read_text(encoding="utf-8")
        ), ensure_ascii=False), encoding="utf-8")
        candidate = staging / output.name
        run([str(codec), "from-json", str(source), str(candidate)])
        candidate.replace(output)

    print(f"{hashlib.sha256(output.read_bytes()).hexdigest()}  {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
