# Data dictionary

## Sentiment aggregate files

One record per category, brand, and sentiment label in the CSV. The JSON nests label records under each category/brand group. Zero-count label records are included.

| Field | Definition |
|---|---|
| `type_id` | Stable frozen product-category identifier |
| `category` | Readable category name |
| `brand` | Supplied accepted brand identity |
| `sentiment` | Positive, negative, mixed, neutral, or unclear |
| `comments` | Number of brand/category matches in this label, despite the legacy field name; not distinct comments |
| `usable_scores` | Matches with an available, non-hidden numeric archived score, including zero |
| `missing_scores` | Matches without a usable numeric score because it is missing |
| `hidden_scores` | Matches whose score was hidden and excluded from weighting |
| `positive_score_points` | Sum of numeric scores greater than zero within the label |
| `negative_score_points` | Sum of numeric scores below zero within the label; stored as a negative number |
| `net_score_points` | Positive score points plus negative score points, without changing sentiment labels |
| `negative_score_comments` | Match records with a usable score below zero |
| `zero_score_comments` | Match records with a usable score equal to zero |

For every label/group: `comments = usable_scores + missing_scores + hidden_scores` and `net_score_points = positive_score_points + negative_score_points`.

Overall `results` is the number of accepted match keys. `distinct_comments` is separately deduplicated across matches. `retrieved_on_unix_range` describes archive retrieval timestamps, not the processing period or necessarily the comment-creation period.

## Weighted Excel results

`results/Baby_Brand_Sentiment_Weighted.xlsx` contains derived metrics calculated from the unchanged CSV/JSON aggregates. The `Brand sentiment` tab shows the results; `Source aggregates` contains the comment counts and archived Reddit score totals behind them.

For each brand/category group, let `P` be positive points and `N` be negative points:

| Workbook column | Definition |
|---|---|
| Category | Product category for the accepted matches |
| Brand | Accepted brand identity within the category |
| Positive points | Positive-label `comments` + positive-label `net_score_points` |
| Negative points | Negative-label `comments` + negative-label `net_score_points` |
| Normalized balance | `(P - N) / (P + N)`, displayed as a percentage |
| Weighted positive sentiment % | `P / (P + N)`, displayed as a percentage; this is a share of points, not a percentage of comments |
| Positive + negative comments | Positive-label `comments` + negative-label `comments`; the number of matches supporting these metrics |

Mixed, neutral, and unclear labels are excluded from these calculations. Each positive or negative match contributes one point plus its archived Reddit score (upvotes minus downvotes). Hidden or missing scores contribute no voting points, but their matches still contribute to the comment count. A zero denominator is displayed as `n.a.`.

The CSV/JSON `net_score_points` field contains archived scores only: it does **not** include the extra point per comment. Likewise, `positive_score_points` and `negative_score_points` refer to the numerical sign of scores within any label, not to positive or negative sentiment. Source aggregates remain unchanged when workbook scoring changes.

A negative normalized balance means negative points exceed positive points when the combined total is positive. Archived scores can be negative; if either point total is negative, these ratios need separate interpretation and may fall outside their usual ranges. Results are not clamped. Small comment counts can produce extreme percentages, so read percentages alongside the counts.

The workbook is initially sorted by category and descending normalized balance. Equal balances are ordered by brand name. Editing inputs recalculates formulas but does not automatically re-sort rows.

## Brand decision file

`type_id`, `brand`, `decision`, `count` summarize actual model decisions. `decision` is yes, no, or unclear. Screened checks are excluded from this file and reported separately in verification totals. A missing row means no actual model decisions for that combination; it does not establish zero mentions in the underlying corpus.

## Verification file

Contains aggregate completion flags, counts, cohort distributions, Unix timestamps, and SHA-256 fingerprints. Hashes identify frozen files or ordered sets of serialized records; they are not raw records. The final audit block summarizes targeted human review and does not change production predictions.
