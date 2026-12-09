"""Extract each paper's text and tables from its PDF, in reading order, with PyMuPDF.

Run from this folder:  ../../.venv/bin/python extract_text.py [paper ids]

Reads   papers/<paper id>.pdf
Writes  text/<paper id>.txt          the running text, page by page, two-column pages read
                                     left column first, then right
        text/<paper id>.tables.txt   every table PyMuPDF finds, shown twice: as a grid (one table
                                     row per line, cells separated by " | ") and as laid out on the
                                     page (a row's label and its numbers on one line)
        text/<paper id>.extract_log.csv   per page: characters, tables, cells, empty cells, and
                                     whether the page needs to be read from the PDF image

A page is marked for reading from the image when it is a scan (its text is a recognition
layer under a full-page picture), when it has almost no text, or when a table found on it has
more than half of its cells empty. The reader then checks those pages in the PDF itself.

Replaces the ad-hoc pdftotext extractions of 2026-12-01 to 2026-12-08, which mixed the two
columns of some pages and dropped cells of Pusiol 2015, Table 1.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

try:
    import pymupdf
except ModuleNotFoundError:
    pymupdf = None

HERE = Path(__file__).parent
FLAGS = (pymupdf.TEXTFLAGS_TEXT & ~pymupdf.TEXT_PRESERVE_LIGATURES) if pymupdf else 0  # write "fi", not the ligature
GAP = 12  # points: how far a block may cross the page's middle and still count as one column
CAPTION = re.compile(r"^\s*(Figure|Fig\.?)\s*\d+", re.I)


def column_order(page):
    """Text blocks of a page in reading order: full-width blocks split the page into bands,
    and within each band the left column is read before the right. Figure legends, which
    often sit inside a column and break a sentence in two, are moved to the end of the page."""
    mid = page.rect.width / 2
    blocks = [b for b in page.get_text("blocks", flags=FLAGS) if b[6] == 0 and b[4].strip()]
    captions = [b for b in blocks if CAPTION.match(b[4])]
    blocks = [b for b in blocks if not CAPTION.match(b[4])]
    full = sorted((b for b in blocks if b[0] < mid - GAP and b[2] > mid + GAP), key=lambda b: b[1])
    cols = [b for b in blocks if not (b[0] < mid - GAP and b[2] > mid + GAP)]
    out, top = [], -1.0
    for stop in [b[1] for b in full] + [float("inf")]:
        band = [b for b in cols if top <= b[1] < stop]
        out += sorted((b for b in band if b[0] < mid - GAP / 2), key=lambda b: (b[1], b[0]))
        out += sorted((b for b in band if b[0] >= mid - GAP / 2), key=lambda b: (b[1], b[0]))
        nxt = [b for b in full if b[1] == stop]
        out += nxt
        top = stop
    return [b[4].rstrip() for b in out + sorted(captions, key=lambda b: (b[0] >= mid - GAP / 2, b[1]))]


def layout_lines(page, rect):
    """The words inside rect, one printed line per text line, spaced as on the page."""
    words = page.get_text("words", clip=rect, flags=FLAGS)
    if not words:
        return []
    widths = [(w[2] - w[0]) / max(len(w[4]), 1) for w in words]
    cw = sorted(widths)[len(widths) // 2] or 4.0  # median character width
    words.sort(key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    lines, cur, cy = [], [], None
    for w in words:
        y = (w[1] + w[3]) / 2
        if cy is not None and abs(y - cy) > 2.5:
            lines.append(cur)
            cur = []
        cur.append(w)
        cy = y if len(cur) == 1 else cy
    lines.append(cur)
    out = []
    for line in lines:
        s = ""
        for w in sorted(line, key=lambda w: w[0]):
            col = int(round((w[0] - rect.x0) / cw))
            s += " " * max(col - len(s), 1 if s else 0) + w[4]
        out.append(s.rstrip())
    return out


def layout_parts(page, rect):
    """Split a table region at the page's middle only when two tables sit side by side across a
    genuine empty vertical gutter; full-width multi-column tables stay whole."""
    mid = page.rect.width / 2
    if not rect.x0 < mid - GAP < mid + GAP < rect.x1:
        return [rect]
    words = page.get_text("words", clip=rect, flags=FLAGS)
    if any(w[0] < mid - 6 and w[2] > mid + 6 for w in words):
        return [rect]
    left_words = [w for w in words if w[2] <= mid]
    right_words = [w for w in words if w[0] >= mid]
    if not left_words or not right_words:
        return [rect]
    gutter = min(w[0] for w in right_words) - max(w[2] for w in left_words)
    if gutter < 14.0:
        return [rect]
    rect_cls = pymupdf.Rect if pymupdf is not None else type(rect)
    return [rect_cls(rect.x0, rect.y0, mid, rect.y1), rect_cls(mid, rect.y0, rect.x1, rect.y1)]


def is_scan(page):
    """A page whose text sits under a picture covering most of the page."""
    area = page.rect.width * page.rect.height
    for info in page.get_image_info():
        r = pymupdf.Rect(info["bbox"])
        if r.width * r.height > 0.6 * area:
            return True
    return False


def extract(pdf, paper):
    doc = pymupdf.open(pdf)
    text, tables, log = [], [], []
    for pno, page in enumerate(doc, start=1):
        text.append(f"===== PDF page {pno} =====")
        text += column_order(page)
        found = page.find_tables().tables
        cells = empty = 0
        worst = 0.0
        for ti, t in enumerate(found, start=1):
            grid = t.extract()
            n = sum(len(r) for r in grid)
            e = sum(1 for r in grid for c in r if not (c or "").strip())
            cells, empty = cells + n, empty + e
            worst = max(worst, e / n if n else 1.0)
            rect = pymupdf.Rect(t.bbox)
            tables.append(f"===== PDF page {pno}, table {ti} of {len(found)} "
                          f"({t.row_count} rows, {t.col_count} columns) =====")
            tables.append("--- grid: one table row per line, cells separated by ' | ' ---")
            for row in grid:
                tables.append(" | ".join(" ".join((c or "").split()) for c in row))
            parts = layout_parts(page, rect)
            for side, part in zip(("left column", "right column") if len(parts) == 2 else ("",), parts):
                tables.append(f"--- as laid out on the page{', ' + side if side else ''} ---")
                tables += layout_lines(page, part)
            tables.append("")
        chars = len(page.get_text(flags=FLAGS).strip())
        reasons = []
        if is_scan(page):
            reasons.append("scan with a recognition layer")
        if chars < 200:
            reasons.append("almost no text")
        if worst > 0.5:
            reasons.append(f"a table with {worst:.0%} of its cells empty")
        log.append({"paper_id": paper, "pdf_page": pno, "characters": chars, "tables": len(found),
                    "cells": cells, "empty_cells": empty,
                    "read_from_image": "; ".join(reasons)})
    (HERE / "text" / f"{paper}.txt").write_text("\n".join(text) + "\n", encoding="utf-8")
    tpath = HERE / "text" / f"{paper}.tables.txt"
    if tables:
        tpath.write_text("\n".join(tables) + "\n", encoding="utf-8")
    elif tpath.exists():
        tpath.unlink()
    with open(HERE / "text" / f"{paper}.extract_log.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(log[0]))
        w.writeheader()
        w.writerows(log)
    return log


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("papers", nargs="*", help="paper ids (default: every PDF in papers/)")
    args = ap.parse_args()
    (HERE / "text").mkdir(exist_ok=True)
    pdfs = sorted((HERE / "papers").glob("*.pdf"))
    if args.papers:
        pdfs = [p for p in pdfs if p.stem in args.papers]
    if not pdfs:
        sys.exit("no PDFs found")
    for pdf in pdfs:
        log = extract(pdf, pdf.stem)
        flagged = [f"p{r['pdf_page']} ({r['read_from_image']})" for r in log if r["read_from_image"]]
        print(f"{pdf.stem}: {len(log)} pages, {sum(r['tables'] for r in log)} tables, "
              f"{sum(r['cells'] for r in log)} cells ({sum(r['empty_cells'] for r in log)} empty)")
        if flagged:
            print("   read from the PDF image:", ", ".join(flagged))


if __name__ == "__main__":
    main()
