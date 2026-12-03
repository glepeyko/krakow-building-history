"""Street patrons by name (iteration 5, plan B5).

For Kraków streets without a story whose name looks like "<first name(s)>
<surname>" in the genitive ("Leona Petrażyckiego", "Księdza Stanisława
Truszkowskiego"), generate nominative candidates ("Leon Petrażycki") and look
them up among humans on Wikidata (exact Polish label or alias). A match is
kept only when
  * it is unique (or one candidate has 3× the sitelinks of the next),
  * the person has a Polish connection (citizenship of a Polish state or a
    state that ruled Polish lands, or born/died in Poland) or is world-famous
    (≥ 60 sitelinks), and
  * the person has a pl.wikipedia article.
The result is a heuristic: data/research/street_patrons.json carries
status "ai_draft_unverified" until the owner approves it (one checkbox per
street in the review doc). Wikidata = CC0.

    python scripts/sources/match_street_patrons.py
"""
import json
import re
import sys
import time
import unicodedata
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "research" / "street_patrons.json"
SPARQL = "https://query.wikidata.org/sparql"
HEADERS = {"User-Agent": "krakow-building-history/1.0 (research; static site)",
           "Accept": "application/sparql-results+json"}

TITLES = {"księdza": "ks.", "generała": "gen.", "kardynała": "kard.", "biskupa": "bp", "arcybiskupa": "abp",
          "marszałka": "marsz.", "pułkownika": "płk", "profesora": "prof.", "doktora": "dr", "majora": "mjr",
          "rotmistrza": "rtm.", "kapitana": "kpt.", "porucznika": "por.", "podpułkownika": "ppłk",
          "hetmana": "hetm.", "admirała": "adm.", "doktor": "dr", "inżyniera": "inż.", "komandora": "kmdr",
          "harcmistrza": "hm.", "brata": "br.", "siostry": "s.", "ojca": "o.", "matki": "m."}
SAINTS = {"świętego": "święty", "świętej": "święta", "błogosławionego": "błogosławiony",
          "błogosławionej": "błogosławiona"}
TITLE_WORDS = {"ks.": ("duchown", "ksiądz", "prezbiter", "kapłan", "biskup", "prałat", "zakonnik"),
               "kard.": ("kardynał",), "gen.": ("generał", "wojskow"), "bp": ("biskup",), "abp": ("arcybiskup",),
               "płk": ("pułkownik", "wojskow", "oficer"), "prof.": ("profesor", "naukow", "uczon")}
SKIP_FIRST = {"króla", "królowej", "papieża",
              "osiedle", "aleja", "plac", "rondo", "most", "bulwar", "park", "skwer", "kopiec"}
# States whose citizens count as a Polish connection.
POLISH_STATES = {"Q36", "Q211274", "Q207272", "Q172107", "Q151624", "Q1649871", "Q28513", "Q131964",
                 "Q34266", "Q27306", "Q43287", "Q154195", "Q156199", "Q1771194", "Q2264015", "Q7318"}


def word_forms(w, last):
    """Nominative candidates for one genitive word."""
    lw = w
    out = set()
    rules = [
        ("skiego", "ski"), ("ckiego", "cki"), ("dzkiego", "dzki"), ("ńskiego", "ński"),
        ("iego", "i"), ("ego", "y"), ("ego", "i"),
        ("skiej", "ska"), ("ckiej", "cka"), ("dzkiej", "dzka"), ("owej", "owa"), ("ej", "a"),
        ("ii", "ia"), ("ji", "ja"), ("y", "a"), ("i", "a"), ("y", "o"), ("i", "o"),
        ("ła", "eł"), ("ka", "ek"), ("ra", "er"), ("nia", "ń"), ("cia", "ć"), ("sia", "ś"), ("zia", "ź"),
        ("dzia", "dź"), ("ca", "ec"), ("a", ""),
    ]
    for suf, rep in rules:
        if lw.endswith(suf) and len(lw) > len(suf) + 1:
            out.add(lw[: -len(suf)] + rep)
    if not out:
        out.add(lw)
    return out


