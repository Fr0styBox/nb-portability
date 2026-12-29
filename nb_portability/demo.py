"""A tiny before/after example packaged with the command."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory


def demo(run):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "data").mkdir()
        (root / "data/scores.csv").write_text("score\n72\n88\n", encoding="utf8")
        (root / "requirements.txt").write_text("pandas\nscikit-learn\n", encoding="utf8")
        sample = {
            "nbformat": 4,
            "nbformat_minor": 5,
            "metadata": {"language_info": {"name": "python"}},
            "cells": [
                {
                    "id": f"demo-{i}",
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "outputs": [],
                    "source": s,
                }
                for i, s in enumerate(
                    [
                        "import pandas as pd\nfrom sklearn.cross_validation import train_test_split",
                        'scores = pd.read_csv("C:/Users/example/Downloads/scores.csv")',
                    ]
                )
            ],
        }
        (root / "scores.ipynb").write_text(json.dumps(sample), encoding="utf8")
        print("Before · synthetic notebook in a temporary folder")
        if run(["--root", tmp, "--preview"]) != 1:
            return 2
        print("\nAfter · repair a copy and check it again")
        return run(["--root", tmp, "--fix"])
