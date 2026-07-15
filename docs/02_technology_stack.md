# GrowthSphere Technology Stack

## Important implementation rule

The technologies in this document represent the target architecture.

They must not be described as implemented until:

1. A genuine project use case has been created.
2. The technology has been installed or configured.
3. The implementation has been executed.
4. Tests or verification evidence exist.
5. Reproduction instructions have been documented.

## 1. Programming and scripting

- Python
- SQL
- Bash
- YAML
- DAX

Python and SQL will be the main project languages.

## 2. Data analysis

- Pandas
- NumPy
- Polars
- SciPy
- Statsmodels
- Jupyter
- DuckDB

Pandas will provide familiar dataframe processing.

Polars will be used for selected performance comparisons.

DuckDB will provide lightweight local analytical processing.

## 3. Databases and storage

- PostgreSQL
- DuckDB
- Redis
- Parquet
- Amazon S3
- Delta Lake

PostgreSQL will be the primary analytical warehouse.

DuckDB will support local development.

Amazon S3 and Delta Lake will support the cloud lakehouse architecture.

Redis will support low-latency features, caching and predictions.

## 4. Data engineering

- PySpark
- Delta Lake
- Databricks
- dbt
- Apache Airflow
- Apache Kafka
- Pandera
- Great Expectations
- OpenLineage

These technologies will support:

- Batch processing
- Streaming processing
- Data validation
- Pipeline scheduling
- SQL transformations
- Data lineage
- Scalable feature engineering

## 5. Machine learning

- Scikit-learn
- XGBoost
- LightGBM
- CatBoost
- SHAP
- Optuna
- Lifetimes
- EconML
- Statsmodels

Possible modelling areas include:

- Segmentation
- Churn
- Customer lifetime value
- Purchase propensity
- Recommendations
- Uplift modelling
- Forecasting
- Anomaly detection

Deep learning will only be introduced when it provides a meaningful comparison or supports a genuine sequence-modelling use case.

## 6. MLOps

- MLflow
- Feast
- Redis
- Evidently
- DVC
- Optuna
- Docker
- Kubernetes
- GitHub Actions

The MLOps layer will eventually support:

- Experiment tracking
- Hyperparameter optimisation
- Model versioning
- Feature versioning
- Dataset versioning
- Model registration
- Drift detection
- Reproducible training
- Batch inference
- Online inference

## 7. APIs and applications

### Backend

- FastAPI
- Pydantic
- SQLAlchemy
- Alembic
- Uvicorn

### Applications and reporting

- Streamlit
- Plotly
- Power BI
- DAX
- Power Query

FastAPI will provide API services.

Streamlit will provide an operational application.

Power BI will provide executive reporting.

## 8. Containerisation

- Docker
- Docker Compose
- Multi-stage Docker builds
- Container health checks
- Persistent volumes
- Container networking

Docker Compose will be used before introducing Kubernetes.

## 9. Kubernetes

- Kubernetes
- Minikube or kind
- Amazon EKS
- Helm
- ConfigMaps
- Secrets
- Ingress
- Horizontal Pod Autoscaler
- Persistent volumes
- Readiness probes
- Liveness probes
- Resource limits
- Role-based access control

Kubernetes will be used to deploy genuine project services such as:

- FastAPI
- Streamlit
- Model inference
- Redis
- MLflow
- Monitoring components
- Scheduled jobs

## 10. Cloud platform

AWS will be the primary cloud platform.

Planned services include:

- Amazon S3
- AWS Glue
- Amazon Athena
- Amazon RDS
- Amazon ECR
- Amazon EKS
- AWS Lambda
- AWS Secrets Manager
- AWS IAM
- Amazon CloudWatch
- AWS Budgets

## 11. Infrastructure as code

- Terraform
- Helm
- Optional AWS CloudFormation comparison

Terraform will eventually provision:

- Networking
- Storage
- Databases
- Container registries
- Kubernetes infrastructure
- Monitoring resources
- IAM resources
- Cost alerts

## 12. CI/CD and GitOps

- Git
- GitHub
- GitHub Actions
- Argo CD
- pre-commit
- Ruff
- mypy
- pytest
- Trivy
- Dependabot

The future pipeline will include:

- Formatting checks
- Linting
- Type checking
- Unit tests
- Integration tests
- Data tests
- API tests
- Docker builds
- Security scans
- Terraform validation
- Kubernetes validation
- Automated deployments

## 13. Monitoring and observability

- Prometheus
- Grafana
- Evidently
- OpenTelemetry
- Amazon CloudWatch
- Structured Python logging

Monitoring will cover:

- Infrastructure
- Containers
- Kubernetes
- APIs
- Pipelines
- Data quality
- Models
- Business metrics

## 14. Security and governance

The project will demonstrate:

- AWS IAM
- Kubernetes RBAC
- Secrets management
- Encryption concepts
- PII masking
- Role-based access
- Audit logging
- Data-retention rules
- Model cards
- Dataset documentation
- Data contracts
- GDPR-oriented controls

Real credentials must never be committed to Git.