def candidates(street):
    words = street.replace("„", "").replace("”", "").split()
    if len(words) < 2 or any(c.isdigit() for c in street):
        return None, set()
    title = ""
    if words[0].lower() in SKIP_FIRST:
        return None, set()
    if words[0].lower() in SAINTS:
        st = SAINTS[words[0].lower()]
        rest = words[1:]
        if len(rest) != 1:
            return None, set()
        noms = word_forms(rest[0], True)
        return "św.", {f"{st} {n}" for n in noms} | {f"św. {n}" for n in noms}
    if words[0].lower() in TITLES:
        title = TITLES[words[0].lower()]
        words = words[1:]
    if len(words) < 2 or len(words) > 4:
        return None, set()
    if not all(w[:1].isupper() for w in words):
        return None, set()
    # Hyphenated surnames: decline each part ("Sawy-Calińskiego" → "Sawa-Caliński").
    forms = []
    for i, w in enumerate(words):
        parts = w.split("-")
        pf = [word_forms(p, i == len(words) - 1) for p in parts]
        combos = {""}
        for f in pf:
            combos = {(c + "-" if c else "") + x for c in combos for x in f}
        forms.append(combos)
    names = {""}
    for f in forms:
        names = {(n + " " if n else "") + x for n in names for x in f}
    return title, {n for n in names if len(n) > 4}


PLACE_RULES = [("icka", "ice"), ("ycka", "yce"), ("owska", "ów"), ("owska", "owo"), ("owska", "owa"),
               ("ewska", "ew"), ("ińska", "in"), ("yńska", "yn"), ("ańska", "ań"), ("ańska", "ane"),
               ("eńska", "eń"), ("ńska", "ńsk"), ("iecka", "iec"), ("ecka", "ec"), ("ocka", "ock"),
               ("rska", "rk"), ("awska", "awa"), ("ska", "sk"), ("ska", "sko"), ("ska", "ski"),
               ("ska", "y"), ("ska", "a"), ("ska", ""), ("cka", "ce"), ("cka", "c"), ("dzka", "dz"),
               ("icka", "ica"), ("ecka", "ce"), ("ińska", "ino"), ("ówka", "ówka")]


def place_candidates(street):
    """'Myślenicka' → {'Myślenice', …}: one-word adjectival street names;
    any one- or two-word street is also tried as itself ('Golkowice'), but
    such a noun match is kept only for a place inside Kraków."""
    if not street[:1].isupper() or len(street.split()) > 2 or any(c.isdigit() for c in street):
        return set()
    out = {street}
    if " " in street or not street.endswith(("ska", "cka", "dzka")):
        return out
    for suf, rep in PLACE_RULES:
        if street.endswith(suf) and len(street) > len(suf) + 2:
            out.add(street[: -len(suf)] + rep)
    return out


def lookup_places(names):
    """Settlements (Q486972 subclasses) in Poland, or any place located in
    Kraków (P131* Q31487), with an exact Polish label."""
    vals = " ".join(json.dumps(n, ensure_ascii=False) + "@pl" for n in names)
    q = f"""
SELECT ?name ?p ?pLabel ?pDescription ?links ?art ?krk WHERE {{
  VALUES ?name {{ {vals} }}
  ?p rdfs:label ?name ; wdt:P17 wd:Q36 ; wikibase:sitelinks ?links .
  OPTIONAL {{ ?p wdt:P131+ wd:Q31487 . BIND(true AS ?krk) }}
  FILTER(BOUND(?krk) || EXISTS {{ ?p wdt:P31/wdt:P279* wd:Q486972 }})
  FILTER NOT EXISTS {{ ?p wdt:P31 wd:Q79007 }}
  OPTIONAL {{ ?art schema:about ?p ; schema:isPartOf <https://pl.wikipedia.org/> }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "pl,en". }}
}}"""
    out = {}
    for b in sparql(q):
        qid = b["p"]["value"].rsplit("/", 1)[1]
        out.setdefault(b["name"]["value"], {})[qid] = {
            "wikidata": qid, "label": b.get("pLabel", {}).get("value", ""),
            "description": b.get("pDescription", {}).get("value", ""),
            "links": int(b["links"]["value"]), "wikipedia": b.get("art", {}).get("value", ""),
            "krakow": "krk" in b, "noun": b["name"]["value"] == b.get("_street", "")}
    return out


