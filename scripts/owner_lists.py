"""Old owner lists → today's addresses (iteration 5, plan A1/A2).

Input: research/owners/<book>/agreed.json (rows on which two independent
image reads agree, or a third read settled; scripts/owner_reads.py).
Output: data/research/owner_lists.json, read by build.py:

  {"about", "batches": {"1884": {status, source, title, stats, ...}, "1913": …},
   "rows": [{"batch", "year", "street", "number", "owner", "old_number",
             "street_printed", "number_printed", "scan", "page", "page_url",
             "reads"}]}

Only rows whose street resolves to a modern Kraków street and whose number
exists there today are written. Approval is per batch (owner decision
2026-12-02): an agent writes "ai_draft_unverified"; only the owner sets
"verified" (after checking a random sample of 30 rows against the scans,
`python scripts/owner_lists.py sample 1884`). The status of an existing batch
is kept when the file is regenerated.

    python scripts/owner_lists.py build
    python scripts/owner_lists.py sample 1884 [--n 30] [--seed 5]
"""
import argparse
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from lib.address import StreetIndex, normalize  # noqa: E402
from sources.parse_old_numbers import ALIASES  # noqa: E402

OUT = ROOT / "data" / "research" / "owner_lists.json"
LIB = ROOT / "data" / "research" / "library.json"
HIST = ROOT / "data" / "research" / "street_history.json"

BOOKS = {
    "1884": {"source": "nowolecki-1884", "year": 1884, "page_offset": 1,
             "title": "A. Nowolecki, Nowy wykaz ulic, placów … i właścicieli domów miasta Krakowa (1884), "
                      "Spis właścicieli domów",
             # Renumbered after 1884 (CLAUDE.md, old_numbers.json): a match there
             # can point to another house today.
             "skip": lambda street, n: street == "Szeroka" or (
                 street == "Sławkowska" and n[:1].isdigit() and int(re.match(r"\d+", n).group()) % 2 == 1)},
    "1913": {"source": "ksiega-adresowa-1913", "year": 1913, "page_offset": None,
             "title": "Księga adresowa Królewskiego Stołecznego Miasta Krakowa i Podgórza 1913, "
                      "Rozdział IV: Spis właścicieli realności",
             "skip": lambda street, n: False},
}


def load_modern():
    streets = json.loads((ROOT / "data" / "streets.json").read_text(encoding="utf-8"))
    names = [s["name"] for s in streets if "(gmina" not in s["name"]]
    files = {s["name"]: s["file"] for s in streets}
    return StreetIndex(names), files


_nums = {}


def modern_numbers(files, street):
    if street not in _nums:
        p = ROOT / "data" / "streets" / f"{files[street]}.json"
        _nums[street] = set(json.loads(p.read_text(encoding="utf-8")).get("numbers", {})) if p.exists() else set()
    return _nums[street]


def history_aliases():
    """Former street names (street_history.json, approved) → modern street."""
    out = {}
    if HIST.exists():
        for h in json.loads(HIST.read_text(encoding="utf-8")):
            for n in h.get("names", []):
                k = clean_key(n["name"])
                if k and k != clean_key(h["street"]):
                    out.setdefault(k, set()).add(h["street"])
    return {k: v.pop() for k, v in out.items() if len(v) == 1}


def clean_key(s):
    s = re.sub(r",?\s*dzielnica\s+[IVXL]+\.?", "", s or "")
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"^(ulica|ul\.?|plac|pl\.|aleja|al\.)\s+", "", s.strip(), flags=re.I)
    s = normalize(re.sub(r"[.,]", " ", s))
    return re.sub(r"\s+", " ", s).strip()


def resolve(index, files, printed, hist):
    key = clean_key(printed)
    if not key:
        return None
    full = re.sub(r"\s+", " ", normalize(re.sub(r"[.,]", " ", printed))).strip()
    for table in (ALIASES, hist):
        for k in (key, full):
            a = table.get(k)
            if a and a in files:
                return a
    # "Plac Dominikański", "Rynek główny": try the printed name without the prefix strip too
    for cand in (key, normalize(printed)):
        name = index.resolve(cand)
        if name:
            return name
    return None


def numbers_of(raw):
    """'3 i 5' → ['3','5']; '11-13-15-17' → those four; '16, 18, 20 i 22' → four;
    '21.22' → ['21','22']; '19a' kept. Anything else → []."""
    raw = (raw or "").lower().replace("—", "-").replace("–", "-")
    parts = re.split(r"\s*(?:,|\bi\b|-|\.)\s*", raw)
    out = []
    for p in parts:
        p = p.strip()
        if re.fullmatch(r"\d{1,3}[a-e]?", p):
            out.append(p)
        elif p:
            return []
    return out


