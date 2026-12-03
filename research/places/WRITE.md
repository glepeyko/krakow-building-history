# District and former-village stories — writer instructions (iteration 5, B4)

Places: `data/research/places.json` (18 dzielnice + former villages/quarters).
Source text per place (pl.wikipedia, cached, CC BY-SA — never copy it):
`source-data/raw/wiki_places/<id>.json` → `{title, url, revid, permalink, text}`.
A shorter brief (lead + history sections) is in
`source-data/raw/wiki_places/briefs/<id>.txt`; open the full text only when the
brief lacks a fact you need.

For each assigned place write ONE short Polish paragraph, 2–4 sentences,
in your own words (no sentence copied or closely paraphrased from Wikipedia):
1. what the place was before it became part of Kraków (village, town,
   suburb, royal/church/noble estate…), with its earliest mention if given;
2. when (year) it was incorporated into Kraków — if the article says;
3. one or two key facts a resident would find interesting (an event, a
   building, an industry, who owned it, what it is today).
For a **dzielnica**, describe the district as a whole (which former villages
or quarters it unites, when the district in its current form was created
(1990/1991), one or two facts). Do not repeat what the village paragraphs for
the same district will say in detail.

Rules:
- Only facts that are stated in the cached article. No inference, no
  "probably", no dates you computed yourself. If the article does not give the
  incorporation year, leave that point out.
- If the cached article is NOT about the Kraków place (a same-named village
  elsewhere), write nothing for it and report it.
- Every sentence ends with `[1]` (the article). Source 1 is the article at the
  cached revision:
  `{"title": "Wikipedia: <title> (wersja <revid>)", "url": "<permalink>"}`.
- Neutral tone, no superlatives that the article does not support, no
  "warto odwiedzić".

Write `research/places/drafts/<id>.json`:

```json
{"id": "miejsce-biezanow", "name": "Bieżanów", "kind": "dawna_wies", "district": 12,
 "text": "Bieżanów był wsią … [1] … w 1951 r. [1]",
 "sources": [{"title": "Wikipedia: Bieżanów (wersja 80938618)",
              "url": "https://pl.wikipedia.org/w/index.php?title=Bie%C5%BCan%C3%B3w&oldid=80938618"}],
 "wikipedia": "https://pl.wikipedia.org/wiki/Bie%C5%BCan%C3%B3w",
 "facts": ["each fact you used, with the article sentence it rests on (short quote, for the verifier)"],
 "status": "ai_draft_unverified", "researched_at": "YYYY-MM-DD"}
```

Use the Write tool, one file per place, as soon as it is done. Skip places
whose draft file exists. Reply with one line per place: id, sentences, or the
reason it was skipped.
