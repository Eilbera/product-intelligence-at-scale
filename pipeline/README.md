# Processing pipeline

This directory contains code retrieved from the completed production jobs. It includes the real inference prompts and processing logic, not illustrative examples.

| Directory | Purpose |
|---|---|
| `brand_matching/` | Brand worker, candidate router, checkpoint loader, fused normalization, BF16 three-answer head, initializer and supervisor |
| `sentiment/` | Sentiment worker, supervisor, checkpoint loader, normalization and five-label rubric |
| `distributed_processing/` | Range-assignment adapters, GPU-window scheduler, export and import code |
| `reporting/` | Archived signed-score aggregation code |

## Execution requirements

These are **production snapshots, not a standalone installer**. Workers write checkpoints and can launch GPU inference; supervisors loop. Opening the workbook or aggregate data does not require running them.

The publication layout differs from deployment. Relative imports and file lookups have deliberately not been rewritten. On the servers, catalog, manifest, selected inputs and the associated worker lived together. Here the catalog is in `../catalog/` and deployment evidence in `../provenance/`. Reconstruct the deployment layout or adapt paths in a separate working copy before execution; do not treat this layout as directly runnable.

The scripts refer to the original `/home/baby/elephant-category-pilot/` layout. They require the external `qev` decision engine, compatible Transformers/PyTorch, CUDA/FlashInfer/CUTLASS, the published checkpoint and private input databases. Those dependencies, weights and private inputs are not bundled.

The brand worker verifies frozen hashes, including the intentionally omitted `selected-ids.json`. Its manifest is historical evidence, not a list of files fully distributed here. The distributed adapters expect the shared frozen worker in their deployment directory.

Sentiment production used `SENTIMENT_MODE=full`; otherwise the worker defaults to pilot mode. Historical neutral reprocessing requires the existing `ownership_revision` table and `effective_result` view. The package does not recreate that historical database state.

The reporting script reads `effective_result` and joins a separate archived vote database. Its published aggregate output is `../results/sentiment_by_brand_category.json`; the private databases remain on the servers.

Some source comments retain earlier development wording, such as routing or six-answer pilot comments. The actual worker logic and current five-label rubric govern the final run. Code has not been rewritten merely to clean up these historical comments.

See [provenance](../provenance/README.md) for original-host mapping, hashes and the one publication redaction.
