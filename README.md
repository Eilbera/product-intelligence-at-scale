# Product Intelligence at Scale

Elephant-1 decision model on two local NVIDIA DGX Sparks systems to identify baby-products and classify sentiments from 2.8M r/NewParents comments. 


Final analysis covers 60 product categories, with 124k accepted brand/category matches across 91k unique comments. 


## The why behind this project

Choosing baby products can be overwhelming. Where does one begin? You can look through lists of "best products", but it's often unclear whose experiences support their recommendations. 

This project aims to learn from parents who have already gone through this process and tried these products. By identifying the products they discuss and eventually analyzing their sentiment, the goal is to get ranking of common praise, and eventually provide another data point for new parents to consider.

## How the pipeline works

### Dataset and retrieval 
1. Started with 2,778,559 comments from r/NewParents - the date range is from July 2023 - November 2026
2. 2,761,277 comments were eligible after excluding removed/empty content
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
2. Classification used target comment, title, and available parent contact - this is on Elephant-1.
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
| Final brand-matching run, led by Spark 5 with Spark 6 assistance | **128 hours 51 minutes** |
| Spark 6 sentiment run, overlapping brand processing | **58 hours 34 minutes** |
| First identification result to final sentiment result | **12 days 3 hours 14 minutes** |

**Timing notes:**
- Inference-stage timings include waiting and pauses, not just GPU compute time.
- Brand matching and sentiment processing overlapped, so their durations should not be added together.

## Results

Keep the main totals and five-label sentiment table here.

Link to:
- Excel workbook
- Aggregate CSV/JSON
- Data dictionary

## How to interpret the scores

Define each metric separately:
- Positive and negative comment counts
- Archived Reddit scores
- Positive and negative points
- Sentiment balance
- Normalized sentiment balance
- Positive sentiment percentage

Explain that popularity, sentiment proportion, and sample size
are different measures.

## Validation and limitations

Summarize:
- Completeness and duplicate checks
- Contextual audits and observed errors
- Incomplete catalog coverage
- Small samples and popularity effects
- Audits are not representative accuracy estimates
- Discussion sentiment is not product-quality testing

Link to detailed verification records.

## Repository layout

One directory tree with short descriptions.

## Reproducibility and data handling

Explain:
- What code and aggregates are included
- What dependencies/private inputs are needed
- Raw comments and individual records remain on the servers
- Published files are snapshots and do not update automatically
  
