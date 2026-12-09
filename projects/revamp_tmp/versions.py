"""Where each paper's annotation tables live: annotations/<paper id>/v4/.

In that folder: records.csv, notes.csv, vectors.csv (the tables to review), and process/
(reader/ as first read, review/ with the reviewer's verdicts). Older sets are in archive/.
"""
from pathlib import Path

HERE = Path(__file__).parent
VERSION = "v4"


def papers(only=()):
    """Paper folders, in name order."""
    return [f for f in sorted((HERE / "annotations").iterdir()) if f.is_dir() and (not only or f.name in only)]


def current(paper_folder, version=""):
    return paper_folder / (version or VERSION)
