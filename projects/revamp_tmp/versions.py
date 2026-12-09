"""Where each paper's annotation tables live.

Every set of tables sits in its own dated folder, annotations/<paper id>/<YYYY-MM-DD>_<short description>/,
so no tables lie loose beside older or newer ones. The names sort by date; the last one is the current set.
"""
import re
from pathlib import Path

HERE = Path(__file__).parent
DATED = re.compile(r"^\d{4}-\d{2}-\d{2}_")


def papers(only=()):
    """Paper folders, in name order."""
    return [f for f in sorted((HERE / "annotations").iterdir()) if f.is_dir() and (not only or f.name in only)]


def current(paper_folder, version=""):
    """The named dated folder, or the latest one; None if the paper has none."""
    if version:
        return paper_folder / version
    dated = sorted(d for d in paper_folder.iterdir() if d.is_dir() and DATED.match(d.name))
    return dated[-1] if dated else None
