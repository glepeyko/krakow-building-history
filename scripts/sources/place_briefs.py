"""Short briefs (lead + history sections, ≤ 6,000 characters) from the cached
place articles, for the writing agents: source-data/raw/wiki_places/briefs/.
    python scripts/sources/place_briefs.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "source-data" / "raw" / "wiki_places"
KEEP = re.compile(r"histor|dzieje|przyłącz|nazw|etymolog|położenie|charakter|opis|podział|osiedl|zabyt", re.I)


def brief(text, limit=6000):
    parts = re.split(r"\n\n== (.*?) ==\n", text)
    out = parts[0][:1800]
    for head, body in zip(parts[1::2], parts[2::2]):
        if KEEP.search(head) and len(out) < limit:
            out += f"\n\n== {head} ==\n" + body[: limit - len(out)]
    return out


def main():
    (SRC / "briefs").mkdir(exist_ok=True)
    for p in sorted(SRC.glob("*.json")):
        j = json.loads(p.read_text(encoding="utf-8"))
        (SRC / "briefs" / f"{p.stem}.txt").write_text(
            f"{j['title']} — {j['permalink']}\n\n{brief(j['text'])}", encoding="utf-8")


if __name__ == "__main__":
    main()
