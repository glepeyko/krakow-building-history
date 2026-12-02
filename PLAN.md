# Development plan — Historia Twojego Domu

Goal: a visitor types any Kraków address and finds **something interesting**
about that building — and, when we know nothing about the building itself,
about its street, its block, and what stands nearby.

## Progress

- **Iteration 1 — done (2026-11-19).** Phase 0 complete; Phase 1 partly
  (Wikidata + OSM; NID register, Wikipedia street articles and photos on the
  page still open); Phase 2 partly (all OSM addresses searchable, "nearby"
  places; street history and districts still open).
  Numbers: see `reports/coverage.md`.
- **Iteration 2 — done (2026-11-19).** Phase 1: NID register linked
  (1,113 entries). Phase 2: street stories for 550 streets (named after,
  former names, article link), a district for 95% of addresses, nearby
  places for ~95% of addresses (600 m fallback). Phase 3 started: pilot of
  27 AI-drafted, source-cited, verifier-checked descriptions (labelled,
  public). Merged 2026-11-20 (PR #1); the owner approved all 27 texts the
  same day (shown without the AI label). Szeroka 5 shows a link to no. 6
  instead of redirecting.
  Numbers: `reports/coverage.md`.
- **Source survey — done (2026-11-20):** `research/sources-books.md`, 27
  checked, freely readable historians' works (ranked), plus 18 unusable
  ones with reasons. Iteration 3 is built around it.

- **Iteration 3 — done, merged 2026-11-28 (PR #2).** Historians' library,
  old-number index (1,650 rows, 78.7% matched), former names for 121
  streets, batch 2 (98 texts) and batch 3 (88 texts), NID rows as entries,
  Wikidata↔GEZ gap pass, nearby de-duplication, split same-named streets.
  All texts and street histories approved by the owner.
- **Iteration 4 — done, merged 2026-12-02 (PR #3).** Katalog Zabytków
  parts 2–7 (churches, Judaica), batch 4 (46 texts), "who lived here" pilot
  from the 1913 address book (20 addresses, 90 names, checked on page
  images). All approved. Totals: 259 approved texts, 228 addresses with a
  historian-sourced text.

### Iteration 5 plan — owners for every old house, context for every district, going public

Where we stand (`reports/coverage.md`, 2026-12-02): 94% of addresses show
something, but mostly "nearby places". A real building description exists for
9.4% of addresses, a sourced history text for 0.3%, a street story for 25%,
"who lived here" for 20 addresses. The site is online at
https://krakow-building-history.glepeyko.workers.dev/ (Cloudflare Workers,
serving `main`). Iteration 5 goes for **breadth**: one true, sourced,
personal fact for thousands of houses, a story for every district, and
links people can share.

**A. Owners and residents at scale (biggest win)**
1. **"Właściciel w 1884 r."** from the Nowolecki index we already have
   (`old_numbers.json`): show owner + lc. number on the page for the ~1,100
   high-confidence rows that match today's address (medium rows only after
   an agent checks the page image; low rows never). No new research needed.
2. **"Właściciel w 1913 r." for every house in the 1913 owner list**
   ("Spis właścicieli realności", scans 351–399 of the 1913 address book,
   street by street, a few thousand houses). Pipeline: render each scan
   (`pdftoppm`), two independent agents read each page image into rows
   `{street_1913, number, owner}`, a script compares the two reads,
   disagreements go to a third read; map 1913 street names/numbers to
   today's via `old_numbers.json`, street_history.json and OSM. OCR text is
   never trusted alone (lesson from the pilot).
3. Extend the 20-address residents pilot to ~100 more houses on the main
   streets (Rynek, Floriańska, Grodzka, Sławkowska, św. Jana, Szewska), same
   double-check rule.
   Page: one short block "Dawni właściciele" with year, name, source page
   link; residents stay in their existing block.

**B. Context for every address outside the old town**
4. **District and former-village stories:** for the 18 dzielnice and the
   former villages/osiedla inside them (Bieżanów, Prokocim, Łagiewniki,
   Bronowice, Mogiła, Czyżyny, …): when it became part of Kraków, what it was
   before, 1–3 key facts. Sources: pl.wikipedia (own wording, linked),
   Wikidata, Klaś for Nowa Huta, city incorporation acts. Assigned to
   addresses by OSM boundaries (place=suburb/quarter/village polygons, already
   in the pbf). Goal: every Kraków address shows a district paragraph.
5. **More street stories:** match street names to people in Wikidata by
   name when OSM has no `name:etymology` tag (e.g. "Józefa Dietla" →
   Józef Dietl), with a type check (human, connection to Poland), and parse
   naming sentences from the cached pl.wikipedia street articles
   (`fetch_street_articles.py`). Goal: street stories from 25% to ≥50% of
   addresses.

**C. Research batch 5 (~80 texts, same research → verifier → editor → owner flow)**
6. Districts the batches have not reached: Podgórze (Rynek Podgórski,
   Kalwaryjska, Limanowskiego), Kleparz, Piasek and Nowy Świat (secession
   houses on Karmelicka, Krupnicza, Dietla), Kazimierz secular houses
   (Bałaban + Nowolecki), Stradom. Sources: library, Rocznik Krakowski house
   monographs, zabytek.pl, Wikipedia. Prefer houses where A gives an owner
   name to anchor the text.

**D. Going public (small, high value)**
7. A GitHub Action that runs the tests on every push and PR, so a broken
   build never reaches the live site (it serves `main`).
8. **Shareable links:** `?ul=Floriańska&nr=14` fills the form and shows the
   result; the address bar updates after each search (history.replaceState).
   No design change.
9. Mobile check of the long result pages (residents, owners, nearby) at
   375 px; fix only overflow/readability problems, keep the design.

**E. Data fixes**
10. The 8 ambiguous Wikidata↔GEZ links and the 19 GEZ/OSM district
    disagreements: check and record decisions in the override files.
11. ~620 GEZ records without coordinates: geocode from NID coordinates or
    Wikidata where the address matches.

**Approval (owner):** texts and street/district stories as before, one
checkbox each. Owner lists (A1–A2) are thousands of rows, too many to tick
one by one: proposed rule — they are shown only when two independent reads
agree, and the owner approves per batch after checking a random sample of
30 rows against the scans (decision 1 below).

**Where it runs:** cloud session, environment `krakow-building-history`
(all needed hosts are allowed since 2026-11-26), branch `iteration-5`, one
PR into main. Re-run fetchers 1–5 before the full rebuild.

**Done means:** coverage before/after with new rows (addresses with a 1884
owner, with a 1913 owner, with a district story), street-story share, the
double-read agreement rate for A2, review docs (texts + owner-list samples),
10 spot-check addresses including 3 outside Stare Miasto (on the live site
after the owner merges), CLAUDE.md updated.

**Decisions needed from the owner before it starts:**
1. OK to show owner lists after a double read + your sample check per batch
   (instead of ticking every row)?
2. OK to add shareable links (`?ul=…&nr=…`)? No visual change.

### Next ideas (later)
Katalog cz. 8/11/12 are not online; address books 1906–1934 for more
years ("who lived here" over time); a "zgłoś błąd / dodaj informację" form
(Phase 4); static per-building pages for search engines (Phase 5).

### Iteration 3 plan — a historical source library + research batch 2

Goal: move from "a few famous houses" to systematic, sourced histories,
starting with the parts of Kraków the free sources cover best (Stare Miasto,
Kazimierz, Stradom, Kleparz, Podgórze), and give outer districts real content
(Nowa Huta).

**A. Source library (foundation, do first)**
1. `scripts/sources/fetch_library.py`: download the texts named in
   `research/sources-books.md` into git-ignored `source-data/raw/library/`,
   with one record per source in a committed manifest `data/research/library.json`
   (author, title, year, licence, citation URL pattern, local file).
   Fetch routes: Polona search + OCR text API, Internet Archive
   `_djvu.txt`, direct PDFs (IS PAN Katalog, akademicka.pl, ruj.uj.edu.pl,
   MTG address books) → `pdftotext -enc UTF-8 -layout`, one text file per page
   so every claim can cite a page (`…pdf#page=N`, Polona/IA page link).
   First batch: Katalog Zabytków t. IV (Rynek, Sławkowska, św. Jana,
   Kazimierz parts), Nowolecki 1878/1880/1884, Chmiel (Floriańska, św. Jana,
   Sławkowska), Tomkowicz "Ulice i place" (1926), Bałaban t. 1–2,
   Klaś "Nowa Huta" (2018).
2. **Old-number ↔ modern-address index** from Nowolecki's lists:
   `data/research/old_numbers.json` → `{street, number, old_number (lc.),
   owner, year, source page}`. Parsed by script, low-confidence rows
   checked by an agent against the page image. This is the key that lets
   agents find a house in Chmiel, the Katalog, Rocznik and address books.
3. `scripts/lib/library.py`: search the cached texts for an address (modern
   number, old number, house name, owner) → candidate pages with citation
   URLs. Unit-tested on 5 known houses.

**B. Street stories from historians**
4. Former names and naming dates from Tomkowicz (1926) and the
   "Ulica X w Krakowie" articles, facts only, own wording, cited by page.
5. Split same-named streets inside and outside Kraków (e.g. "Krakowska")
   into separate street files.

**C. Research batch 2 (AI, same research → verifier → owner flow)**
6. ~100 buildings, chosen by how much the library has on them: the 13
   houses batch 1 could not source (Floriańska 19, 23, 31, 32, 47, 53;
   Grodzka 4, 8, 13, 14, 60a; Józefa 40; Szeroka 34), the rest of Rynek
   Główny, Sławkowska, św. Jana, Kazimierz (Bałaban), and ~15 Nowa Huta
   buildings (Klaś). Agents get the matching library pages, write 2–5
   sentences in their own words, cite page-level URLs. The verifier re-opens
   each cited page. Owner approval via a checkbox doc, as for batch 1.
7. Optional, per house: "who lived here" lines from the address books
   (1906–1934), only when the name is confirmed on the page image (the
   OCR is noisy).

**D. Data fixes carried over**
8. Wikidata ↔ GEZ gap (famous houses with an article but no link): match by
   article title / NID id.
9. 166 NID rows whose address has no entry → new entries
   (`source: "Rejestr zabytków NID"`).
10. Deduplicate "nearby" across GEZ / Wikidata / OSM.

**Licences (from the survey):** public-domain works (authors died before
1956, address books, Nowolecki) may be quoted briefly; the IS PAN Katalog and
CC BY-NC-ND journals: facts restated in our own words, always cited. Never
store copyrighted full texts in the repo — only in `source-data/raw/`.

**Blocked sources:** sztetl.org.pl (403), Google Books, HathiTrust, RCIN and
the federated library search (FBC) block scripts; encyklopedia.krakow.pl no
longer exists. Do not plan on them.

**Where it runs:** the library download (several GB of PDFs at most, mostly
tens of MB) and research batch run best in a cloud session, like iteration 2.
Check first that the cloud environment allows polona.pl, archive.org,
repozytorium.ispan.pl / the IS PAN host, journals.akademicka.pl,
ruj.uj.edu.pl and the MTG host.

**Done means:** coverage report before/after (new row: addresses with a
historian-sourced text), the old-number index size and match rate, a checkbox
review doc for the new texts, 10 spot-check addresses, CLAUDE.md updated.

## Where we started (Nov 2026)

- 6,364 records from the Gminna Ewidencja Zabytków (GEZ). Per record we only
  have: type/name (~23 chars), dating, architect (44% of records), register
  number (19%), district. No descriptions, coordinates, photos or sources
  beyond GEZ.
- GEZ covers only heritage-listed buildings, a small share of Kraków's
  addresses. Everything else returns "not found".
- Static site, no git repo, no tests, no deployment yet.

The two problems are **depth** (thin records) and **coverage** (most addresses
missing). The plan attacks both, cheapest and most reliable sources first,
AI-written content last and always labelled.

## Guiding rules

1. **Every fact carries its source.** Records move from flat fields to
   "facts with citations" (source name + URL). That is what makes the site
   trustworthy and makes AI drafts reviewable.
2. **Structured open data before AI.** Wikidata, OpenStreetMap, the national
   heritage register and Wikipedia are free, attributable and mostly correct.
   AI research fills gaps afterwards.
3. **Never show "nothing".** If the building has no entry, show street
   history, the district, and notable buildings within ~150 m.
4. **Licences respected.** Wikidata = CC0; OSM = ODbL (attribution);
   Wikipedia text = CC BY-SA (we write our own summaries and link, rather
   than copying text); Commons photos = per-file licence, shown with credit.
5. **Static as long as possible.** Data split into per-street files so the
   site stays fast on GitHub Pages; a backend only when we need writes
   (reports, research queue).

## Phases

### Phase 0 — Foundation (iteration 1, small)
- `git init`, `.gitignore`, first commit; optional GitHub repo + Pages deploy.
- Restructure the pipeline: `scripts/sources/*` (one fetcher per source,
  raw downloads cached in `source-data/raw/`), `scripts/build.py` (merge →
  site JSON). Re-runnable end to end.
- Canonical **address key** (normalized street + number, handling `ul.`/`al.`,
  diacritics, "12a" vs "12 A", ranges "5-7", corner buildings with two
  addresses). Every source gets matched through this one function.
- Small test suite for the address normalizer and the build output.
- A **coverage report** (`reports/coverage.md`): how many addresses have
  which kinds of facts. This is the scoreboard for every later iteration.

### Phase 1 — Enrich the 6,364 known buildings (iterations 1–2)
Sources, matched by address and/or coordinates:
- **Wikidata (SPARQL):** every item located in Kraków with a street address
  or coordinates → coordinates, architect, construction date, style,
  heritage designation, Wikipedia article link, Commons image/category.
- **Polish Wikipedia:** articles for buildings and the
  "Ulica X w Krakowie" articles, many of which list buildings with notes.
  We store a link plus a short summary we write ourselves.
- **National heritage register (NID, rejestr zabytków)** open data:
  official names, register dates, coordinates, sometimes descriptions.
- **Wikimedia Commons:** one representative photo per building, with credit.
- **OSM:** coordinates and `wikidata`/`heritage` tags for matching.

Site changes: show sources and links per fact, a photo when available, a
"Na mapie" link. (Design check with you before adding photos/map — the brief
says text-focused.)

### Phase 2 — Cover every address (iteration 3)
- Import **all address points in Kraków from OpenStreetMap** (tens of
  thousands; exact count measured in iteration 1) with whatever OSM knows:
  building type, levels, `start_date`, architect, name.
- For every address, compute:
  - **nearby notable places** (heritage buildings, plaques, monuments within
    ~150 m) — so a 1970s block still gets "you live 80 m from the 1912 villa
    by X";
  - **street story:** patron of the street name, when it was named, former
    names (German occupation, PRL renamings) — Wikipedia street articles,
    Wikidata `named after`, city resolutions;
  - **district/osiedle context:** when the area was incorporated into
    Kraków, what it was before.
- Search then never dead-ends; "not found" becomes "Nie mamy jeszcze
  opisu tego budynku — oto co wiemy o okolicy".
- Data split into per-street JSON shards loaded on demand.

### Phase 3 — Deep research with AI, labelled (iterations 4+, ongoing)
Run inside our work sessions (no API costs on the site itself):
- **Research agents** take a batch of addresses (priority: Stare Miasto,
  Kazimierz, Podgórze, Kleparz, Piasek, then by search demand), search the
  web/digital libraries, and write a 2–5 sentence Polish entry: who built it,
  who lived there, events, curiosities — **every sentence tied to a source
  URL**.
- A separate **verifier agent** re-checks each claim against the cited
  source and drops anything unsupported.
- Entries get `status: "ai_draft_unverified"` and a visible label. You (or a
  later reviewer) can promote them to `verified`.
- Useful sources: Wikipedia, Encyklopedia Krakowa, Muzeum Krakowa,
  Małopolska Biblioteka Cyfrowa / Polona (old address books, newspapers),
  Wirtualny Sztetl (Jewish Kraków), lists of memorial plaques, Kraków
  heritage office publications.
- Realistic pace: roughly 50–150 well-sourced entries per session, so we
  prioritize instead of trying to cover everything.

### Phase 4 — Feedback loop (when you want the site public)
- "Zgłoś błąd / dodaj informację" per building, tied to its id — via a free
  form service (Formspree / Google Form) first, Supabase later.
- Log **searched-but-empty addresses** (needs a tiny backend or a form
  endpoint) → this becomes the research queue for Phase 3.
- Optional "zaproponuj badanie tego adresu" button feeding the same queue.

### Phase 5 — Nice-to-haves (later)
- Historical maps overlay (Kraków MSIP archival maps), "then and now".
- Permalinks per building (`?ul=Floriańska&nr=14`) for sharing.
- SEO: static per-building pages so Google finds "historia kamienicy
  Floriańska 14".
- Thematic walks generated from the data (e.g. "Secesja na Piasku").

## How we work with sub-agents

| Agent | Job | Runs |
|---|---|---|
| Source fetchers (1 per source) | Download + parse Wikidata / OSM / NID / Wikipedia | in parallel, Phase 1–2 |
| Matcher | Link source records to addresses, report ambiguous matches | after fetchers |
| Frontend | Page changes, keeps design and Polish copy | parallel with data work |
| Researchers (N in parallel) | Write sourced entries for address batches | Phase 3 |
| Verifier | Check every AI claim against its citation | after each research batch |
| Reviewer | Code review + coverage report before I hand an iteration to you | end of each iteration |

## Iteration rhythm
Each iteration ends with: a git commit, an updated `reports/coverage.md`
(before/after numbers), 10 sample addresses for you to spot-check, an
updated `CLAUDE.md`, and a short list of decisions I need from you.

## Decisions I need from you
1. OK to `git init` and, later, create a GitHub repo + Pages deploy?
2. OK to add photos and a small map link (a change to the text-only design)?
3. Are AI-drafted entries acceptable on the public site if clearly labelled,
   or should they stay hidden until you approve them?
4. A real contact e-mail for the form (replaces `CONTACT_EMAIL`).