def library_source(sid):
    lib = json.loads(LIB.read_text(encoding="utf-8"))
    return next(s for s in lib["sources"] if s["id"] == sid)


def build():
    index, files = load_modern()
    hist = history_aliases()
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"batches": {}}
    batches, rows = {}, []
    for book, cfg in BOOKS.items():
        agreed = ROOT / "research" / "owners" / book / "agreed.json"
        if not agreed.exists():
            continue
        a = json.loads(agreed.read_text(encoding="utf-8"))
        src = library_source(cfg["source"])
        reads = {}
        for p in (ROOT / "research" / "owners" / book).glob("[AB]/s*.json"):
            j = json.loads(p.read_text(encoding="utf-8"))
            if j.get("page_printed"):
                reads[int(j["scan"])] = str(j["page_printed"])
        st = {"agreed_rows": len(a["rows"]), "houses": 0, "street_unresolved": 0,
              "number_not_today": 0, "skipped_renumbered": 0, "written": 0}
        street_carry = ""
        seen = set()
        for r in a["rows"]:
            for h in r.get("houses", []):
                st["houses"] += 1
                printed = h.get("street") or ""
                if book == "1913":
                    # rows at the top of a page continue the last heading
                    if printed:
                        street_carry = printed
                    printed = printed or street_carry
                street = resolve(index, files, printed, hist) if printed else None
                if not street:
                    st["street_unresolved"] += 1
                    continue
                for n in numbers_of(h.get("number")):
                    if cfg["skip"](street, n):
                        st["skipped_renumbered"] += 1
                        continue
                    if n not in modern_numbers(files, street):
                        st["number_not_today"] += 1
                        continue
                    k = (book, street, n, r["owner"])
                    if k in seen:
                        continue
                    seen.add(k)
                    scan = int(r["scan"])
                    rows.append({
                        "batch": book, "year": cfg["year"], "street": street, "number": n,
                        "owner": r["owner"], "old_number": h.get("old_number", ""),
                        "street_printed": printed, "number_printed": h.get("number", ""),
                        "scan": scan, "page": reads.get(scan, ""),
                        "page_url": src["page_url"].format(scan=scan, scan0=scan - 1),
                        "reads": r.get("reads", "A=B"),
                    })
                    st["written"] += 1
        if book == "1884":
            # The "Dodatek" (scans 166–170) lists owners omitted from the main list
            # and ownership changes made while the book was printed: where a house
            # is in the addendum, its main-list owner is outdated.
            add = {(x["street"], x["number"]) for x in rows if x["batch"] == book and x["scan"] >= 166}
            before = len(rows)
            rows = [x for x in rows if not (x["batch"] == book and x["scan"] < 166
                                            and (x["street"], x["number"]) in add)]
            st["superseded_by_addendum"] = before - len(rows)
            st["written"] -= st["superseded_by_addendum"]
        st["addresses"] = len({(x["street"], x["number"]) for x in rows if x["batch"] == book})
        prev = old.get("batches", {}).get(book, {})
        batches[book] = {
            "source": cfg["source"], "title": cfg["title"], "year": cfg["year"],
            "status": prev.get("status", "ai_draft_unverified"),
            **{k: prev[k] for k in ("approved_by", "approved_at", "sample") if k in prev},
            "double_read": a["stats"], "stats": st,
        }
        print(book, json.dumps(st, ensure_ascii=False))
    OUT.write_text(json.dumps({
        "about": ("House owners from old owner lists, read twice from the page images by independent "
                  "readers (OCR never trusted); only rows where both reads agree (or a third read settled "
                  "a disagreement) and whose street and number exist today. Numbers are those printed in "
                  "the book; streets renumbered later are skipped. Approval per batch by the owner."),
        "batches": batches, "rows": rows}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def sample(book, n, seed):
    d = json.loads(OUT.read_text(encoding="utf-8"))
    rows = [r for r in d["rows"] if r["batch"] == book]
    rnd = random.Random(seed)
    pick = rnd.sample(rows, min(n, len(rows)))
    pick.sort(key=lambda r: (r["scan"], r["street"], r["number"]))
    d["batches"][book]["sample"] = {"seed": seed, "n": len(pick),
                                    "rows": [{k: r[k] for k in ("street", "number", "owner", "old_number",
                                                                "street_printed", "number_printed", "scan",
                                                                "page", "page_url")} for r in pick]}
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for r in pick:
        print(f'{r["street"]} {r["number"]} | {r["owner"]} | {r["street_printed"]} {r["number_printed"]} '
              f'({r["old_number"]}) | skan {r["scan"]} | {r["page_url"]}')


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "sample"])
    ap.add_argument("book", nargs="?")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=5)
    a = ap.parse_args()
    build() if a.cmd == "build" else sample(a.book, a.n, a.seed)
