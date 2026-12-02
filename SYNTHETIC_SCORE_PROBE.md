# Synthetic Weighted-Score Probe

This branch is an isolated deployment diagnostic. It replaces the normal
pipeline entry point and schema, and is not intended for merge into `main`.

The probe uses bundled synthetic text fixtures to validate:

- repository and schema discovery;
- DSL2 process submission;
- process-container startup;
- deterministic weighted-score aggregation;
- output publication; and
- SHA-256-bound input provenance.

Run locally with Docker:

```bash
nextflow run . -profile docker
```

A passing run publishes `synthetic-score-probe/aggregated_scores.txt` and
`synthetic-score-probe/provenance.json` under the configured output directory.
The aggregate contains three synthetic rows with `SUM` values `-0.5`, `0.25`,
and `1`, each with `DENOM=2`.

This is an infrastructure probe. It does not validate real-world genotype
matching, ancestry adjustment, or scientific interpretation.
