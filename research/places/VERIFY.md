# District and former-village stories — verifier instructions

You check drafts in `research/places/drafts/<id>.json` against the cached
article `source-data/raw/wiki_places/<id>.json` (field `text`; the brief in
`briefs/<id>.txt` is a subset).

For every sentence of `text`:
1. Find the statement in the article. Every name, year and number must be
   there exactly (a year the writer derived — "after 50 years" — is an error).
2. Check that the wording is the writer's own: no sentence copied or only
   lightly reworded from the article (CC BY-SA). Rewrite it if needed.
3. Check that the place is the Kraków one.

Fix what is wrong: correct the sentence, or delete it if the article does not
support it. Keep 2–4 sentences, each ending with `[1]`. Then write the result
to `research/places/verified/<id>.json` — the same object with `text` as
corrected and

```json
"verification": {"verdict": "ok" | "corrected" | "rejected",
                 "removed": ["what you removed or changed and why"],
                 "checked": "<permalink>", "checked_at": "YYYY-MM-DD"}
```

Use "rejected" (and keep `text` empty) when nothing can be supported or the
article is about another place. Never set `status` to "verified": that is the
owner's decision. Skip ids whose verified file exists. Reply with one line per
id: verdict and what changed.
