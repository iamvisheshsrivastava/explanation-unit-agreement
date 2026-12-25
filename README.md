# Explanation Unit Agreement

**In progress** · Multilingual NLP · Model interpretability · Reproducible experiments

How much do attribution methods agree—and does the answer change when we compare **subwords, words, or syntactic spans**?

An exploratory English–German masked-language-model study with an interactive analysis workspace. Inspect aggregate trends, compare individual method pairs, and trace the results back to sentence-level scores.

[Interactive dashboard](https://explanation-unit-agreement.vercel.app) · [Live inference sandbox](https://huggingface.co/spaces/iamvisheshsrivastava/explanation-unit-agreement-api) · [Analysis summary](results/report/summary.md) · [JSON results](results/report/agreement.json)

![Experiment design: masked prediction, attribution, linguistic aggregation, and agreement analysis](docs/pipeline.svg)

## Explore the experiment

- **Study overview:** method-pair filtering, grouped language comparisons, correlation tables, and bootstrap confidence intervals.
- **Matched changes:** compare aggregation levels using the same sentences and method pairs, with uncertainty shown explicitly.
- **Sentence explorer:** search English/German examples, switch resolution, inspect heatmaps and top-scoring units, and view pairwise correlations.
- **Inspect and reuse:** download complete analysis JSON or the selected sentence's aligned scores.
- **Live sandbox:** try a sentence separately on Hugging Face. It uses multilingual DistilBERT; results are distinct from the offline mBERT study and depend on hosting quota.

## Current pilot snapshot

The checked-in dataset contains **20 English and 20 German sentences**. These are exploratory results, not a benchmark-scale evaluation.

![Mean attribution-method agreement by aggregation level, with sentence-bootstrap confidence intervals](results/report/agreement_plot.png)

| Language | Subword mean ρ | Word mean ρ | Span mean ρ | Valid span sentences |
| --- | ---: | ---: | ---: | ---: |
| English | 0.466 | 0.598 | 0.860 | 20 / 20 |
| German | 0.475 | 0.505 | 0.807 | 19 / 20 |

Average agreement increases with aggregation in this snapshot. Matched bootstrap intervals support positive changes at both English steps and the German word-to-span step. The German subword-to-word interval crosses zero. This does not establish a statistically significant difference between languages.

> **Method status:** the stored `integrated_gradients` scores are a legacy gradient-path magnitude variant: averaged gradient norms multiplied by embedding-distance norms. They are **not standard coordinate-wise Integrated Gradients**. The dashboard labels them “Gradient path*”. A corrected implementation and regenerated study outputs remain future work; the current numbers must be interpreted with this limitation.

## Method

**Task.** Mask a tokenizer-compatible word and explain the original token's logit using `bert-base-multilingual-cased`. Context subwords are aligned to whitespace words through character offsets. The masked target itself has no attribution score.

**Attribution.** Gradient saliency uses the embedding-gradient L2 norm. The legacy gradient-path variant uses 20 interpolation steps from a zero embedding baseline. Perturbation measures the absolute change in the target logit when a context token is replaced with `[UNK]`.

**Aggregation.** Scores are summed, preserving the input score convention:

$$ A_m(u) = \sum_{t \in u} a_m(t) $$

Word units group subwords by `word_index`. Span units use spaCy noun chunks and contiguous verb dependency subtrees, with 2–8 whitespace words by default. Overlapping spans are allowed; duplicates are removed. A retained span needs at least two scored words.

**Agreement.** For each sentence, method pair, and resolution:

$$ \rho_{a,b}^{(s,\ell)} = \mathrm{corr}\left(\mathrm{rank}(A_a),\mathrm{rank}(A_b)\right) $$

Pair correlations are averaged within sentences, then within languages. Percentile confidence intervals resample **sentences**, using 2,000 resamples and seed 42. Aggregation changes use method pairs defined at both levels within each matched sentence. Constant vectors and fewer than two units yield undefined correlations, retained as `null` rather than replaced with zero.

### Interpretation limits

- High agreement measures consistency between methods, not explanation faithfulness or model correctness.
- Span vectors often have only 2–3 units. Rank correlations can become extreme with so few units; overlapping spans also share scores.
- The parser sees the original target word. English/German parsing and tokenization differ.
- Sum aggregation can favor longer units. Mean aggregation and matched random-span controls would be useful sensitivity analyses.
- The sample is small, intervals are exploratory, and multiple comparisons are not adjusted.
- Extraction still needs stricter rejection of sentences without an eligible single-subword target.

## Run locally

Python **3.11** and a Node.js version supported by the installed Vite release are required.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
python -m spacy download de_core_news_sm

# Generate a new study snapshot; review the method limitations above first.
python src/run_pipeline.py
python src/agreement.py --n-bootstrap 2000
python src/report.py
python src/export_frontend_data.py
python -c "from shutil import copyfile; copyfile('results/report/agreement.json', 'frontend/public/data/agreement.json')"

cd frontend
npm ci
npm run dev
```

To browse the existing snapshot, only the frontend commands are needed. `npm run build` checks TypeScript and creates the production site. `streamlit run app.py` starts the optional local Python viewer.

The analysis reads shared paths and seed from `config.yaml`. `n_sentences_per_language` is an upper limit; the current input files contain 20 sentences each. Existing attribution files are not cleaned automatically when extraction is rerun: use a fresh output directory when changing the corpus or model.

## Repository map

| Path | Purpose |
| --- | --- |
| `src/attribution.py`, `src/run_pipeline.py` | Model loading, masked prediction, attribution extraction |
| `src/aggregate.py` | Alignment validation and word/span aggregation |
| `src/agreement.py` | Pair correlations, bootstrap summaries, matched changes |
| `src/report.py` | Static figure and Markdown report |
| `src/export_frontend_data.py` | Export aligned sentence data for the browser |
| `data/sentences/` | English and German inputs |
| `results/attributions/` | Sentence-level attribution JSON |
| `results/report/` | Reproducible analysis outputs |
| `frontend/` | React + TypeScript + Vite dashboard |
| `hf-space/` | Standalone Gradio live-inference sandbox |
| `backend/` | Optional local FastAPI inference service |

[INTERFACES.md](INTERFACES.md) documents the data contract. The static dashboard is hosted on **Vercel** and reads checked-in JSON. The separate **Hugging Face Space** provides optional inference; the dashboard does not depend on it. Render is not required by the current architecture.

## Next experiments

- Correct and validate coordinate-wise Integrated Gradients, then regenerate all artifacts.
- Add integration-completeness checks and stricter mask selection.
- Compare sum vs. mean aggregation and syntax vs. size-matched random spans.
- Expand the corpus and report sensitivity to span count, token fragmentation, and target selection.

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for dev setup across the pipeline, dashboard, and inference sandbox, or check issues labeled [`good first issue`](https://github.com/iamvisheshsrivastava/explanation-unit-agreement/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) if you want a place to start.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
