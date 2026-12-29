"""Render a reviewable copy. Never overwrite an existing notebook."""

import copy
import json
from collections import defaultdict

from .checks import parse


def corrected(notebook, findings):
    new = copy.deepcopy(notebook)
    edits = defaultdict(list)
    for finding in findings:
        if finding.edit:
            edits[finding.cell].append(finding)
    for number, changes in edits.items():
        cell = new["cells"][number - 1]
        old = cell["source"]
        source = old if isinstance(old, str) else "".join(old)
        lines = source.encode().split(b"\n")
        ordered = sorted(changes, key=lambda f: (f.line, f.edit.start), reverse=True)
        for change in ordered:
            idx, fix = change.line - 1, change.edit
            line = lines[idx]
            lines[idx] = line[: fix.start] + fix.replacement.encode() + line[fix.end :]
        result = b"\n".join(lines).decode()
        _, problem = parse(result, number)
        if problem:
            raise ValueError(f"edit would make cell {number} invalid")
        cell["source"] = result if isinstance(old, str) else result.splitlines(keepends=True)

    # Old results should never look like outputs produced by the new source.
    for cell in new["cells"]:
        if cell["cell_type"] == "code":
            cell["outputs"] = []
            cell["execution_count"] = None
    new.get("metadata", {}).pop("widgets", None)
    return new


def save_copy(target, notebook):
    raw = json.dumps(notebook, ensure_ascii=False, indent=1, allow_nan=False) + "\n"
    with target.open("x", encoding="utf-8", newline="\n") as out:
        out.write(raw)
