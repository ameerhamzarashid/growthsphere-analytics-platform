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
| Stage 4 | Kafka streaming ingestion | Complete |
| Stage 5 | Data validation and contracts | Next |

## Implemented platform capabilities

GrowthSphere currently provides:

- Deterministic synthetic business data
- CSV and Parquet output
- Relational and financial source validation
- Idempotent batch ingestion
- Partitioned raw landing storage
- DuckDB ingestion auditing
- Apache Kafka event streaming
- Versioned event envelopes
- Customer, order and website event producers
- Topic-aware payload validation
- Manual consumer offset commits
- JSONL streaming sinks
- Dead-letter handling
- Local offset checkpoint snapshots
- Automated tests and code-quality checks

## Stage 4 topics

| Event stream | Kafka topic |
|---|---|
| Customer snapshots | `growthsphere.customer-events.v1` |
| Orders | `growthsphere.order-events.v1` |
| Website interactions | `growthsphere.website-events.v1` |
| Invalid events | `growthsphere.dead-letter.v1` |

## Implemented technology

- Python 3.12
- Pydantic
- YAML
- NumPy
- Faker
- Pandas
- PyArrow
- CSV and Parquet
- DuckDB
- Apache Kafka
- Confluent Kafka Python client
- Docker Compose
- JSON and JSONL
- SHA-256 checksums
- pytest
- Ruff
- mypy
- pre-commit
- Git and GitHub

Technologies from later stages are not described as implemented until their stages have been completed and tested.

## Run the complete Stage 4 workflow

```powershell
Set-Location "C:\MyDrive\growthsphere-analytics-platform"
.\.venv\Scripts\Activate.ps1
.\scripts\run_kafka_streaming.ps1