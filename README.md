# Elephant: baby-product brand and sentiment results

Final aggregate results from a 60-category baby-product comment analysis. The pipeline first identified brands within a supplied category, then classified sentiment toward each accepted brand/category match.

**Start with [the Excel workbook](results/Elephant_Final_Results.xlsx)** for charts, category totals, filterable brand comparisons, score coverage, and quality notes.

Processing finished on **November 29, 2026 at 02:49 UTC** (November 28 at 7:49 PM Mountain). This is a frozen model-output snapshot, not a live ranking or a product recommendation.

## Results

| Measure | Final count |
|---|---:|
| Product categories in the brand run | 60 |
| Category-comment pairs processed | 738,790 |
| Unique comments in the brand run | 532,644 |
| Actual brand-model decisions | 5,264,059 |
| Checks screened out by the candidate router | 18,921,348 |
| Total catalog checks accounted for | 24,185,407 |
| Accepted brand/category matches | 123,908 |
| Unique comments with sentiment results | 90,682 |
| Brand/category groups with sentiment results | 1,008 |

Screened-out checks are **not** model “no” decisions. Actual model decisions comprise 123,908 “yes”, 5,132,418 “no”, and 7,733 “unclear”.

### Sentiment and archived scores

| Sentiment | Match count | Net score points |
|---|---:|---:|
| Positive | 86,371 | 305,276 |
| Negative | 17,131 | 65,643 |
| Mixed | 2,564 | 8,204 |
| Neutral | 17,185 | 65,983 |
| Unclear | 657 | 2,600 |
| **Total** | **123,908** | **447,706** |

Counts represent **brand/category matches, not unique comments**. One comment can contribute to several groups. A group with more matches is not necessarily better: volume, product mix, author behavior, and source coverage differ.

Net score points sum archived Reddit comment scores **within the existing sentiment label**. Positive numeric scores add, negative numeric scores subtract, and zero contributes zero. A negative numeric score never changes a positive sentiment label into negative, or vice versa. The scores are archived, not live votes; `ups` is not added again, and `downs` is not used.

There are **123,902 usable scores, 6 hidden scores, and 0 missing scores**. Hidden/missing scores are excluded only from weighting; their comments remain present and retain their ordinary sentiment counts. All six hidden scores are in the neutral group.

## Processing code

See [pipeline/README.md](pipeline/README.md) for the deployed workers, router, output heads, scheduler, importer, scoring script, and execution requirements. These are deployment snapshots, not a one-command application.

## Repository layout

```text
results/                    Workbook and aggregate CSV/JSON results
pipeline/brand_matching/    Brand inference, routing and model-loading code
pipeline/sentiment/         Sentiment inference and five-label rubric
pipeline/distributed_processing/  Scheduling, export and import adapters
pipeline/reporting/         Archived-score aggregation script
catalog/                    Frozen product-brand catalog
provenance/                 Verification, hashes and deployment history
```

Folders describe their function rather than the original machine names. This is a publication layout; see the pipeline guide before attempting to run any code.

## Files

| File | Purpose |
|---|---|
| [Elephant_Final_Results.xlsx](results/Elephant_Final_Results.xlsx) | Human-readable overview, category totals, brand tables, quality and method |
| [sentiment_by_brand_category.csv](results/sentiment_by_brand_category.csv) | One row per brand/category/label, including zero-count labels; 5,040 rows |
| [sentiment_by_brand_category.json](results/sentiment_by_brand_category.json) | Full aggregate sentiment counts, signed-score components, and coverage |
| [brand_model_decisions.csv](results/brand_model_decisions.csv) | Actual model yes/no/unclear counts per category and brand; excludes routed-out checks |
| [verification.json](provenance/verification.json) | Completion checks, cohort counts, hashes, timing, and aggregate audit evidence |
| [DATA_DICTIONARY.md](DATA_DICTIONARY.md) | Units, fields, and interpretation |
| [SHA256SUMS](SHA256SUMS) | Checksums for published result files |

CSV files are UTF-8. Use `type_id` as the stable category identifier. Sentiment CSV rows use the composite key `(type_id, brand, sentiment)`.

## Method

### Brand matching

The model evaluated candidate brands against the target comment, title, and available parent context for each frozen category. V8 candidate routing screened out some catalog checks before inference. A “yes” means the model accepted an identity in that category; it does not imply favorable sentiment.

