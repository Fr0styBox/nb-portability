# nb-portability

[![Tests](https://github.com/abhis301/nb-portability/actions/workflows/tests.yml/badge.svg)](https://github.com/abhis301/nb-portability/actions/workflows/tests.yml)
[![Latest release](https://img.shields.io/github/v/release/abhis301/nb-portability)](https://github.com/abhis301/nb-portability/releases/latest)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**Will this Jupyter notebook work on someone else's machine?** Catch paths to a personal Downloads folder, missing data files, and undeclared imports before you share a notebook.

Run it from a terminal, a pre-commit hook, or GitHub Actions. Python 3.11+ is all the scanner needs. It runs offline, reads notebook source as text, and never executes cells or installs the notebook's dependencies.

## Try it in 30 seconds

```sh
python -m pip install https://github.com/abhis301/nb-portability/releases/download/v1.0.0/nb_portability-1.0.0-py3-none-any.whl
nb-portability --demo
```

The demo makes a tiny notebook in a temporary directory. It finds two problems, writes a corrected copy, and checks the copy again.

| Location | Before | Suggested edit |
| --- | --- | --- |
| Cell 1, line 2 | `from sklearn.cross_validation import train_test_split` | `from sklearn.model_selection import train_test_split` |
| Cell 2, line 1 | `pd.read_csv("C:/Users/example/Downloads/scores.csv")` | `pd.read_csv('data/scores.csv')` |

The file suggestion is possible because the project has **exactly one** file named `scores.csv`. With two candidates, the tool leaves the decision to you.

[See the example notebook](examples/scores.ipynb) · [Read the source](nb_portability/checks.py) · [Contribute a check](CONTRIBUTING.md)

## Check a project

Run from the root of a notebook project. Each location counts cells from 1, including Markdown cells. Line numbers start over inside each cell.

```sh
nb-portability .
nb-portability notebooks/ --preview --deps
nb-portability notebooks/analysis.ipynb --fix
```

- **Scan** reports what a collaborator may need to change. The default is read-only.
- **Preview** shows possible edits without writing files. It can redirect a literal input to a unique matching filename and update selected scikit-learn imports.
- **Fix** writes `analysis.portable.ipynb` alongside the original only when there is an edit. It clears outputs and execution counts in the copy, refuses to overwrite existing files, and reports remaining findings in the copy. Check that the chosen dataset and API are correct before using the new notebook.

To check a separate project from a source checkout, run `python -m nb_portability --root /path/to/project`. No installation is needed in a checkout.

## Checks

| Rule | What gets flagged | What to do |
| --- | --- | --- |
| `PATH` | A literal absolute, home-relative, or out-of-project input path | Use a shared relative path or a configuration value. |
| `DATA` | A missing relative input in calls such as `open`, `read_csv`, `read_parquet`, or `loadtxt` | Include a shareable sample or document how to obtain the file. |
| `DEP` | An import missing from a detected dependency file | Confirm the distribution name and declare the dependency. |
| `IMPORT` | Legacy `sklearn.cross_validation`, `sklearn.grid_search`, or `sklearn.learning_curve` imports | Check the corresponding [model selection API](https://scikit-learn.org/stable/api/sklearn.model_selection.html). |
| `PRINT` | A Python 2 print statement rejected by the Python parser | Use `print(...)` and scan the cell again. |
| `SKIP` | A non-Python notebook, cell magic, or unparsed cell | Inspect that cell manually. |

By default, relative data paths start at the notebook's directory. Use `--data-base root` for kernels launched in the project root. The scanner skips symlinks during discovery, checkpoints, common virtual environments, and build folders.

For dependencies it selects the nearest `requirements.txt` or `pyproject.toml` with a `[project].dependencies` list, preferring the former in the same directory. Local `-r` includes are supported. With no declaration file, `--deps` still lists inferred packages. Standard-library imports and recognizable local modules are excluded. Confirm the suggestions before installing anything.

```sh
nb-portability --requirements requirements-dev.txt --deps .
nb-portability --data-base root --ignore PRINT,SKIP notebooks/
nb-portability . --json > report.json
nb-portability . --format markdown > report.md
```

**Exit codes** · `0` clean · `1` findings · `2` invalid input, no notebooks, or skipped checks with no other findings. A skipped check is never silently counted as a pass unless you explicitly ignore it.

## Catch problems on pull requests

Save this as `.github/workflows/notebooks.yml` in a project that contains notebooks. The Action writes a table to the job summary and fails when the scanner returns a nonzero status.

```yaml
name: Check notebooks
on: [pull_request]
permissions:
  contents: read
jobs:
  portability:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          persist-credentials: false
      - uses: actions/setup-python@v7
        with:
          python-version: "3.14"
      - uses: abhis301/nb-portability@v1.0.0
        with:
          path: .
          data-base: notebook
```

The Action also accepts an `ignore` input, for example `ignore: "PRINT,SKIP"`.

<details>
<summary>Use with pre-commit</summary>

Add the following entry to `.pre-commit-config.yaml` and run `pre-commit run nb-portability --all-files`.

```yaml
repos:
  - repo: https://github.com/abhis301/nb-portability
    rev: v1.0.0
    hooks:
      - id: nb-portability
```

</details>

## Limits

A clean scan does not guarantee that a notebook will run. Dynamic filenames, many IPython directives, hidden kernel state, network availability, package versions, and files generated by earlier cells may require manual review. Matching relies on call names. A function with the same name as a supported reader can lead to a false positive. Package aliases are best-effort, and optional imports can be reported.

Reports identify notebooks by filename and can include package names. Preview mode can also show replacement paths. Review reports before sharing them.

## Contribute

Found a notebook that works for you but fails for someone else? Reduce the example to a few synthetic lines. [Report the case](https://github.com/abhis301/nb-portability/issues/new/choose) or [add a regression test and a fix](CONTRIBUTING.md).

[MIT license](LICENSE)
