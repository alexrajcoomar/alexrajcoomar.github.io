# Inherit this site

The pages are replaceable. The substrate is not.

`substrate/` is the presentation-independent record of Alex Rajcoomar's
investigations: works, claims, evidence, datasets, models, sources,
revisions, and the relations among them. A later model may delete
`site.css`, `site.js`, `atlas.js`, and `build/build_site.py` and rebuild
the experience from this directory alone. What it must not do is invent a
figure, silently repair a disagreement, or drop the history of a conclusion
that changed.

The current generator already reads the substrate for one page.
`build/substrate_page.py` compiles the records and writes `substrate.html`.
The rest of the site still reads `content/pieces.json`. That split is
deliberate. The substrate is the layer the other pages can move onto. It
is not a second copy of the prose.

## What is in it

Records are JSON arrays in `substrate/records/`. Each record has an `id`,
a `type`, and a `provenance`:

| Provenance | Meaning |
|---|---|
| `own` | Alex's published work. Implementation is marked `directed`: he directs AI tools and checks what ships. The record does not claim he typed the script. |
| `collaborative` | Team work. Say which part is his. |
| `synthetic` | A fictional demonstration. Mark it once, in the record and on any page that shows it. |
| `cited` | Taken from a filing, a paper, a statute, or a page that quotes one. |
| `uncertain` | Not established from the repository. There is a matching item in `substrate/records/questions.json`. |

Dates carry a precision (`day`, `month`, `year`, `unknown`). Do not
upgrade an unknown day to the first of the month.

`substrate/schema/record.schema.json` is JSON Schema draft 2020-12.
`substrate/context.jsonld` is a JSON-LD context. The compiled graph at
`substrate/compiled/graph.json` embeds that context. The source of truth
is the records, not the compiled files. The compiled files are regenerated
and then checked.

## How to verify

From the repository root:

```
python3 substrate/verify.py
```

Exit 0 means every model-bound claim matches a fresh run, every recorded
challenge holds at its recorded assumption, every excerpt is still in the
file it cites, the published M-score file matches the recomputation, and
`content/valuation-output.json` matches a fresh run of `build/valuation.py`.
A challenge run is not allowed to overwrite that file.

The site build calls the same check. It is check 43.

The three models:

| Model | What it calls | What a challenge may change |
|---|---|---|
| `substrate.models.mscore_model` | `mscore.mscore` on years built from `inputs-as-filed.csv` | the cut-off; the depletion switch |
| `substrate.models.valuation_model` | `build/valuation.py` | equity risk premium, beta, Class 13 life, expansion terminal growth |
| `substrate.models.heartbeat_model` | the identity `years = (bpm × years) / heart rate`, the one `heartbeat-budget.html` plots as `5600 / hr` | the budget and the heart rates transcribed from that page |

The heartbeat model does not execute the page's JavaScript. The check
holds its rounded results to the numbers the page prints, and holds the
transcribed sentences to the page text. The Beneish coefficients are not
restated. The Dollarama anchors are not restated.

## The challenge protocol

A challenge is a record. It names a model, one parameter that model
declares, the recorded baseline, and a grid. `substrate/engine.py` reruns
the entrypoint at each grid point and re-evaluates every claim whose
`evaluation` is `model` and whose `model` is that one. A claim whose
`evaluation` is `derived` is re-evaluated when it depends on one of those
claims. A `cited` claim is not recomputed: the measurement stays while the
prediction moves.

A claim holds when `holds_when` is true of the model's output. The
operators are `eq`, `ne`, `lt`, `gt`, `lte`, `gte`. Numeric equality uses
the claim's tolerance, or half a millionth if it names none.

The page embeds the sweep. It does not contain a second copy of the
formula. Adding a challenge is adding a record. It is not a new page.

## How to add a project

1. Add a work to `substrate/records/works.json` with the next `sequence`,
   the month the piece states, provenance, and `personal_contribution`.
   If you do not know what Alex did himself, write `uncertain` and add a
   question.
2. If the project computes, add a model record whose `entrypoint` is a
   function `run(overrides=None, lattice_on=True)` returning a flat dict.
   Point `script` at the existing program. Do not reimplement it when the
   program can be called.
3. Add one claim per number a reader might repeat. `holds_when.path` is a
   key of that dict. Cite the file the number was published in.
4. Add the dataset, the source, and an evidence excerpt copied from the
   file. The check fails if the excerpt is no longer there.
5. If a conclusion replaced an earlier one, add a revision. Keep the
   superseded statement. Unknown dates stay unknown.
6. Add relations, or rely on the structural links the compiler already
   emits: a claim's `work` and `model`, an evidence record's `supports`,
   a revision's `claim`, a question's `work`, a challenge's `model`.
7. Run `python3 substrate/verify.py --write`, then
   `python3 build/substrate_page.py`, then `python3 build/build_site.py`
   twice. The second run must print `rewrote: nothing`.

## What must never be lost

- The distinction between Alex's own work, collaborative work, synthetic
  demonstrations, and citations.
- The script and the dataset that produce a number, and the file that
  published it.
- A superseded conclusion, including the beta that was asserted at 0.75
  and then regressed.
- A miss that is the archive's, not the model's. Livent and Philip
  Services are not scored, and the piece says that limit is the
  researcher's.
- A measurement that does not come from the model. SIGNIFY's trial result
  is cited. It is not an output of the beat-budget identity.
- The questions in `substrate/records/questions.json`. Closing one is
  Alex's edit, with the evidence named.
- Provenance on every new record. A record without it does not verify.

## What this pass did not do

The filings, the SIGNIFY paper, and the Beneish original were not
re-opened. Recomputation checks the repository against itself. Where that
is not enough, the record says `uncertain`.
