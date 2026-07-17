# GrowthSphere: Unified Business Analytics Platform

GrowthSphere is an end-to-end data, analytics and machine-learning platform that unifies customer, product, sales, marketing, digital-behaviour and operational data.

The project is designed as a realistic and reproducible platform rather than a collection of disconnected notebooks.

## Current status

| Stage | Description | Status |
|---|---|---|
| Stage 0 | Business case and architecture | Complete |
| Stage 1 | Development foundation | Complete |
| Stage 2 | Synthetic business data generator | Complete |
| Stage 3 | Batch ingestion framework | Next |

## Stage 2 datasets

The synthetic-data pipeline generates:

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

The data contains realistic business patterns while remaining entirely fictional.

## Implemented technology

The repository currently implements:

- Python 3.12
- Pydantic configuration
- YAML configuration
- NumPy random generation
- Faker synthetic identities
- Pandas data processing
- CSV output
- Parquet output through PyArrow
- Automated relational validation
- SHA-256 file metadata
- pytest
- Ruff
- mypy
- pre-commit
- Git and GitHub

Technologies in later architecture stages are not yet described as implemented.

## Generate the datasets

Activate the virtual environment:

```powershell
Set-Location "C:\MyDrive\growthsphere-analytics-platform"
.\.venv\Scripts\Activate.ps1