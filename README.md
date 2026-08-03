# GrowthSphere: Unified Business Analytics Platform

GrowthSphere is a staged data, analytics and machine-learning platform built around synthetic customer, product, sales, marketing and operational data.

## Current status

| Stage | Description | Status |
|---|---|---|
| Stage 0 | Business case and architecture | Complete |
| Stage 1 | Development foundation | Complete |
| Stage 2 | Synthetic business data generator | Complete |
| Stage 3 | Batch ingestion framework | Complete |
| Stage 4 | Kafka streaming ingestion | Complete |
| Stage 5 | Data validation and contracts | Complete |
| Stage 6 | Analytical warehouse and dimensional model | Next |

## Stage 5 capabilities

- Declarative contracts for 12 business tables
- Required-column and required-value validation
- Primary-key uniqueness checks
- Numeric, datetime, boolean and domain validation
- Foreign-key integrity checks
- Order-item reconciliation
- Order-total reconciliation
- Payment and refund reconciliation
- Machine-readable JSON reports
- Non-zero exit codes for failed validation

## Run Stage 5

```powershell
Set-Location "C:\MyDrive\growthsphere-analytics-platform"
.\.venv\Scripts\Activate.ps1
.\scripts\run_data_quality.ps1
```

## Quality report

```text
data/interim/data_quality_reports/latest.json
```

Generated data, reports, checkpoints and local databases are excluded from GitHub.

## Documentation

- `docs/00_business_case.md`
- `docs/01_solution_architecture.md`
- `docs/02_technology_stack.md`
- `docs/03_stage_1_foundation.md`
- `docs/04_stage_2_synthetic_data.md`
- `docs/05_stage_3_batch_ingestion.md`
- `docs/06_stage_4_kafka_streaming.md`
- `docs/07_stage_5_data_quality.md`

## Author

Ameer Hamza