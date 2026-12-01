# Product Intelligence at Scale

Elephant-1 decision model on two local NVIDIA DGX Sparks systems, to identify baby-products brands and classify sentiment from 2.8M r/NewParents comments. 


Final analysis covers 60 product categories, with 124k accepted brand/category matches across 91k unique comments. 


## The why behind this project

Choosing baby products can be overwhelming. Where does one begin? You can look through lists of "best products", but it's often unclear whose experiences support their recommendations. 

This project aims to learn from parents who have already gone through this process and tried these products. By identifying the products they discuss and eventually analyzing their sentiment, the goal is to get ranking of common praise, and eventually provide another data point for new parents to consider.

## How the pipeline works

### Dataset and retrieval 
1. Started with 2,778,559 comments from r/NewParents - the date range is from July 2023 - November 2026
2. 2,761,377 comments were eligible after excluding removed/empty content
3. Used text-based matching and semantic search in python with BAAI/bge-base-en-v1.5 embeddings to find potential discussion across 68 product types
4. After text based matching and semantic search - left with 902,653 unique comments
- these were potential product matches and not yet confirmed product mentions.
  
### Product identification
1. Processed all 902,653 candidates with the Elephant-1 decision model locally on NVIDIA DGX Spark
2. Elephant confirmed at least one product type mention in 537,324 comments
3. The other 365,329 had no confirmed product type

### Brand identification 
1. Selected 60 categories for final brand analysis, covering 532,644 unique comments
2. Because comments could discuss multiple categories, this created 738,790 category/comment pairs
3. Catalog contained 1,536 brand/category entries representing 655 distinct brands
4. Accepted 123,908 brand/category matches across 90,682 unique comments
5. Remaining 441,962 comments in selected scope had no accepted brand matches. It could be we didn't have identified brand, brands outside the catalog, model misses.
- An accepted brand match means brand identification - not sentiment 
   
### Sentiment classification 
1. A second DGX Spark classified sentiment towards each accepted brand/category match as positive, negative, mixed, neutral, or unclear
2. Classification used target comment, title, and available parent context - this is on Elephant-1.
3. Under final rule, ownership/use counted as positive unless criticism was expressed.

## Running across two DGX Spark systems

### How the work was shared between GPUs
1. Spark 1 handled main brand matching job.
2. Spark 2 handled sentiment, receiving newly accepted matches as the first Spark progressed
3. Sentiment on spark 2 caught up faster than brand matching, leaving spare capacity on spark 2
4. Spark 2 took on additional brand matching workload using same frozen inference code and model setup as Spark 1
5. Spark 2 alternated between brand processing and sentiment catch up
6. Spark 2 was available later in the process
     a. Spark 1: 678,790 pairs
     b. Spark 2: 60,000 pairs, plus all sentiment processing

## Processing time

| Stage | Recorded elapsed time |
|---|---:|
| Text-based and semantic search across 2,778,559 comments, reusing saved BGE embeddings | **3 minutes 24 seconds** |
| Initial 902,653-comment identification pass | **92 hours 38 minutes** |
| Final brand-matching run, led by Spark 1 with Spark 2 assistance | **128 hours 51 minutes** |
| Spark 2 sentiment run, overlapping brand processing | **58 hours 34 minutes** |
| First identification result to final sentiment result | **12 days 3 hours 14 minutes** |

**Timing notes:**
- Inference-stage timings include waiting and pauses, not just GPU compute time.
- Brand matching and sentiment processing overlapped, so their durations should not be added together.

## Results

## Sentiment toward the five most-discussed brands

For each category, the five brands below were selected by **positive + negative comment count**, then sorted by **weighted positive sentiment**.

Weighted positive sentiment is the share of positive points, where points include **comment count + archived Reddit score**. It is not the percentage of positive comments.

### Strollers

| Brand | Weighted positive sentiment | Positive comments | Negative comments |
|---|---:|---:|---:|
| Chicco | 94.71% | 646 | 61 |
| Bugaboo | 93.24% | 437 | 44 |
| Graco | 89.18% | 837 | 134 |
| Nuna | 85.59% | 834 | 139 |
| UPPAbaby | 82.24% | 2,036 | 499 |

### Infant / convertible car seats

| Brand | Weighted positive sentiment | Positive comments | Negative comments |
|---|---:|---:|---:|
| Chicco | 93.12% | 649 | 42 |
| Graco | 91.96% | 1,399 | 152 |
| Nuna | 85.15% | 743 | 115 |
| UPPAbaby | 84.83% | 341 | 83 |
| Evenflo | 84.58% | 738 | 146 |

### Cribs

| Brand | Weighted positive sentiment | Positive comments | Negative comments |
|---|---:|---:|---:|
| IKEA | 95.14% | 196 | 11 |
| Newton Baby | 90.22% | 248 | 11 |
| Babyletto | 89.93% | 103 | 15 |
| Nestig | 87.36% | 90 | 15 |
| Graco | 82.82% | 129 | 25 |

### Bassinets

| Brand | Weighted positive sentiment | Positive comments | Negative comments |
|---|---:|---:|---:|
| UPPAbaby | 90.65% | 612 | 74 |
| Graco | 90.30% | 328 | 51 |
| Nuna | 88.50% | 125 | 22 |
| 4moms | 83.08% | 541 | 124 |
| Happiest Baby | 76.27% | 1,060 | 262 |

### Breast pumps

| Brand | Weighted positive sentiment | Positive comments | Negative comments |
|---|---:|---:|---:|
| Medela | 88.32% | 346 | 51 |
| Haakaa | 85.23% | 415 | 67 |
| Spectra | 83.76% | 718 | 111 |
| Momcozy | 73.89% | 397 | 75 |
| Elvie | 68.98% | 119 | 39 |

*Ownership/use counted as positive unless criticism was expressed. Mixed, neutral, and unclear comments are excluded. These are model-assigned brand/category results, not independently verified product recommendations.*


The analysis covers **60 baby-product categories**, with **123,908 brand/category matches across 90,682 unique comments**. One comment can mention multiple brands or categories.

| Sentiment | Matches |
|---|---:|
| Positive | 86,371 |
| Negative | 17,131 |
| Mixed | 2,564 |
| Neutral | 17,185 |
| Unclear | 657 |


## How to interpret the scores


- **Positive/negative points:** comment count + the archived Reddit scores (upvotes − downvotes) within that sentiment
- **Normalized balance:** (positive points − negative points) ÷ (positive points + negative points), expressed as a percentage
- **Weighted positive sentiment:** positive points ÷ (positive points + negative points) × 100
  

Mixed, neutral, and unclear comments are not include from these calculations. 
Ownership/use counted as positive unless criticism was expressed.


## Validation and limitations

Subreddit was heavily skewed toward US based products. Popularity of an item on this subreddit does not guarantee good quality. 

Final checks verified complete processing, unique result keys, matching totals, and consistent imports between both systems. Spot checks also showed some classification errors and missed brands.

Audits were targeted, not representative accuracy estimates. 

These results summarize Reddit discussion on one subreddit - not verified purchases or product-quality tests.


## Repository layout

- `results/` — Excel workbook and aggregate CSV/JSON results
- `pipeline/` — Brand matching, sentiment classification, job scheduling, and reporting code
- `catalog/` — Frozen category and brand catalog
- `provenance/` — Deployment history and verification records
- `DATA_DICTIONARY.md` — Field definitions and measurement units

  
## Reproducibility and data handling

This repository includes processing code, configuration, and aggregate results. Raw comments, individual predictions, databases, credentials, and model weights are excluded.

Reproducing inference requires the original data, model weights, and compatible runtime dependencies. 
  