The final deployment used `Code4me2/elephant-1-NVFP4-MLP`, revision `49a6902e10b2ce8c020ff5606939d1b864ad92ce`: 96 native FlashInfer/CUTLASS NVFP4 MLP layers, remaining computation in BF16, batch size 48, fused RMSNorm, and a BF16 three-answer output head. Full-vocabulary mass diagnostics were unavailable for that three-slot head.

Earlier predictions were preserved, not rerun into one uniform cohort:

| Brand inference cohort | Actual decisions | Accepted matches |
|---|---:|---:|
| Original BF16 | 1,504,112 | 9,267 |
| NVFP4 before BF16 three-slot head | 126,301 | 3,974 |
| NVFP4 with BF16 three-slot head | 3,633,646 | 110,667 |

The primary inference host processed the main run. A second host processed a disjoint 60,000-pair shard while retaining its sentiment task; all shard outputs were imported once and verified. Aggregate totals already include these imports.

### Sentiment

Sentiment classification used the supplied accepted brand/category match; it did not perform another brand-identification gate. The sentiment worker retained its full BF16 vocabulary output head.

The five mutually exclusive labels follow the v7 ownership rule:

- **Positive:** target author owns/uses the brand in the category, praises it, or recommends it, without criticism.
- **Negative:** target author expresses dissatisfaction, a problem, or rejection; ownership does not override criticism.
- **Mixed:** actual praise and criticism are both present. Ownership alone is not praise for this purpose.
- **Neutral:** questions, general facts, hypothetical purchases, or another person’s use without the target author’s ownership/use or evaluation.
- **Unclear:** insufficient evidence to attribute sentiment to the supplied brand/category.

The target must not inherit another brand’s or the parent author’s opinion.

The final effective results contain **17,717 retained original-v6 non-neutral results** and **106,191 ownership-v7 results**. Of 12,899 historical neutrals reprocessed under v7, 8,529 became positive, 584 negative, 6 mixed, 101 unclear, and 3,679 remained neutral. Original evidence was retained; overrides were applied through the `effective_result` view rather than double-counted.

## Verification and quality limitations

Final checks confirmed:

- Exact selected pair coverage and unique export keys across all 738,790 pairs.
- Complete, disjoint actual-model and screened brand sets against each frozen category.
- All 60,000 secondary-host shard keys imported, with matching ordered answer-data digests.
- Exact equality between the 123,908 final accepted source keys and unique sentiment result keys.
- Matching label totals and score coverage; unchanged frozen-file hashes; no recorded worker errors at completion.

**Completeness verification is not a guarantee of prediction correctness.**

The cumulative brand audit reviewed **7,584 pairs**. Among audited accepted identities, **2,903 were supported, 223 questionable, and 438 incorrect**. Auditors also recorded **353 missed catalog identities**. A pair may contain several accepted identities, so these denominators are different.

Audits found product-subtype confusion, parent/other-brand attribution, unsupported specificity, model misses, router misses, missing context, and catalog gaps. For example, a car-seat mention could be misassigned to strollers; an explicit carrier or bouncer brand could be missed.

The final sentiment review contained eight previously unaudited cases: two supported, two incorrect, and four upstream mismatches assessed separately. Errors included registry regret classified as unclear and factual warming advice classified as positive. This small final batch is not a cumulative sentiment-quality estimate.

Samples were sequential and targeted/stratified, **not representative estimates of corpus accuracy or recall**. Later brand samples excluded all-screened pairs and emphasized the finishing categories. Model confidence is not correctness. Upstream brand/category errors can affect downstream sentiment. Catalog coverage is incomplete. Medical and product-safety claims in comments were not evaluated.

## Data handling and reproducibility

This repository publishes **actual processing code and aggregate results**. Raw comments, titles, parent context, author/comment identifiers, per-record judgments, SQLite databases, transfer keys, and server credentials are excluded. Raw exports and original prediction evidence remain on the processing servers.

The aggregate files permit reconciliation and analysis of the published results. The [pipeline directory](pipeline/README.md) contains the actual deployed processing code, prompts, rubric, catalog, and deployment records retrieved from both Sparks. The package does **not** include the raw corpus, model weights, private databases, or a complete installed runtime, and therefore is not sufficient to reproduce inference from scratch. No source-data or model redistribution license is granted by this results package.

The workbook and JSON/CSV files are frozen final snapshots. Changes to a workbook do not update the JSON/CSV files automatically.
