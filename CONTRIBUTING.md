# Contributing to Explanation Unit Agreement

Thanks for considering a contribution. This project has three parts: a Python
analysis pipeline (`src/`), a React + TypeScript + Vite dashboard
(`frontend/`), and an optional Hugging Face Space / local FastAPI service for
live inference (`hf-space/`, `backend/`). Most contributions touch one of
these at a time — you don't need all three set up to work on any single part.

## Dev setup

```bash
# 1. Clone and enter the repo
git clone https://github.com/iamvisheshsrivastava/explanation-unit-agreement.git
cd explanation-unit-agreement

# 2. Create and activate a virtual environment (Python 3.11)
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies and spaCy language models
pip install -r requirements.txt
python -m spacy download en_core_web_sm
python -m spacy download de_core_news_sm
```

### Regenerating the analysis

The dashboard reads from a checked-in JSON snapshot, so you only need to
re-run the pipeline if you're changing the analysis itself:

```bash
python src/run_pipeline.py
python src/agreement.py --n-bootstrap 2000
python src/report.py
python src/export_frontend_data.py
python -c "from shutil import copyfile; copyfile('results/report/agreement.json', 'frontend/public/data/agreement.json')"
```

`config.yaml` controls shared paths, seed, and `n_sentences_per_language`
(an upper limit, not a guarantee — see the README's "Run locally" section for
the current input size). Attribution outputs aren't cleaned automatically
between runs: use a fresh output directory if you change the corpus or model,
rather than mixing old and new attribution files.

### Working on the dashboard

```bash
cd frontend
npm ci
npm run dev      # local dev server
npm run build    # type-checks and builds the production site
```

The dashboard only needs the exported JSON snapshot above — it does not call
any backend at runtime.

### Working on the inference sandbox

`hf-space/app.py` is the Gradio app deployed to the Hugging Face Space;
`backend/main.py` is an optional local FastAPI equivalent if you'd rather not
depend on the hosted Space while iterating. Both read `requirements.txt` in
their own directory.

## Before opening a PR

- Keep changes scoped to one part of the repo where possible (pipeline,
  dashboard, or inference sandbox) so they're easy to review.
- If you change the attribution/aggregation/agreement logic in `src/`,
  re-run the pipeline end-to-end and regenerate the frontend data export so
  the dashboard snapshot stays consistent with the code.
- If you change `frontend/`, run `npm run build` to confirm the TypeScript
  compiles cleanly.
- Update `INTERFACES.md` if you change the shape of the data contract between
  the pipeline and the dashboard.

## Reporting issues

Open a GitHub issue with as much reproduction detail as you can — which
script or page, input data if relevant, and expected vs. actual behavior.
Check issues labeled [`good first issue`](https://github.com/iamvisheshsrivastava/explanation-unit-agreement/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22)
if you want a place to start.
