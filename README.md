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
- `results/attributions/` — one JSON per sentence (the contract file)
- `results/report/` — final plots and markdown summary

## Status

Work in progress.
