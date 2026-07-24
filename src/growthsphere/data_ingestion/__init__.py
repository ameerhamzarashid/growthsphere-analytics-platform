"""Batch-ingestion framework for GrowthSphere."""

from growthsphere.data_ingestion.config import BatchIngestionConfig
from growthsphere.data_ingestion.ingestor import BatchIngestor

__all__ = ["BatchIngestionConfig", "BatchIngestor"]
