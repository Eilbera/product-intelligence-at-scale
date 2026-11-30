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

## Brand decision file

`type_id`, `brand`, `decision`, `count` summarize actual model decisions. `decision` is yes, no, or unclear. Screened checks are excluded from this file and reported separately in verification totals. A missing row means no actual model decisions for that combination; it does not establish zero mentions in the underlying corpus.

## Verification file

Contains aggregate completion flags, counts, cohort distributions, Unix timestamps, and SHA-256 fingerprints. Hashes identify frozen files or ordered sets of serialized records; they are not raw records. The final audit block summarizes targeted human review and does not change production predictions.
