"""Project boundaries, local data files and declared Python dependencies."""

import os
import re
import sys
import tomllib
from functools import cached_property
from pathlib import Path

IGNORE_DIRS = {
    ".git",
    ".tox",
    ".venv",
    "venv",
    ".ipynb_checkpoints",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    "site-packages",
    "nb-fixed",
}
ALIASES = {
    "PIL": "Pillow",
    "bs4": "beautifulsoup4",
    "cv2": "opencv-python",
    "dateutil": "python-dateutil",
    "dotenv": "python-dotenv",
    "IPython": "ipython",
    "sklearn": "scikit-learn",
    "skimage": "scikit-image",
    "yaml": "PyYAML",
    "mpl_toolkits": "matplotlib",
    "imblearn": "imbalanced-learn",
}
MODULE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*")


def normalize(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def walk_files(root):
    """Prune generated directories and symlinks before visiting their contents."""

    def raise_error(error):
        raise error

    for base, dirs, names in os.walk(root, onerror=raise_error):
        folder = Path(base)
        dirs[:] = sorted(d for d in dirs if d not in IGNORE_DIRS and not (folder / d).is_symlink())
        for name in sorted(names):
            item = folder / name
            if not item.is_symlink() and item.is_file():
                yield item


def under(root, path):
    """Return a normalized path only for locations inside the selected project."""
    try:
        resolved = path.resolve()
    except (OSError, ValueError, RuntimeError):
        return None
    return resolved if resolved.is_relative_to(root) else None


def read_manifest(path, root, seen=None):
    """Read common declarations only. Never install packages or fetch URLs."""
    seen = set() if seen is None else seen
    if path in seen:
        return set()
    if len(seen) >= 50:
        raise ValueError("too many nested requirements files")
    if not under(root, path) or not path.is_file():
        raise ValueError("dependency file missing or outside project")
    seen.add(path)
    text = path.read_text(encoding="utf-8-sig")
    if path.name == "pyproject.toml":
        data = tomllib.loads(text)
        project = data.get("project", {})
        if not isinstance(project, dict):
            raise ValueError("invalid [project] section")
        if "dependencies" not in project:
            return None
        lines = project["dependencies"]
        if not isinstance(lines, list) or not all(isinstance(x, str) for x in lines):
            raise ValueError("expected project.dependencies to be a list of strings")
    else:
        lines = text.splitlines()

    packages = set()
    for raw in lines:
        line = raw.strip()
        include = re.match(r"^(?:-r\s*|--requirement(?:=|\s+))(.+)", line)
        if include and path.name != "pyproject.toml":
            child = include[1].split("#", 1)[0].strip()
            target = under(root, path.parent / child)
            if target is None:
                raise ValueError("included requirements must stay inside the project")
            packages.update(read_manifest(target, root, seen) or set())
        elif (match := MODULE.match(line)) and "://" not in line.split(" ", 1)[0]:
            packages.add(normalize(match[0]))
    return packages


class Project:
    def __init__(self, root, requirements=None, data_base="notebook"):
        self.root = root.resolve()
        self.requirements = requirements
        self.data_base = data_base
        self._manifests = {}
        self._packages = {}

    def base(self, notebook):
        return self.root if self.data_base == "root" else notebook.parent

    def declared(self, notebook):
        """Use the closest manifest, preferring requirements.txt within a folder."""
        if notebook.parent in self._manifests:
            return self._manifests[notebook.parent]
        if self.requirements:
            candidates = [self.requirements]
        else:
            candidates = []
            folder = notebook.parent
            while folder.is_relative_to(self.root):
                candidates.extend([folder / "requirements.txt", folder / "pyproject.toml"])
                if folder == self.root:
                    break
                folder = folder.parent
        selected = None
        for path in candidates:
            if not self.requirements and not path.is_file():
                continue
            if path not in self._packages:
                self._packages[path] = read_manifest(path, self.root)
            if self._packages[path] is not None:
                selected = self._packages[path]
                break
        self._manifests[notebook.parent] = selected
        return selected

    def distribution(self, name, notebook):
        if name in sys.stdlib_module_names or name in sys.builtin_module_names:
            return None
        for folder in (notebook.parent, self.root, self.root / "src"):
            for candidate in (folder / (name + ".py"), folder / name):
                if under(self.root, candidate) and candidate.exists():
                    return None
        return ALIASES.get(name, name)

    @cached_property
    def index(self):
        files = {}
        for p in walk_files(self.root):
            if any(part.startswith(".") for part in p.relative_to(self.root).parts):
                continue
            files.setdefault(p.name, []).append(p)
        return files

    def suggestion(self, name, notebook):
        matches = self.index.get(name, [])
        if len(matches) != 1:
            return None
        return Path(os.path.relpath(matches[0], self.base(notebook))).as_posix()
