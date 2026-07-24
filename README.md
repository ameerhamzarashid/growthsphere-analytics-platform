# GrowthSphere: Unified Business Analytics Platform

GrowthSphere is an end-to-end data, analytics and machine-learning platform that unifies customer, product, sales, marketing, digital-behaviour and operational data.

The project is developed as a staged, reproducible platform rather than a collection of disconnected notebooks.

## Current status

| Stage | Description | Status |
|---|---|---|
| Stage 0 | Business case and architecture | Complete |
| Stage 1 | Development foundation | Complete |
| Stage 2 | Synthetic business data generator | Complete |
| Stage 3 | Batch ingestion framework | Complete |
| Stage 4 | Kafka streaming ingestion | Next |

## Stage 2 datasets

The synthetic-data generator creates:

- Customers
- Products and services
- Marketing campaigns
- Orders
- Order items
- Payments
- Returns
- Website sessions
- Digital events
- Subscriptions
- Customer-support cases
- Loyalty activities

## Stage 3 capabilities

The batch-ingestion framework provides:

- CSV and Parquet source ingestion
- Configurable table discovery
- Required-column validation
- Primary-key validation
- SHA-256 duplicate detection
- Incremental reruns
- Atomic file landing
- Partitioned raw storage
- Per-run JSON manifests
- DuckDB ingestion auditing
- Structured success, skip and failure results

## Implemented technology

The repository currently implements:

- Python 3.12
- Pydantic and YAML configuration
- NumPy and Faker data generation
- Pandas data processing
- CSV and Parquet
- PyArrow
- DuckDB
- SHA-256 metadata
- pytest
- Ruff
- mypy
- pre-commit
- Git and GitHub

Technologies from later stages are not described as implemented until their own stages are completed and tested.

## Generate the Stage 2 sources

```powershell
Set-Location "C:\MyDrive\growthsphere-analytics-platform"
.\.venv\Scripts\Activate.ps1

python -m growthsphere.data_generation `
    --config config/data_generation.yaml