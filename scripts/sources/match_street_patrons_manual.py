"""Apply data/research/street_patrons_manual.json (iteration 5): street →
pl.wikipedia title picked by hand for streets the automatic name match
missed. Looks the titles up in Wikidata (item, label, description, years)
and adds them to data/research/street_patrons.json with method
"editor-match" and status "ai_draft_unverified". Streets already in the file
are left alone.

    python scripts/sources/match_street_patrons_manual.py
"""
import json
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "sources"))
from match_street_patrons import OUT, sparql  # noqa: E402

MANUAL = ROOT / "data" / "research" / "street_patrons_manual.json"


def label(b, title):
    lab = b.get("pLabel", {}).get("value", "")
    if not lab or (lab[:1] == "Q" and lab[1:].isdigit()):
        lab = title.split(" (")[0]
    return lab


def main():
    manual = json.loads(MANUAL.read_text(encoding="utf-8"))["streets"]
    d = json.loads(OUT.read_text(encoding="utf-8"))
    have = {s["street"] for s in d["streets"] if s["method"] != "editor-match"}
    streets = {s["name"]: s["file"] for s in json.loads((ROOT / "data" / "streets.json").read_text(encoding="utf-8"))}
    urls = {t: "https://pl.wikipedia.org/wiki/" + quote(t.replace(" ", "_"), safe="(),'") for t in manual.values()}
    vals = " ".join(f"<{u}>" for u in urls.values())
    q = f"""
SELECT ?art ?p ?pLabel ?pDescription ?links ?human ?birth ?death WHERE {{
  VALUES ?art {{ {vals} }}
  ?art schema:about ?p . ?p wikibase:sitelinks ?links .
  FILTER NOT EXISTS {{ ?p wdt:P31 wd:Q4167410 }}
  OPTIONAL {{ ?p wdt:P31 wd:Q5 . BIND(true AS ?human) }}
  OPTIONAL {{ ?p wdt:P569 ?birth }} OPTIONAL {{ ?p wdt:P570 ?death }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "pl,en". }}
}}"""
    found = {}
    for b in sparql(q):
        found.setdefault(b["art"]["value"], b)
    add, missing = [], []
    for street, title in manual.items():
        b = found.get(urls[title])
        if street in have or street not in streets:
            continue
        if not b:
            missing.append(f"{street} → {title}")
            continue
        n = len(json.loads((ROOT / "data" / "streets" / f"{streets[street]}.json").read_text(encoding="utf-8")).get("numbers", {}))
        yr = lambda k: int(b[k]["value"][:5].lstrip("+")[:4]) if k in b and b[k]["value"][:1] in "+0123456789" else None
        add.append({"street": street, "addresses": n, "wikidata": b["p"]["value"].rsplit("/", 1)[1],
                    "label": label(b, title), "description": b.get("pDescription", {}).get("value", ""),
                    "birth": yr("birth"), "death": yr("death"), "wikipedia": urls[title], "title": "",
                    "sitelinks": int(b["links"]["value"]), "alternatives": [], "person": "human" in b,
                    "method": "editor-match", "status": "ai_draft_unverified", "matched_at": date.today().isoformat()})
    d["streets"] = sorted([s for s in d["streets"] if s["method"] != "editor-match"] + add, key=lambda s: s["street"])
    d["stats"]["editor_matched"] = len(add)
    d["stats"]["addresses_matched"] = sum(s["addresses"] for s in d["streets"])
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for s in add:
        print(f'{s["street"]} ({s["addresses"]}) → {s["label"]} {s["birth"] or ""}–{s["death"] or ""} | {s["description"][:60]}')
    print("missing:", missing)
    print(len(add), sum(s["addresses"] for s in add))


if __name__ == "__main__":
    main()
