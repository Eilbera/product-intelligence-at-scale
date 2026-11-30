# Provenance and deployment evidence

The original machines were internally named Spark5 (primary brand inference) and Spark6 (sentiment plus a temporary brand shard). Those names remain in historical code and metadata where changing them would misrepresent the original deployment. They are not required concepts for navigating this repository.

- `brand_matching/`: frozen brand manifest, selection summary and completion record.
- `sentiment/`: sentiment deployment and ownership-rule recovery/backfill records.
- `verification.json`: final aggregate reconciliation and audit evidence.
- `artifact_manifest.json`: original server hashes and published hashes for code, catalog and deployment artifacts. Paths point to the reorganized publication files; original publication paths are retained for traceability.

The original server manifests refer to private inputs that are intentionally absent. They describe the deployed files, not the new publication folder layout. Root `SHA256SUMS` verifies the files actually published here.

One literal historical pilot comment ID was removed from the sentiment worker publication copy. This disables selection of that specific pilot example without changing production full-mode logic. Its original and published hashes are recorded separately. All other moved code files retain their bytes.

The duplicate server `latest.json` was removed after confirming it matches the final aggregate report except for its generation timestamp. The authoritative report is `../results/sentiment_by_brand_category.json`.

Raw comments, context, per-record predictions and judgments, selected comment IDs, databases and model weights remain on the processing servers.
