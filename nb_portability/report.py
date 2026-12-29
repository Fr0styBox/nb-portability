"""Plain, JSON and Markdown views of a scan."""

import html
import json
import re


def clean(value):
    return re.sub(r"[\x00-\x1f\x7f-\x9f]", "?", value)


def code(value):
    return (
        "<code>"
        + html.escape(clean(value)).replace("|", "&#124;").replace("@", "&#64;")
        + "</code>"
    )


def display(files, output, deps):
    rows = [
        {
            "file": item["file"],
            "cell": f.cell,
            "line": f.line,
            "rule": f.rule,
            "message": f.message,
            "replacement": f.edit.replacement if f.edit else None,
        }
        for item in files
        for f in item["issues"]
    ]
    skipped = sum(row["rule"] == "SKIP" for row in rows)
    count = len(rows) - skipped
    changes = [item["copy"] for item in files if item["copy"]]
    packages = sorted({pkg for item in files for pkg in item["imports"]}, key=str.lower)
    if output == "json":
        result = dict(
            notebooks=len(files), findings=count, skipped=skipped, details=rows, copies=changes
        )
        if deps:
            result["dependencies"] = packages
        print(json.dumps(result, indent=2))
    else:
        md = output == "markdown"
        if md:
            print("## Notebook portability\n")
        if changes:
            for saved in changes:
                print("Created " + (code(saved) if md else clean(saved)))
            print("Results below include the corrected copies in place of their originals.\n")
        if rows and md:
            print("| Notebook | Cell | Line | Rule | Review |")
            print("| --- | ---: | ---: | --- | --- |")
        for row in rows:
            name, cell, line = row["file"], row["cell"], row["line"]
            rule, msg, fix = row["rule"], row["message"], row["replacement"]
            if md:
                message = html.escape(msg)
                if fix:
                    message += " Try " + code(fix)
                print(f"| {code(name)} | {cell or '-'} | {line or '-'} | {rule} | {message} |")
            else:
                loc = f"  cell {cell}, line {line}" if cell else ""
                print(f"{clean(name)}{loc}  [{rule}] {clean(msg)}")
                if fix:
                    print(f"  Suggested replacement -> {clean(fix)}")
        if deps:
            modules = ", ".join(packages) or "none detected"
            print("\nInferred packages · " + (code(modules) if md else modules))
        summary = (
            f"{len(files)} notebook{'s' if len(files) != 1 else ''} · "
            f"{count} finding{'s' if count != 1 else ''} · {skipped} skipped"
        )
        print(("\n**" + summary + "**") if md else summary)
    return 1 if count else (2 if skipped else 0)
