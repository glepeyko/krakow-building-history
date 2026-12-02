# Pilot: "Who lived here in 1913" (Księga adresowa Krakowa 1913)

Goal: for ~20 Kraków addresses, list residents and businesses recorded at that
address in the 1913 Kraków address book — ONLY names that you have confirmed
by looking at the scanned page image. The OCR text is very noisy.

Repo: /home/user/krakow-building-history (read-only for you).
- OCR text per scan: source-data/raw/library/ksiega-adresowa-1913/p0001.txt …
  (scan N = PDF page N).
- PDF (for images): /tmp/claude-0/-home-user-krakow-building-history/ab9c0e4b-661b-5eff-b788-ffaf18f39a01/scratchpad/residents/pdf/ksiega1913.pdf
- Render a page or a crop for viewing: 
  `pdftoppm -f N -l N -r 220 -png <pdf> <outprefix>` then crop with python
  (PIL if available, else use pdftoppm -x X -y Y -W W -H H at -r 220) to the
  column where the line stands, and LOOK at the image with your Read tool.
  Keep images in /tmp/claude-0/-home-user-krakow-building-history/ab9c0e4b-661b-5eff-b788-ffaf18f39a01/scratchpad/residents/img/.
- Citation: title "Księga adresowa Królewskiego Stołecznego Miasta Krakowa i
  Podgórza 1913, s. P (skan N)" (P = printed page number at the top of the
  image), url
  "https://www.mtg-malopolska.org.pl/images/skany/ksiegaadresowa1913djvu/ksiegaadresowa1913.pdf#page=N".

Addresses (1913 spellings in brackets): /tmp/claude-0/-home-user-krakow-building-history/ab9c0e4b-661b-5eff-b788-ffaf18f39a01/scratchpad/residents/targets.json

## Method
1. Find candidate lines: grep the OCR for the street + number in its 1913
   spelling and OCR variants (e.g. "Floryańska 19", "Floryanska 19",
   "Floryańska l9"; "Rynek gł. 12", "Rynek gl. 12"; "św. Jana 12"; "Sławkowska 6";
   "Grodzka 13"; "Szeroka 34"; "Józefa 40"). The book's main part lists people
   alphabetically with their address at the end of the entry; a later part may
   list houses and owners by street — use it if you find it.
2. For EVERY candidate, render that page, crop the entry and read it on the
   image. Keep a name only if the image clearly shows surname, first name and
   the same street AND number. Record the occupation as printed (expand
   abbreviations only when certain: "wł. realn." = właściciel realności,
   "kupiec", "lekarz", "adwokat" …). Watch for "—" continuation lines: they
   repeat the surname of the entry above (e.g. "— Wilhelm" under "Haber
   Abraham" = Haber Wilhelm).
3. Businesses/adverts at the address count too (e.g. a restaurant advert),
   as {"name": "...", "occupation": "reklama: restauracja"}.
4. Up to 12 entries per address, prefer house owners, then businesses, then
   residents. Never guess a letter; if any letter of a name is unclear, skip
   the entry.

## Output
/tmp/claude-0/-home-user-krakow-building-history/ab9c0e4b-661b-5eff-b788-ffaf18f39a01/scratchpad/residents/residents_1913.json —
a list: {"street": "<modern name as in targets>", "number": "19",
 "entries": [{"name": "Hajto Władysław", "occupation": "właściciel restauracji", "scan": 130, "page": 98}],
 "sources": [{"title": "...", "url": "...#page=130"}],   (one per scan used)
 "checked_on_image": true, "notes": "what was skipped and why"}
Each entry's scan must have a matching source. Validate JSON. Reply in ≤6
lines: addresses done, entries confirmed, entries rejected for unclear
image, problems. Do not edit repo files; do not commit.
