# Contributing to nb-portability

A good contribution starts with a notebook that surprises someone who clones it. A small reproducer is enough. Never share a real dataset, a token, or private output.

## Find a task

Check [good first issues](https://github.com/abhis301/nb-portability/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) or [open an issue](https://github.com/abhis301/nb-portability/issues/new/choose) with the missing behavior. Check for another active pull request before starting.

## Run locally

[Fork this repository](https://github.com/abhis301/nb-portability/fork), clone your fork, and use Python 3.11 or later. You can run the tests without installing Jupyter or any data science packages.

```sh
git switch -c improve-notebook-check
python -m nb_portability --demo
python -m unittest discover -s tests -v
python -m nb_portability examples --deps
```

## Add a check

1. In [tests/test_cli.py](tests/test_cli.py), create a tiny notebook using `self.put(...)`. Add a failing case and a similar case that should pass.
2. Change [checks.py](nb_portability/checks.py) for syntax rules or [project.py](nb_portability/project.py) for project and dependency handling.
3. Preserve cell and line numbers. Avoid printing raw source. Never execute a notebook, import one of its dependencies, or fetch a dataset.
4. Run the tests again. If a rule can edit a copy, test ambiguity and verify the original file stays untouched.
5. Push your branch to your fork and open a pull request against `main`. Include the example that motivated your change and the test results.

For example, a new reader should recognize the missing file while leaving the dynamic path alone.

```python
def test_parquet_inputs(self):
    self.put('pd.read_parquet("missing.parquet")', 'pd.read_parquet(config.path)')
    self.assertEqual(self.rules(), ["DATA"])
```

If you use Ruff, the formatting and lint settings are in `pyproject.toml`. Changes are distributed under the project's MIT license.
