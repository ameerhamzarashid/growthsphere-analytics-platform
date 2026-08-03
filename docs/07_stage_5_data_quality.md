# Stage 5 — Data Validation and Contracts

## Objective

Stage 5 validates the latest Stage 3 raw batch files before warehouse loading.

## Validation layers

1. Source discovery
2. Required-column contracts
3. Required-value and primary-key checks
4. Numeric, datetime, boolean and domain checks
5. Foreign-key integrity
6. Order, payment and refund reconciliation
7. JSON quality reporting

## Source

```text
data/raw/batch/<table>/ingestion_date=<date>/run_id=<run>/<table>.parquet
```

The newest landed file for each configured table is validated.

## Report

```text
data/interim/data_quality_reports/
├── data_quality_<run_id>.json
└── latest.json
```

## Command

```powershell
python -m growthsphere.data_quality `
    --config config/data_quality.yaml
```

A failed contract returns a non-zero process exit code.

## Complete verification

```powershell
.\scripts\run_data_quality.ps1
```