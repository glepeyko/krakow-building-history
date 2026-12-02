# Research brief — batch 4 (iteration 4), "Historia Twojego Domu"

You write short, sourced Polish histories of Kraków buildings for a public
heritage website. Repo: /home/user/krakow-building-history (read-only for you,
except your own output file). Work from the **local historians' library**:
public-domain books cached page by page (Polona / DBC OCR).

## Tools
- `cd /home/user/krakow-building-history`
- Candidate pages for an address:
  `python3 scripts/library_search.py "Floriańska" 19`
  (prints the old lc. number + 1884 owner if known, then pages with score,
  reason, a ready **citation title** and a **page-level URL**).
  Add `--text` to print the page texts.
- One page with its citation: `python3 scripts/library_search.py --page chmiel-florianska-1 82`
- House name / owner search: `python3 scripts/library_search.py --name "Pod Jaszczurką"`
- Score 10/9 hits = the house's own chapter in Adam Chmiel's *Domy krakowskie*
  (heading "L. or. 19, sp. 352 …"; L. or. = today's street number,
  sp. = old conscription number). Read the WHOLE chapter (all its scans).
  Score 6 = Nowolecki's 1884 owner list (owner in 1884 + old number).
  Score 3 = a mention somewhere else (Nowolecki 1880 has short house notes,
  Tomkowicz 1926 on streets, Bałaban on Kazimierz, Grabowski 1900).
- Optional second source: the building's pl.wikipedia article, if the target
  lists one. Fetch with curl, raw wikitext, and **sleep 5 s before each
  Wikipedia request** (other agents share the rate limit; on HTTP 429 wait
  60 s and retry once):
  `curl -s -A "Mozilla/5.0 (research)" "https://pl.wikipedia.org/w/index.php?title=<Title>&action=raw"`
  Cite the normal article URL (https://pl.wikipedia.org/wiki/<Title>).
  zabytek.pl pages are also allowed (curl). Other hosts are mostly blocked.
  Prefer the library: the goal of this batch is *historian-sourced* texts.

## What to write, per building
- 2–5 Polish sentences, **in your own words** (never copy sentences from
  Wikipedia; from the PD books, no quotes longer than a few words).
- Content: who built/owned it and when, notable residents or businesses,
  rebuilds, name origin, events — concrete, dated facts. Pick the most
  interesting 3–5 facts, not a list of every owner.
- **Every sentence ends with citation markers** like `[1]` or `[1,2]`, placed
  after the full stop and separated by one space:
  `W 1542 r. kamienica należała do … . [1] Później … . [1,2]`
  Markers are 1-based indexes into `sources`; every source must be cited.
- Each source = `{"title": ..., "url": ...}`. For library pages use the
  citation title and URL that library_search prints, **one source per page**
  you actually rely on (cite the specific page where the fact stands, not just
  the first page of the chapter). URLs must start with https://.
- Chmiel wrote in 1917–1935: his "obecnie/dziś" means then. Write
  "w 1917 r. …" / "w czasach Chmiela", never present tense for his "today".
- OCR is noisy: if a name, digit or date is unclear on the page, leave that
  fact out. Do not guess, do not infer, do not add knowledge from memory.
  Only state what the cited page says.
- Old conscription numbers can be mentioned ("dawniej nr 352").
- Text must be about THIS building (check the street number heading; Chmiel
  numbers are today's numbers; for Kazimierz, Szeroka numbering changed since
  1884 — use the old number to confirm, and say nothing if unsure).
- If the library has nothing usable and there is no Wikipedia article, skip
  the building and say why in `skipped`.

## Output
Write ONE JSON file (path given in your task), UTF-8, a list of objects:
```json
{"entry_id": 1378, "address": "Floriańska 19",
 "text": "… [1] … [1,2]",
 "sources": [{"title": "Adam Chmiel, Domy krakowskie: ulica Floryańska, cz. 1 (…) (1917), s. 71", "url": "https://polona.pl/item-view/…?page=83"}],
 "wikipedia": "https://pl.wikipedia.org/wiki/… or null",
 "notes": "anything the verifier should know (OCR doubts, numbering)"}
```
and for skipped buildings `{"entry_id": …, "address": …, "skipped": "reason"}`.
Keep entry_id exactly as given (number or string). Validate your file with
`python3 -c "import json;json.load(open('<path>'))"` before you finish.
Reply with a 3-line summary (written / skipped / problems). Do not edit any
other file. Do not commit.

## Batch 3 additions
- New library sources: **kzs-iv-10** — Instytut Sztuki PAN, *Katalog Zabytków
  Sztuki w Polsce*, t. IV cz. 10 (Rynek Główny), house entries headed
  "NR 12, kamienica …" (library_search finds them, score 10). **Copyrighted
  (© IS PAN, open access): restate facts in your own words only; do not
  quote at all, not even a phrase.** Cite one source per PDF page; the URL is
  `…kzs-t04-z08.pdf#page=N` and the title says "skan N" (PDF page number).
  **klas-nowa-huta-2018** — Klaś (red.), *Nowa Huta: architektoniczny portret
  miasta…* (2018), CC BY-NC-ND 3.0: facts only, own words, no quotes.
- The Katalog entry is long and dense (owners, building phases, interiors,
  sources): pick the 3–5 most telling, dated facts — origin, main rebuilds,
  one notable owner or resident, a surviving feature.
- Write `"researched_at": "2026-11-26"` is added later; keep the same output schema.
- Old Polish (Chmiel 1917–1935) and the Katalog's abbreviations ("zw." = zwana,
  "wł." = właściciel, "pd." = południowy): expand them in your text.

## Batch 4 additions
- New Katalog volumes (all © IS PAN: facts in your own words, NO quotes; URL
  `…pdf#page=N`, title "skan N"): **kzs-iv-2, kzs-iv-3** (Śródmieście churches
  and monasteries), **kzs-iv-4, kzs-iv-5** (Kazimierz and Stradom churches and
  monasteries), **kzs-iv-6** (Kazimierz and Stradom Judaica: synagogues,
  community buildings, houses), **kzs-iv-7** (Zwierzyniec). These volumes are
  arranged by object name, not by street number: search with
  `python3 scripts/library_search.py --name "kościół św. Marcina"` (try short
  distinctive words: "Marcina", "Bożogrobców", "Remu", "Kupa", "Mizrachi") and
  read the object's entry from its heading through to the next object.
- Bałaban (balaban-1, balaban-2; PD) remains the best historical source for
  synagogues and Jewish houses; Nowolecki 1880/1884 for owners; Wikipedia as an
  extra source.
- A church or monastery entry is very long (architecture, furnishings, every
  altar): pick 3–5 facts about the building's history — foundation, main
  rebuilds with dates and architects, a notable event or person, the most
  important surviving feature. Ignore furnishings inventories.
- Some targets are a building INSIDE a larger complex (a presbytery, a school,
  a hospital wing): write about that building, and say how it relates to the
  complex only if the page says so.
- researched_at will be set to 2026-11-28 at merge time.
