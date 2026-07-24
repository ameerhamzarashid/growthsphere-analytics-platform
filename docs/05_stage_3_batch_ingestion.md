# Stage 3 — Batch Ingestion Framework

## Objective

Stage 3 ingests the Stage 2 synthetic source files into a traceable raw landing zone.

The framework supports CSV and Parquet sources, minimum schema validation, SHA-256 duplicate detection, atomic file landing, incremental reruns, run manifests and a persistent DuckDB audit store.

## Data flow

```text
Stage 2 source files
        |
        v
Source discovery
        |
        v
SHA-256 duplicate check
        |
        v
Minimum schema and primary-key validation
        |
        v
Atomic copy into partitioned raw landing zone
        |
        +----------------------+
        |                      |
        v                      v
DuckDB audit record      JSON run manifest