def sparql(query):
    for attempt in range(6):
        r = requests.post(SPARQL, data={"query": query}, headers=HEADERS, timeout=180)
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(20 * (attempt + 1))
            continue
        r.raise_for_status()
        return r.json()["results"]["bindings"]
    raise RuntimeError("SPARQL keeps failing")


def lookup(names):
    vals = " ".join(json.dumps(n, ensure_ascii=False) + "@pl" for n in names)
    q = f"""
SELECT ?name ?p ?pLabel ?pDescription ?links ?birth ?death ?art
       (GROUP_CONCAT(DISTINCT STRAFTER(STR(?c), "entity/"); separator=",") AS ?cit)
       (GROUP_CONCAT(DISTINCT STRAFTER(STR(?pc), "entity/"); separator=",") AS ?pcs)
WHERE {{
  VALUES ?name {{ {vals} }}
  {{ ?p rdfs:label ?name }} UNION {{ ?p skos:altLabel ?name }}
  ?p wdt:P31 wd:Q5 ; wikibase:sitelinks ?links .
  OPTIONAL {{ ?p wdt:P27 ?c }}
  OPTIONAL {{ ?p (wdt:P19|wdt:P20)/wdt:P17 ?pc }}
  OPTIONAL {{ ?p wdt:P569 ?b . BIND(YEAR(?b) AS ?birth) }}
  OPTIONAL {{ ?p wdt:P570 ?d . BIND(YEAR(?d) AS ?death) }}
  OPTIONAL {{ ?art schema:about ?p ; schema:isPartOf <https://pl.wikipedia.org/> }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "pl,en". }}
}} GROUP BY ?name ?p ?pLabel ?pDescription ?links ?birth ?death ?art"""
    out = {}
    for b in sparql(q):
        qid = b["p"]["value"].rsplit("/", 1)[1]
        rec = out.setdefault(b["name"]["value"], {}).setdefault(qid, {
            "wikidata": qid, "label": b.get("pLabel", {}).get("value", ""),
            "description": b.get("pDescription", {}).get("value", ""),
            "links": int(b["links"]["value"]), "birth": None, "death": None, "wikipedia": "",
            "states": set()})
        for k in ("birth", "death"):
            if k in b and rec[k] is None:
                rec[k] = int(float(b[k]["value"]))
        if "art" in b:
            rec["wikipedia"] = b["art"]["value"]
        rec["states"] |= set(filter(None, b.get("cit", {}).get("value", "").split(",")))
        rec["states"] |= set(filter(None, b.get("pcs", {}).get("value", "").split(",")))
    return out


def normalize(s):
    s = unicodedata.normalize("NFKD", (s or "").replace("ł", "l").replace("Ł", "L"))
    return "".join(c for c in s if not unicodedata.combining(c)).lower().strip()


