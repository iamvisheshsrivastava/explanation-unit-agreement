# Attribution agreement

Each bar averages method-pair Spearman correlations within a sentence, then averages sentences within a language. Error bars are percentile bootstrap confidence intervals resampling sentences.

| Language | Level | Mean rho | Confidence interval | Valid / total sentences |
| --- | --- | ---: | --- | ---: |
| de | subword | 0.475 | 0.421 to 0.531 | 20 / 20 |
| de | word | 0.505 | 0.390 to 0.611 | 20 / 20 |
| de | span | 0.807 | 0.649 to 0.930 | 19 / 20 |
| en | subword | 0.466 | 0.382 to 0.539 | 20 / 20 |
| en | word | 0.598 | 0.537 to 0.660 | 20 / 20 |
| en | span | 0.860 | 0.710 to 0.960 | 20 / 20 |

## Changes on matched sentences

Changes average differences for method pairs defined at both levels within each matched sentence, then average sentences. Positive changes mean greater agreement after aggregation. A confidence interval spanning zero does not establish a direction.

- **de, subword → word**: agreement increased on average; the direction remains uncertain (change 0.030, interval -0.082 to 0.143; 20 matched sentences).
- **de, word → span**: agreement increased on average; the interval supports an increase (change 0.306, interval 0.126 to 0.471; 19 matched sentences).
- **de, subword → span**: agreement increased on average; the interval supports an increase (change 0.329, interval 0.155 to 0.474; 19 matched sentences).
- **en, subword → word**: agreement increased on average; the interval supports an increase (change 0.131, interval 0.045 to 0.232; 20 matched sentences).
- **en, word → span**: agreement increased on average; the interval supports an increase (change 0.262, interval 0.133 to 0.383; 20 matched sentences).
- **en, subword → span**: agreement increased on average; the interval supports an increase (change 0.394, interval 0.225 to 0.521; 20 matched sentences).

English and German show the same directions of average change across the two aggregation steps.
This descriptive comparison is not a statistical test of a language difference.

Bootstrap settings: 2000 resamples, confidence 0.95, seed 42. Intervals require at least two valid sentences.

## Interpretation limits

Undefined correlations (constant vectors or fewer than two units) are excluded, not replaced with zero. Counts above show the resulting availability. Sentence means use available method pairs; consult agreement.json for pair-specific counts. Level means may use different sentences, so use matched changes to assess increases.

Spans are deduplicated noun chunks and contiguous verb dependency subtrees containing 2–8 whitespace words by default; overlapping spans are allowed. Masked words contribute no attribution; spans need at least two scored words. The parser sees the original target word. The span length limit is configurable; consult the analysis settings in agreement.json for the actual value. Fewer units, ties, overlapping spans and parser differences can affect agreement. Higher agreement alone does not demonstrate better explanations. Intervals are exploratory and are not adjusted for multiple comparisons.
