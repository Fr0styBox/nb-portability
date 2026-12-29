"""Command-line interface for the local checker and the GitHub Action."""

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .checks import RULES, scan
from .demo import demo
from .project import Project, walk_files
from .repair import corrected, save_copy
from .report import clean, display


def parser():
    p = argparse.ArgumentParser(
        prog="nb-portability",
        description="Find portability problems in Python notebooks without running cells.",
    )
    p.add_argument(
        "paths", nargs="*", type=Path, help="notebooks or folders (default: current folder)"
    )
    p.add_argument("--root", type=Path, help="project boundary (default: current folder)")
    p.add_argument(
        "--data-base",
        choices=["notebook", "root"],
        default="notebook",
        help="resolve relative inputs from the notebook folder or project root",
    )
    p.add_argument("--requirements", type=Path, help="use this requirements file or pyproject.toml")
    p.add_argument(
        "--deps", action="store_true", help="list inferred distributions, without installing them"
    )
    p.add_argument(
        "--ignore", default="", help="comma-separated rules: " + ", ".join(sorted(RULES))
    )
    fixes = p.add_mutually_exclusive_group()
    fixes.add_argument(
        "--preview", action="store_true", help="show candidate edits without writing"
    )
    fixes.add_argument(
        "--fix", action="store_true", help="write changed .portable.ipynb siblings and rescan"
    )
    output = p.add_mutually_exclusive_group()
    output.add_argument("--format", choices=["text", "json", "markdown"], default="text")
    output.add_argument(
        "--json", action="store_const", const="json", dest="format", help="same as --format json"
    )
    p.add_argument("--demo", action="store_true", help="try a self-contained before/after example")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def inputs(requested, root):
    found = set()
    for item in requested:
        path = item.resolve()
        if not path.is_relative_to(root):
            raise ValueError(f"{item} is outside the project. Set --root to its project folder")
        if item.is_symlink():
            raise ValueError(f"cannot scan a symlink as an input: {item}")
        if path.is_dir():
            found.update(p for p in walk_files(path) if p.suffix == ".ipynb")
        elif path.suffix == ".ipynb" and path.is_file():
            found.add(path)
        else:
            raise ValueError(f"expected an .ipynb file or folder: {item}")
    if not found:
        raise ValueError("no .ipynb files found")
    return sorted(found)


def run(args):
    root = (args.root or Path.cwd()).resolve()
    if not root.is_dir():
        raise ValueError("project root must be a directory")
    if args.requirements and not args.requirements.is_file():
        raise ValueError("dependency file not found")
    ignore = {s.strip().upper() for s in args.ignore.split(",") if s.strip()}
    if unsupported := ignore - RULES:
        raise ValueError("unknown rules: " + ", ".join(sorted(unsupported)))
    project = Project(root, args.requirements, args.data_base)
    reports = []
    pending = {}
    for path in inputs(args.paths or [root], root):
        label = path.relative_to(root).as_posix()
        try:
            notebook = json.loads(path.read_text(encoding="utf-8-sig"))
            issues, packages = scan(
                notebook, path, project, fixes=args.preview or args.fix, ignore=ignore
            )
        except (json.JSONDecodeError, UnicodeError) as exc:
            raise ValueError(f"{label} is not valid UTF-8 notebook JSON") from exc
        except ValueError as exc:
            raise ValueError(f"{label} · {exc}") from exc
        saved = None
        if args.fix and any(f.edit for f in issues):
            target = path.with_suffix(".portable.ipynb")
            if target.exists() or target.is_symlink():
                raise ValueError(f"refusing to overwrite {target.name}")
            updated = corrected(notebook, issues)
            pending[target] = updated
            issues, packages = scan(updated, target, project, ignore=ignore)
            saved = label = target.relative_to(root).as_posix()
        reports.append({"file": label, "copy": saved, "issues": issues, "imports": packages})
    for target, data in pending.items():
        save_copy(target, data)
    return display(reports, args.format, args.deps)


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.demo:
            if (
                args.paths
                or args.root
                or args.fix
                or args.preview
                or args.requirements
                or args.deps
                or args.ignore
                or args.format != "text"
            ):
                raise ValueError("use --demo by itself")
            return demo(main)
        return run(args)
    except (OSError, ValueError, RecursionError, RuntimeError) as exc:
        print(f"nb-portability: {clean(str(exc))}", file=sys.stderr)
        return 2
