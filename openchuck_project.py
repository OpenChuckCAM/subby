# SPDX-License-Identifier: AGPL-3.0-or-later
"""Helpers for writing an OpenChuckCAM project with openchuck-cli.

The CLI makes the project, machine, models, setups and tools. It has no command
for selections or operations, so those files are written here in the project's
own format (schema 17, which newer builds migrate when they save).
"""
import re
import subprocess
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEMA = 17
NS = uuid.UUID("6f0a7c1e-3d52-4b8a-9e11-5ab1b1e5c0de")  # fixed, so ids are stable
ORDER = "VWXYZabcdefghijklmnop"


def stable_id(*parts):
    return str(uuid.uuid5(NS, "/".join(parts)))


def cli(exe, *args, check=True):
    cmd = [str(exe), *map(str, args)]
    print("$", " ".join(cmd[1:]))
    done = subprocess.run(cmd, capture_output=True, text=True)
    out = (done.stdout + done.stderr).strip()
    if out:
        print(out)
    if check and done.returncode != 0:
        raise SystemExit(f"failed ({done.returncode})")
    return out


def toml_value(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return f'"{v}"'
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(toml_value(i) for i in v) + "]"
    return repr(float(v)) if isinstance(v, float) else str(v)


def write_operation(project, op_id, order, name, setup, strategy, tool, selections, parameters,
                    avoid=(), spindle=None):
    body = [
        f"schema = {SCHEMA}",
        f'id = "{op_id}"',
        f'order = "{ORDER[order]}"',
        f'name = "{name}"',
        f'setup = "{setup}"',
        f'strategy = "{strategy}"',
        f'tool = "{tool}"',
        f"selections = {toml_value(list(selections))}",
    ]
    if avoid:
        body.append(f"avoid = {toml_value(list(avoid))}")
    if spindle:
        body.append(f"spindle_speed = {spindle!r}")
    body += ["", "[parameters]"]
    body += [f"{k} = {toml_value(v)}" for k, v in parameters.items()]
    body.append("")
    folder = project / "operations"
    folder.mkdir(exist_ok=True)
    (folder / f"{op_id}.toml").write_text("\n".join(body), encoding="utf-8", newline="\n")


def tool_ids(project):
    ids = {}
    for f in (project / "tools").glob("*.toml"):
        text = f.read_text(encoding="utf-8")
        name = re.search(r'^name = "(.*)"$', text, re.M).group(1)
        ids[name] = re.search(r'^id = "(.*)"$', text, re.M).group(1)
    return ids


def setup_id(project, name):
    for f in (project / "setups").glob("*.toml"):
        text = f.read_text(encoding="utf-8")
        if re.search(rf'^name = "{name}"$', text, re.M):
            return re.search(r'^id = "(.*)"$', text, re.M).group(1)
    raise SystemExit(f"no setup {name}")


def model_hash(project, model_id):
    text = (project / "project.toml").read_text(encoding="utf-8")
    m = re.search(rf'id = "{model_id}"\s*\npath = "[^"]+"\s*\nhash = "([^"]+)"', text)
    return model_id, m.group(1)


def import_model(exe, project, model):
    out = cli(exe, "import", project, model, "--units", "mm")
    return re.search(r"added model (\S+)", out).group(1)
