"""Local dashboard to browse the explanation-unit-agreement results.

Run with:
    streamlit run app.py

Two views:
- Overview: the agreement plot/summary/table produced by src/report.py.
- Sentence explorer: pick a sentence and see each attribution method's
  scores as a color-highlighted sentence, at subword/word/span level.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from aggregate import aggregate_sentence  # noqa: E402

ATTRIBUTIONS_DIR = ROOT / "results" / "attributions"
REPORT_DIR = ROOT / "results" / "report"

st.set_page_config(page_title="Explanation Unit Agreement", layout="wide")


@st.cache_data
def load_attribution_files() -> dict[str, dict]:
    records = {}
    for path in sorted(ATTRIBUTIONS_DIR.glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        records[record["sentence_id"]] = record
    return records


@st.cache_data
def load_agreement_report() -> dict | None:
    path = REPORT_DIR / "agreement.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def render_highlighted_text(text: str, units: list, scores: list[float]) -> str:
    """Render text as HTML spans, background color intensity = normalized |score|."""
    if not scores:
        return text
    max_abs = max(abs(s) for s in scores) or 1.0

    # Build per-word-index color (for word/span level we color whole whitespace words)
    word_colors: dict[int, float] = {}
    for unit, score in zip(units, scores):
        intensity = abs(score) / max_abs
        if isinstance(unit, dict) and "word_index" in unit:
            indices = [unit["word_index"]]
        elif isinstance(unit, dict) and "word_indices" in unit:
            indices = unit["word_indices"]
        elif isinstance(unit, dict) and "scored_word_indices" in unit:
            indices = unit["scored_word_indices"]
        elif isinstance(unit, int):
            indices = [unit]
        else:
            indices = []
        for idx in indices:
            word_colors[idx] = max(word_colors.get(idx, 0.0), intensity)

    words = text.split()
    spans = []
    for i, word in enumerate(words):
        intensity = word_colors.get(i, 0.0)
        color = f"rgba(220, 50, 50, {intensity:.2f})"
        spans.append(f'<span style="background-color:{color}; padding:2px 3px; border-radius:3px;">{word}</span>')
    return " ".join(spans)


def main() -> None:
    st.title("Explanation Unit Agreement")
    st.caption(
        "Does aggregating subword attribution scores into words or syntactic spans "
        "change how much attribution methods agree with each other?"
    )

    tab_overview, tab_explorer = st.tabs(["Overview", "Sentence explorer"])

    with tab_overview:
        plot_path = REPORT_DIR / "agreement_plot.png"
        if plot_path.exists():
            st.image(str(plot_path), caption="Mean method agreement by aggregation level")
        else:
            st.warning("No agreement plot yet — run `python src/report.py` first.")

        report = load_agreement_report()
        if report:
            st.subheader("Mean agreement by language and level")
            overall = report["summary"]["overall"]
            st.dataframe(
                [
                    {
                        "language": row["language"],
                        "level": row["level"],
                        "mean rho": round(row["mean"], 3) if row["mean"] is not None else None,
                        "CI low": round(row["ci_low"], 3) if row["ci_low"] is not None else None,
                        "CI high": round(row["ci_high"], 3) if row["ci_high"] is not None else None,
                        "n sentences": row["n_valid"],
                    }
                    for row in overall
                ],
                hide_index=True,
                width="stretch",
            )

        summary_path = REPORT_DIR / "summary.md"
        if summary_path.exists():
            with st.expander("Full summary (summary.md)"):
                st.markdown(summary_path.read_text(encoding="utf-8"))

    with tab_explorer:
        records = load_attribution_files()
        if not records:
            st.warning("No attribution files yet — run `python src/run_pipeline.py` first.")
            return

        languages = sorted({r["language"] for r in records.values()})
        col_lang, col_sent = st.columns([1, 3])
        with col_lang:
            language = st.selectbox("Language", languages)
        sentence_ids = sorted(sid for sid, r in records.items() if r["language"] == language)
        with col_sent:
            sentence_id = st.selectbox("Sentence", sentence_ids)

        record = records[sentence_id]
        st.markdown(f"**Sentence:** {record['text']}")

        aggregated = aggregate_sentence(record)
        level = st.radio("Aggregation level", ["subword", "word", "span"], horizontal=True)
        methods = sorted(record["scores"].keys())

        cols = st.columns(len(methods))
        level_data = aggregated["levels"][level]
        for col, method in zip(cols, methods):
            with col:
                st.markdown(f"**{method.replace('_', ' ')}**")
                html = render_highlighted_text(record["text"], level_data["units"], level_data["scores"][method])
                st.markdown(html, unsafe_allow_html=True)

        st.caption(
            "Darker red = higher |attribution score| at this aggregation level. "
            "The masked word is never highlighted (it contributes no score)."
        )


if __name__ == "__main__":
    main()
