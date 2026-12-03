"""Cache pl.wikipedia articles about Kraków's districts and former villages
(iteration 5, plan B4) as plain text, for the writing and verifying agents.

    python scripts/sources/fetch_place_articles.py

Reads data/research/places.json (the list of places, committed) and writes
source-data/raw/wiki_places/<id>.json = {title, url, revid, permalink, text}.
Requests are spaced 4 s apart (Wikipedia rate-limits). Wikipedia text is
CC BY-SA: it is only cached here as research input; the site shows our own
summary with a link, never the article text.
"""
import json
import sys
import time
from pathlib import Path
from urllib.parse import quote

import requests

ROOT = Path(__file__).resolve().parents[2]
PLACES = ROOT / "data" / "research" / "places.json"
OUT = ROOT / "source-data" / "raw" / "wiki_places"
API = "https://pl.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "krakow-building-history/1.0 (research; static site)"}


def api(**params):
    params.update(format="json", formatversion=2)
    for attempt in range(5):
        r = requests.get(API, params=params, headers=HEADERS, timeout=60)
        if r.status_code == 429:
            time.sleep(30 * (attempt + 1))
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError("Wikipedia keeps answering 429")


def main():
    places = json.loads(PLACES.read_text(encoding="utf-8"))["places"]
    OUT.mkdir(parents=True, exist_ok=True)
    for p in places:
        out = OUT / f"{p['id']}.json"
        if out.exists() or not p.get("wikipedia"):
            continue
        title = p["wikipedia"]
        j = api(action="query", prop="extracts|revisions", explaintext=1, redirects=1,
                titles=title, rvprop="ids")
        page = j["query"]["pages"][0]
        if page.get("missing"):
            print("MISSING", p["id"], title, file=sys.stderr)
            time.sleep(4)
            continue
        revid = page["revisions"][0]["revid"]
        t = page["title"]
        rec = {"title": t, "url": "https://pl.wikipedia.org/wiki/" + quote(t.replace(" ", "_")),
               "revid": revid,
               "permalink": f"https://pl.wikipedia.org/w/index.php?title={quote(t.replace(' ', '_'))}&oldid={revid}",
               "text": page.get("extract", "")}
        out.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        print("ok", p["id"], t, len(rec["text"]))
        time.sleep(4)


if __name__ == "__main__":
    main()