def main():
    nostory = json.loads(sys.argv[1] and Path(sys.argv[1]).read_text(encoding="utf-8")) if len(sys.argv) > 1 else None
    if nostory is None:
        streets = json.loads((ROOT / "data" / "streets.json").read_text(encoding="utf-8"))
        nostory = []
        for s in streets:
            if "(gmina" in s["name"]:
                continue
            d = json.loads((ROOT / "data" / "streets" / f"{s['file']}.json").read_text(encoding="utf-8"))
            st = dict(d.get("story") or {})
            # patrons this script found earlier count as "no story", so a re-run
            # regenerates them instead of dropping them
            st["named_after"] = [x for x in st.get("named_after", [])
                                 if not any(str(v).startswith("name-match") for v in x.get("via", []))]
            if not any(st.get(k) for k in ("named_after", "names", "old_names", "wikipedia", "history")):
                nostory.append([len(d.get("numbers", {})), s["name"]])
    cand = {}
    for n, street in nostory:
        title, names = candidates(street)
        if names:
            cand[street] = (n, title, names)
    allnames = sorted({x for _, _, ns in cand.values() for x in ns})
    print(f"{len(cand)} streets look like person names; {len(allnames)} candidate names", flush=True)
    found = {}
    for i in range(0, len(allnames), 300):
        found.update(lookup(allnames[i:i + 300]))
        print(f"  looked up {min(i + 300, len(allnames))}/{len(allnames)}", flush=True)
        time.sleep(2)
    out, stats = [], {"streets_considered": len(cand), "matched": 0, "ambiguous": 0, "no_match": 0,
                      "rejected_no_polish_link": 0, "rejected_no_plwiki": 0}
    for street, (n, title, names) in sorted(cand.items()):
        people = {}
        for nm in names:
            for qid, rec in found.get(nm, {}).items():
                people[qid] = rec
        if not people:
            stats["no_match"] += 1
            continue
        ranked = sorted(people.values(), key=lambda r: -r["links"])
        if title in TITLE_WORDS and len(ranked) > 1:
            fit = [r for r in ranked if any(w in r["description"].lower() for w in TITLE_WORDS[title])]
            if len(fit) == 1:
                ranked = fit + [r for r in ranked if r is not fit[0]]
                ranked[0] = dict(ranked[0], links=max(r["links"] for r in ranked) * 2 + 1)
        if len(ranked) > 1 and ranked[0]["links"] < 2 * max(1, ranked[1]["links"]):
            stats["ambiguous"] += 1
            continue
        p = ranked[0]
        if not p["wikipedia"]:
            stats["rejected_no_plwiki"] += 1
            continue
        if not (p["states"] & POLISH_STATES) and p["links"] < 60:
            stats["rejected_no_polish_link"] += 1
            continue
        stats["matched"] += 1
        out.append({"street": street, "addresses": n, "wikidata": p["wikidata"], "label": p["label"],
                    "description": p["description"], "birth": p["birth"], "death": p["death"],
                    "wikipedia": p["wikipedia"], "title": title, "sitelinks": p["links"],
                    "alternatives": [r["wikidata"] for r in ranked[1:4]],
                    "person": True, "method": "name-match", "status": "ai_draft_unverified",
                    "matched_at": date.today().isoformat()})
    # Second pass: streets named after a town ("Myślenicka" → Myślenice).
    pc = {street: (n, place_candidates(street)) for n, street in nostory}
    pc = {k: v for k, v in pc.items() if v[1]}
    pnames = sorted({x for _, ns in pc.values() for x in ns})
    pfound = {}
    for i in range(0, len(pnames), 200):
        pfound.update(lookup_places(pnames[i:i + 200]))
        time.sleep(2)
    stats.update({"place_streets_considered": len(pc), "place_matched": 0, "place_ambiguous": 0})
    for street, (n, names) in sorted(pc.items()):
        hits = {}
        for nm in names:
            for qid, rec in pfound.get(nm, {}).items():
                if nm == street and not rec["krakow"]:
                    continue  # a common-noun street equal to some village's name
                hits[qid] = rec
        if not hits:
            continue
        ranked = sorted(hits.values(), key=lambda r: -r["links"])
        krk = [r for r in ranked if r["krakow"]]
        if len(krk) == 1:  # a part of Kraków with that name wins
            ranked = krk + [r for r in ranked if r is not krk[0]]
            ranked[0] = dict(ranked[0], links=max(r["links"] for r in ranked) * 3 + 1)
        # Many villages share a name: keep only a clear winner (a town with
        # 3× the sitelinks of the next candidate) that has a pl.wikipedia article.
        if len(ranked) > 1 and ranked[0]["links"] < 3 * max(1, ranked[1]["links"]):
            stats["place_ambiguous"] += 1
            continue
        p = ranked[0]
        if not p["wikipedia"]:
            continue
        # "Osiedle Górali" → item "Osiedle Górali": the street IS the place, which
        # tells the visitor nothing (and same-named nouns are often not the origin)
        if street.startswith("Osiedle ") or normalize(p["label"]) == normalize(street):
            continue
        stats["place_matched"] += 1
        out.append({"street": street, "addresses": n, "wikidata": p["wikidata"], "label": p["label"],
                    "description": p["description"], "birth": None, "death": None,
                    "wikipedia": p["wikipedia"], "title": "", "sitelinks": p["links"],
                    "alternatives": [r["wikidata"] for r in ranked[1:4]], "person": False,
                    "method": "name-match-place", "status": "ai_draft_unverified",
                    "matched_at": date.today().isoformat()})
    stats["addresses_matched"] = sum(r["addresses"] for r in out)
    OUT.write_text(json.dumps({"about": __doc__.strip().split("\n\n")[0] + " See the script docstring.",
                               "stats": stats, "streets": out}, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
