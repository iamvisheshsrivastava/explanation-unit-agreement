"""Render agreement.json as a grouped chart and a cautious Markdown summary."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

LEVELS = ("subword", "word", "span")
ROOT = Path(__file__).resolve().parents[1]


def _number(value) -> str:
    return "undefined" if value is None else f"{value:.3f}"


def create_report(results: dict, output_dir: Path | str) -> tuple[Path, Path]:
    """Plot sentence means of method-pair Spearman rho with bootstrap CIs.

    Each language/level uses available sentence means. Paired changes use
    sentences and method pairs with defined agreement at both levels.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    summary = results["summary"]
    overall = summary["overall"]
    if not overall:
        raise ValueError("No agreement summaries to report")
    languages = sorted({row["language"] for row in overall})
    lookup = {(row["language"], row["level"]): row for row in overall}
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
    width = 0.75 / len(languages)
    x = np.arange(len(LEVELS))
    for j, language in enumerate(languages):
        positions = x + (j - (len(languages) - 1) / 2) * width
        values = [lookup.get((language, level), {}).get("mean") for level in LEVELS]
        ax.bar(positions, [np.nan if v is None else v for v in values],
               width, label={"en": "English", "de": "German"}.get(language, language))
        for position, level, value in zip(positions, LEVELS, values):
            row = lookup.get((language, level), {})
            if value is None:
                ax.text(position, 0.03, "N/A", ha="center", fontsize=9)
            elif row.get("ci_low") is not None and row.get("ci_high") is not None:
                # Draw endpoints directly: percentile CIs need not contain the mean.
                low, high = row["ci_low"], row["ci_high"]
                ax.vlines(position, low, high, color="black", linewidth=1)
                ax.hlines([low, high], position - width * .15,
                          position + width * .15, color="black", linewidth=1)
    ax.set_xticks(x, [s.capitalize() for s in LEVELS])
    ax.set_ylim(-1.05, 1.05)
    ax.set_ylabel("Mean Spearman correlation")
    ax.set_title("Attribution method agreement by aggregation level")
    ax.axhline(0, color="gray", linewidth=.7)
    ax.legend()
    plot_path = output_dir / "agreement_plot.png"
    fig.savefig(plot_path, dpi=180)
    plt.close(fig)

    lines = ["# Attribution agreement", "",
             "Each bar averages method-pair Spearman correlations within a sentence, "
             "then averages sentences within a language. Error bars are percentile "
             "bootstrap confidence intervals resampling sentences.", "",
             "| Language | Level | Mean rho | Confidence interval | Valid / total sentences |",
             "| --- | --- | ---: | --- | ---: |"]
    for language in languages:
        for level in LEVELS:
            row = lookup.get((language, level), {})
            lines.append(f"| {language} | {level} | {_number(row.get('mean'))} | "
                         f"{_number(row.get('ci_low'))} to {_number(row.get('ci_high'))} | "
                         f"{row.get('n_valid', 0)} / {row.get('n_total', 0)} |")
    lines += ["", "## Changes on matched sentences", "",
              "Changes average differences for method pairs defined at both levels "
              "within each matched sentence, then average sentences. "
              "Positive changes mean greater agreement after aggregation. "
              "A confidence interval spanning zero does not establish a direction.", ""]
    patterns = {}
    for language in languages:
        changes = [r for r in summary.get("changes", []) if r["language"] == language]
        adjacent = []
        for row in changes:
            mean = row.get("mean")
            low, high = row.get("ci_low"), row.get("ci_high")
            if mean is None:
                conclusion = "too few valid matched observations to estimate a change"
            else:
                direction = "increased" if mean > 0 else "decreased" if mean < 0 else "was unchanged"
                conclusion = f"agreement {direction} on average"
                if low is not None and high is not None:
                    conclusion += ("; the interval supports an increase" if low > 0 else
                                   "; the interval supports a decrease" if high < 0 else
                                   "; the direction remains uncertain")
            lines.append(f"- **{language}, {row['from_level']} → {row['to_level']}**: "
                         f"{conclusion} (change {_number(mean)}, interval "
                         f"{_number(low)} to {_number(high)}; "
                         f"{row.get('n_valid', 0)} matched sentences).")
            if (row["from_level"], row["to_level"]) in {("subword", "word"), ("word", "span")}:
                adjacent.append(None if mean is None else (mean > 0) - (mean < 0))
        patterns[language] = adjacent
    lines.append("")
    if "en" in patterns and "de" in patterns:
        en, de = patterns["en"], patterns["de"]
        if len(en) != 2 or len(de) != 2 or None in en or None in de:
            lines.append("There are insufficient defined changes to compare the English and German patterns.")
        elif en == de:
            lines.append("English and German show the same directions of average change across the two aggregation steps.")
        else:
            lines.append("English and German differ in the direction of average change at one or more aggregation steps.")
        lines.append("This descriptive comparison is not a statistical test of a language difference.")
    else:
        lines.append("Both English and German results are needed to compare language patterns.")
    bootstrap = summary.get("bootstrap", {})
    lines += ["", f"Bootstrap settings: {bootstrap.get('n_resamples', 'unspecified')} resamples, "
              f"confidence {bootstrap.get('confidence', 'unspecified')}, "
              f"seed {bootstrap.get('seed', 'unspecified')}. "
              "Intervals require at least two valid sentences.",
              "", "## Interpretation limits", "",
              "Undefined correlations (constant vectors or fewer than two units) are excluded, "
              "not replaced with zero. Counts above show the resulting availability. "
              "Sentence means use available method pairs; consult agreement.json for pair-specific counts. "
              "Level means may use different sentences, so use matched changes to assess increases.", "",
              "Spans are deduplicated noun chunks and contiguous verb dependency subtrees "
              "containing 2–8 whitespace words by default; overlapping spans are allowed. "
              "Masked words contribute no attribution; spans need at least two scored words. "
              "The parser sees the original target word. The span length limit is configurable; "
              "consult the analysis settings in agreement.json for the actual value. "
              "Fewer units, ties, overlapping spans and parser differences can affect agreement. "
              "Higher agreement alone does not demonstrate better explanations. "
              "Intervals are exploratory and are not adjusted for multiple comparisons.", ""]
    summary_path = output_dir / "summary.md"
    summary_path.write_text("\n".join(lines), encoding="utf-8")
    return plot_path, summary_path


def main() -> None:
    """Load the agreement analysis generated by agreement.py and write reports."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config.yaml")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    import yaml
    config = yaml.safe_load(args.config.read_text(encoding="utf-8")) if args.config.exists() else {}
    configured_dir = Path((config or {}).get("paths", {}).get("report_dir", "results/report"))
    if not configured_dir.is_absolute():
        configured_dir = ROOT / configured_dir
    output_dir = args.output_dir or configured_dir
    input_path = args.input or configured_dir / "agreement.json"
    protected = ROOT / "results/attributions"
    if output_dir.resolve().is_relative_to(protected.resolve()):
        parser.error("output directory must not be within results/attributions")
    results = json.loads(input_path.read_text(encoding="utf-8"))
    for path in create_report(results, output_dir):
        print(path)


if __name__ == "__main__":
    main()
