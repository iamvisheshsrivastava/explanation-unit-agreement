# Explanation Unit Agreement

Small replication study, scoped from a PhD project proposal to the
Human-Centered Data Science group (Univ. of Göttingen): does aggregating
subword attribution scores into words or syntactic spans change how much
three attribution methods (gradient saliency, Integrated Gradients,
perturbation) agree with each other, for a masked-token-prediction task?

This is RQ1 of the full proposal, scoped down to something buildable in a
few weeks, in English and German.

**[Live demo →](https://explanation-unit-agreement.vercel.app)** — an overview
chart and a sentence-by-sentence explorer over the precomputed study data. A
"type your own sentence" live-inference mode exists ([Hugging Face Space](https://huggingface.co/spaces/iamvisheshsrivastava/explanation-unit-agreement-api),
code in `hf-space/`) but isn't linked from the frontend yet -- the free
ZeroGPU tier's quota wasn't reliable enough for a visitor-facing demo.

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
- `backend/` — a small FastAPI service that runs the same attribution code
  (`src/attribution.py`, `src/aggregate.py`) on a sentence typed by a visitor,
  on the fly, instead of reading precomputed JSON. For local development only.
- `hf-space/` — the same live-inference backend, packaged to run on
  [Hugging Face Spaces](https://huggingface.co/spaces/iamvisheshsrivastava/explanation-unit-agreement-api)
  (free CPU tier, no billing needed). This is what the deployed frontend
  actually calls. Both use a lighter multilingual model (DistilBERT) than the
  offline study (mBERT-base) so inference stays fast and fits free hosting.

## Running the frontend

```
cd frontend
npm install
npm run dev
```

Regenerate `frontend/public/data/` after a pipeline re-run with:
`python src/export_frontend_data.py` (plus copying `results/report/agreement.json`
into `frontend/public/data/agreement.json`).

## Running the live backend locally

```
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8711
```

Set `VITE_API_URL` in `frontend/.env.local` to point the frontend at it (see
`frontend/.env.example`). The deployed frontend instead points at the
Hugging Face Space in `hf-space/`.

## Result so far

Method agreement (gradient saliency vs. Integrated Gradients vs. perturbation)
increases from subword to word to syntactic-span level, in both English and
German, with bootstrap confidence intervals supporting the increase at almost
every step — consistent with Kamp, Beinborn & Fokkens (2024).

## Status

Work in progress — this replicates RQ1 of the full proposal at small scale.
