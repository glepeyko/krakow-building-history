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


def page_html(title):
    """Fallback when the API answers 429: the article page itself.
    Returns {title, revid, text, categories} or None (404)."""
    import html as htmlmod
    import re
    url = "https://pl.wikipedia.org/wiki/" + quote(title.replace(" ", "_"))
    for attempt in range(5):
        r = requests.get(url, headers=HEADERS, timeout=60)
        if r.status_code == 429:
            time.sleep(30 * (attempt + 1))
            continue
        if r.status_code == 404:
            return None
        r.raise_for_status()
        h = r.text
        rev = re.search(r'"wgRevisionId":(\d+)', h)
        t = re.search(r'"wgPageName":"([^"]+)"', h)
        cats = re.search(r'"wgCategories":\[([^\]]*)\]', h)
        body = h.split('id="mw-content-text"', 1)[-1].split(">", 1)[-1]
        body = body.split('id="catlinks"', 1)[0]
        body = re.sub(r"(?s)<(script|style|table|sup)[^>]*>.*?</\1>", " ", body)
        body = re.sub(r"(?s)<h[2-4][^>]*>(.*?)</h[2-4]>", lambda m: "\n\n== " + re.sub("<[^>]+>", "", m.group(1)) + " ==\n", body)
        body = re.sub(r"</(p|li|dd)>", "\n", body)
        text = htmlmod.unescape(re.sub(r"<[^>]+>", "", body))
        text = re.sub(r"\[edytuj[^\]]*\]", "", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
        return {"title": json.loads('"' + t.group(1) + '"').replace("_", " ") if t else title,
                "revid": int(rev.group(1)) if rev else None,
                "categories": json.loads("[" + cats.group(1) + "]") if cats else [],
                "text": text}
    raise RuntimeError("Wikipedia keeps answering 429")


def main():
    places = json.loads(PLACES.read_text(encoding="utf-8"))["places"]
    OUT.mkdir(parents=True, exist_ok=True)
    for p in places:
        out = OUT / f"{p['id']}.json"
        if out.exists() or not p.get("wikipedia"):
            continue
        title = p["wikipedia"]
        page = page_html(title)
        if page is None:
            print("MISSING", p["id"], title, file=sys.stderr)
            time.sleep(4)
            continue
        t, revid = page["title"], page["revid"]
        rec = {"title": t, "url": "https://pl.wikipedia.org/wiki/" + quote(t.replace(" ", "_")),
               "revid": revid,
               "permalink": f"https://pl.wikipedia.org/w/index.php?title={quote(t.replace(' ', '_'))}&oldid={revid}",
               "text": page["text"]}
        out.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        print("ok", p["id"], t, len(rec["text"]))
        time.sleep(4)


if __name__ == "__main__":
    main()
