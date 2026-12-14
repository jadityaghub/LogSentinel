"""Ingestion sub-package — parsers, normalizers, and loaders."""

from app.ingestion.normalizer import normalize_message
from app.ingestion.parsers import parse_apache_log, parse_hdfs_log
from app.ingestion.pipeline import ingest_file, ingest_lines

__all__ = [
    "ingest_file",
    "ingest_lines",
    "normalize_message",
    "parse_apache_log",
    "parse_hdfs_log",
]
