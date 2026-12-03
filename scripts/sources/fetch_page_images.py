"""Page images for the double-read owner lists (iteration 5, plan A1–A3).

The owner decision of 2026-12-02: a row from an old owner list is shown only
when two independent reads of the PAGE IMAGE agree; OCR text alone is never
trusted. This script puts the page images where the reading agents find them:

    source-data/raw/images/<source-id>/s0022.jpg        whole page
    source-data/raw/images/<source-id>/s0022_top.jpg    upper half (+5% overlap)
    source-data/raw/images/<source-id>/s0022_bot.jpg    lower half (+5% overlap)
    source-data/raw/images/<source-id>/s0022_c1.jpg …   columns (--columns 2)

Routes
  polona  IIIF tiles listed by
          https://polona.pl/api/library-object-query/digital-objects/<uuid>
          ("tiles"[i].info → .../full/max/0/default.jpg). Tile index i is the
          scan number of the Polona full-text ZIP (page0000 = tile 0) and the
          viewer's ?page= value (checked 2026-12-02).
  pdf     the cached PDF in source-data/raw/library/<id>/ rendered with
          pdftoppm (-r 300, grey).

Usage
  python scripts/sources/fetch_page_images.py nowolecki-1884 22-64 166-170
  python scripts/sources/fetch_page_images.py ksiega-adresowa-1913 351-399 --columns 2
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "data" / "research" / "library.json"
RAW = ROOT / "source-data" / "raw"
OUT = RAW / "images"
HEADERS = {"User-Agent": "krakow-building-history/1.0 (research; static site)"}


def parse_ranges(specs):
    scans = []
    for s in specs:
        if "-" in s:
            a, b = s.split("-")
            scans += range(int(a), int(b) + 1)
        else:
            scans.append(int(s))
    return scans


def load_source(sid):
    lib = json.loads(LIB.read_text(encoding="utf-8"))
    for s in lib["sources"] if isinstance(lib, dict) else lib:
        if s["id"] == sid:
            return s
    sys.exit(f"unknown source {sid}")


def crops(path: Path, columns: int):
    im = Image.open(path)
    w, h = im.size
    ov = int(h * 0.05)
    im.crop((0, 0, w, h // 2 + ov)).save(path.with_name(path.stem + "_top.jpg"), quality=92)
    im.crop((0, h // 2 - ov, w, h)).save(path.with_name(path.stem + "_bot.jpg"), quality=92)
    if columns > 1:
        cw = w // columns
        for c in range(columns):
            x0 = max(0, c * cw - int(cw * 0.04))
            x1 = min(w, (c + 1) * cw + int(cw * 0.04))
            col = im.crop((x0, 0, x1, h))
            col.crop((0, 0, x1 - x0, h // 2 + ov)).save(
                path.with_name(f"{path.stem}_c{c + 1}top.jpg"), quality=92)
            col.crop((0, h // 2 - ov, x1 - x0, h)).save(
                path.with_name(f"{path.stem}_c{c + 1}bot.jpg"), quality=92)


def polona(src, scans, outdir, columns):
    uuid = src["polona_uuid"]
    obj = requests.get(
        f"https://polona.pl/api/library-object-query/digital-objects/{uuid}",
        headers=HEADERS, timeout=60).json()
    tiles = obj["tiles"]
    for s in scans:
        p = outdir / f"s{s:04d}.jpg"
        if not p.exists():
            base = tiles[s]["info"].rsplit("/", 1)[0]
            r = requests.get(f"{base}/full/max/0/default.jpg", headers=HEADERS, timeout=120)
            r.raise_for_status()
            p.write_bytes(r.content)
        crops(p, columns)
        print("ok", p.name)


def pdf(src, scans, outdir, columns):
    pdf_path = RAW / "pdf" / f"{src['id']}.pdf"
    if not pdf_path.exists():
        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        with requests.get(src["url"], headers=HEADERS, timeout=600, stream=True) as r:
            r.raise_for_status()
            with open(pdf_path, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
    pdfs = [pdf_path]
    if not shutil.which("pdftoppm"):
        sys.exit("pdftoppm missing (apt-get install poppler-utils)")
    for s in scans:
        p = outdir / f"s{s:04d}.jpg"
        if not p.exists():
            # 300 dpi grey: the MTG PDFs keep the text as a 300 ppi mask over a
            # 75–150 ppi colour background; 200 dpi colour blurs the digits.
            subprocess.run(["pdftoppm", "-r", "300", "-gray", "-jpeg", "-jpegopt", "quality=92",
                            "-f", str(s), "-l", str(s),
                            "-singlefile", str(pdfs[0]), str(p.with_suffix(""))], check=True)
        crops(p, columns)
        print("ok", p.name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("scans", nargs="+")
    ap.add_argument("--columns", type=int, default=1)
    a = ap.parse_args()
    src = load_source(a.source)
    outdir = OUT / a.source
    outdir.mkdir(parents=True, exist_ok=True)
    scans = parse_ranges(a.scans)
    {"polona": polona, "pdf": pdf}[src["route"]](src, scans, outdir, a.columns)


if __name__ == "__main__":
    main()
