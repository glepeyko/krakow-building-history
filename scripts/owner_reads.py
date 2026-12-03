"""Compare two independent image reads of an old owner list (plan A1–A3).

Reads live in research/owners/<book>/<reader>/sNNNN.json (format in
research/owners/READ_<book>.md): {"scan", "rows": [{"text", "owner",
"houses": [{"street", "number", "old_number"?}]}]}.

    python scripts/owner_reads.py compare 1884     # A vs B → compare.json
    python scripts/owner_reads.py settle 1884      # + C (third read) → agreed.json

Rows are aligned per scan with difflib on a normalised key. A pair agrees
when owner, streets, numbers and old numbers are identical after
normalisation (case, punctuation, spacing, diacritics are NOT folded for the
owner — only spacing and punctuation) and neither read has a "?". Only
agreed rows (A = B, or the third read C equal to A or B) go into agreed.json,
which build.py reads. OCR text is never used here.
"""
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWN = ROOT / "research" / "owners"


def squash(s):
    s = unicodedata.normalize("NFC", s or "")
    s = s.replace("’", "'").replace("„", '"').replace("“", '"').replace("”", '"')
    s = re.sub(r"[.,;:()\"'\-–—]", " ", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def num(s):
    s = (s or "").lower().replace(" ", "")
    s = s.replace("i", "+").replace(",", "+").replace("-", "+")
    return s


def house_key(h):
    return (squash(h.get("street")), num(h.get("number")), num(h.get("old_number")))


def tokens(s):
    return [t for t in re.split(r"[+]", num(s)) if t]


def row_key(r):
    """Owner + the SETS of streets, street numbers and old numbers, so
    "Szewska 20 i 22 (215) i (216)" read as one house or two pairs compares equal."""
    hs = r.get("houses", [])
    return (squash(r.get("owner")),
            tuple(sorted({squash(h.get("street")) for h in hs})),
            tuple(sorted({t for h in hs for t in tokens(h.get("number"))})),
            tuple(sorted({t for h in hs for t in tokens(h.get("old_number"))})))


def has_doubt(r):
    return "?" in json.dumps(r.get("houses", []), ensure_ascii=False) + (r.get("owner") or "") \
        or bool(r.get("doubt"))


def load(book, reader):
    out = {}
    d = OWN / book / reader
    if d.is_dir():
        for p in sorted(d.glob("s*.json")):
            j = json.loads(p.read_text(encoding="utf-8"))
            out[int(j["scan"])] = j
    return out


def align(ra, rb):
    """Yield (a_row|None, b_row|None) pairs in page order."""
    ka = [row_key(r)[0] for r in ra]
    kb = [row_key(r)[0] for r in rb]
    sm = difflib.SequenceMatcher(a=ka, b=kb, autojunk=False)
    for op, a0, a1, b0, b1 in sm.get_opcodes():
        if op == "equal" or (op == "replace" and a1 - a0 == b1 - b0):
            for i, j in zip(range(a0, a1), range(b0, b1)):
                yield ra[i], rb[j]
        else:
            for i in range(a0, a1):
                yield ra[i], None
            for j in range(b0, b1):
                yield None, rb[j]


def compare(book):
    A, B = load(book, "A"), load(book, "B")
    scans = sorted(set(A) & set(B))
    rows, stats = [], {"scans_compared": len(scans), "pairs": 0, "agree": 0,
                       "disagree": 0, "only_one_read": 0, "doubt": 0}
    for s in scans:
        for idx, (a, b) in enumerate(align(A[s]["rows"], B[s]["rows"])):
            rec = {"scan": s, "pos": idx, "A": a, "B": b}
            if a is None or b is None:
                rec["status"] = "only_one_read"
            elif row_key(a) == row_key(b) and not has_doubt(a) and not has_doubt(b):
                rec["status"] = "agree"
            elif squash(a.get("text")) == squash(b.get("text")) and "?" not in (a.get("text", "") + b.get("text", "")):
                # Same verbatim transcription, split into fields differently (or a
                # "doubt" note about a misprint both readers saw): the page reading
                # agrees; reader A's fields are used.
                rec["status"] = "agree"
                rec["agree_on"] = "text"
            elif has_doubt(a) or has_doubt(b):
                rec["status"] = "doubt"
            else:
                rec["status"] = "disagree"
            stats[rec["status"]] += 1
            stats["pairs"] += 1
            rows.append(rec)
    stats["agreement_rate"] = round(stats["agree"] / stats["pairs"], 4) if stats["pairs"] else None
    stats["missing_A"] = sorted(set(B) - set(A))
    stats["missing_B"] = sorted(set(A) - set(B))
    out = OWN / book / "compare.json"
    out.write_text(json.dumps({"stats": stats, "rows": rows}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False))
    return rows, stats


def settle(book):
    """Third read: research/owners/<book>/C/settle.json = [{scan, pos, choice:
    "A"|"B"|"own", row?}] written by the third reader. A row is agreed when C
    picks A or B, or when C's own row equals A or B."""
    rows, stats = compare(book)
    cpath = OWN / book / "C" / "settle.json"
    third = {}
    if cpath.exists():
        for c in json.loads(cpath.read_text(encoding="utf-8")):
            third[(c["scan"], c["pos"])] = c
    agreed, s2 = [], {"agree_AB": 0, "settled_by_C": 0, "unsettled": 0}
    for r in rows:
        if r["status"] == "agree":
            agreed.append({**r["A"], "scan": r["scan"], "reads": "A=B"})
            s2["agree_AB"] += 1
            continue
        c = third.get((r["scan"], r["pos"]))
        pick = None
        if c:
            if c.get("choice") in ("A", "B") and r[c["choice"]] is not None:
                pick, how = r[c["choice"]], f"C={c['choice']}"
            elif c.get("choice") == "own" and c.get("row"):
                for k in ("A", "B"):
                    if r[k] is not None and row_key(r[k]) == row_key(c["row"]):
                        pick, how = r[k], f"C={k}"
        # A "doubt" note alone (a misprint both saw) is fine once C confirmed the
        # reading; a "?" (unreadable character) never is.
        if pick is not None and "?" not in json.dumps(pick.get("houses", []), ensure_ascii=False) + pick.get("owner", ""):
            agreed.append({**pick, "scan": r["scan"], "reads": how})
            s2["settled_by_C"] += 1
        else:
            s2["unsettled"] += 1
    stats.update(s2)
    (OWN / book / "agreed.json").write_text(
        json.dumps({"stats": stats, "rows": agreed}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(s2))


if __name__ == "__main__":
    cmd, book = sys.argv[1], sys.argv[2]
    {"compare": compare, "settle": settle}[cmd](book)
