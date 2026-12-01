# Product Intelligence at Scale

** Elephant-1 decision model on two local NVIDIA DGX Sparks systems to identify baby-products and classify sentiments from 2.8M r/NewParents comments. 
**

Final analysis covers 60 product categories, with 124k accepted brand/category matches across 91k unique comments. 

Dataset and retrieval 
1. Started with 2,778,559 comments from r/NewParents - the date range is from July 2023 - November 2026
2. 2,761,277 comments were eligible after excluding removed/empty content
3. Used text-based matching and semantic search in python with BAAI/bge-base-en-v1.5 embeddings to find potential discussion across 68 product types
4. After text based matching and semantic search - left with 902,653 unique comments
- these were potential product matches and not yet confirmed product mentions.
  
Product identification
1. Processed all 902,653 candidates with the Elephant-1 decision model locally on NVIDIA DGX Spark
2. Elephant confirmed at least one product type mention in 537,324 comments
3. The other 365,329 had no confirmed product type

Brand identification 
1. Selected 60 categories for final brand analysis, covering 532,644 unique comments
2. Because comments could discuss multiple categories, this created 738,790 category/comment pairs
3. Catalog contained 1,536 brand/category entries representing 655 distinct brands
4. Accepted 123,908 brand/category matches across 90,682 unique comments
5. Remaining 441,962 comments in selected scope had no accepted brand matches. It could be we didn't have identified brand, brands outside the catalog, model misses.
- An accepted brand match means brand identification - not sentiment 
   
Sentiment classification 
1. A second DGX Spark classified sentiment towards each accepted brand/category match as positive, negative, mixed, neutral, or unclear
2. Classification used target comment, title, and available parent contact - this is on Elephant-1.
3. Under final rule, ownership/use counted as positive unless criticism was expressed.

How the work was shared between GPUs
1. Spark 1 handled main brand matching job.
2. Spark 2 handled sentiment, receiving newly accepted matches as the first Spark progressed
3. Sentiment on spark 2 caught up faster than brand matching, leaving spare capacity on spark 2
4. Spark 2 took on additional brand matching workload using same frozen inference code and model setup as Spark 1
5. Spark 2 alternated between brand processing and sentiment catch up
6. Spark 2 was available later in the process
     a. Spark 1: 678,790 pairs
     b. Spark 2: 60,000 pairs, plus all sentiment processing

| Stage | Recorded elapsed time |
|---|---:|
| Text-based and semantic search across 2,778,559 comments, reusing saved BGE embeddings | **3 minutes 24 seconds** |
| Initial 902,653-comment identification pass | **92 hours 38 minutes** |
| Final brand-matching run, led by Spark 5 with Spark 6 assistance | **128 hours 51 minutes** |
| Spark 6 sentiment run, overlapping brand processing | **58 hours 34 minutes** |
| First identification result to final sentiment result | **12 days 3 hours 14 minutes** |

**Timing notes:**
- Inference-stage timings include waiting and pauses, not just GPU compute time.
- Brand matching and sentiment processing overlapped, so their durations should not be added together.



**The why behind this project
**

Choosing baby products can be overwhelming. Where does one begin? You can look through lists of "best products", but it's often unclear whose experiences support their recommendations. 

This project aims to learn from parents who have already gone through this process and tried these products. By identifying the products they discuss and eventually analyzing their sentiment, the goal is to get ranking of common praise, and eventually provide another data point for new parents to consider.

This analysis looks at 60 baby product categories, showing which brands within the categories parents discuss positively and negatively about. 


The pipeline:
1. First identified brands within a supplied category
2. Then classified sentiment toward each accepted brand/category match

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
