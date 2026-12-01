# Explanation Unit Agreement

Small replication study, scoped from a PhD project proposal to the
Human-Centered Data Science group (Univ. of Göttingen): does aggregating
subword attribution scores into words or syntactic spans change how much
three attribution methods (gradient saliency, Integrated Gradients,
perturbation) agree with each other, for a masked-token-prediction task?

This is RQ1 of the full proposal, scoped down to something buildable in a
few weeks, in English and German.

See `INTERFACES.md` for the exact file/data contract between the two halves
of this project (model + attribution extraction vs. aggregation + analysis).

## Structure

- `data/sentences/` — input sentences per language
- `src/attribution.py`, `src/run_pipeline.py` — loads the model, computes
  subword-level attribution scores
- `src/aggregate.py`, `src/agreement.py`, `src/report.py` — aggregates to
  word/span level, computes method agreement, produces the report
- `src/export_frontend_data.py` — precomputes aggregated per-sentence data
  for the frontend (span aggregation needs spaCy, so this runs ahead of time,
  not in the browser)
- `results/attributions/` — one JSON per sentence (the contract file)
- `results/report/` — final plots and markdown summary
- `app.py` — local Streamlit viewer (quick, no build step)
- `frontend/` — the primary viewer: a React + Vite + Tailwind single-page app
  reading the precomputed JSON in `frontend/public/data/`

## Running the frontend

```
cd frontend
npm install
npm run dev
```

Regenerate `frontend/public/data/` after a pipeline re-run with:
`python src/export_frontend_data.py` (plus copying `results/report/agreement.json`
into `frontend/public/data/agreement.json`).

## Result so far

Method agreement (gradient saliency vs. Integrated Gradients vs. perturbation)
increases from subword to word to syntactic-span level, in both English and
German, with bootstrap confidence intervals supporting the increase at almost
every step — consistent with Kamp, Beinborn & Fokkens (2024).

## Status

Work in progress — this replicates RQ1 of the full proposal at small scale.
