"""Top-level extraction dispatcher — chooses an extractor based on file type."""
from __future__ import annotations

from pathlib import Path
from typing import Dict

from app.core.exceptions import UnsupportedFileError
from app.services.extractors import (
    BaseExtractor, CSVExtractor, ExtractionResult, ImageExtractor, PDFExtractor,
)
from app.utils.file_utils import get_extension


_REGISTRY: Dict[str, BaseExtractor] = {
    "pdf": PDFExtractor(),
    "csv": CSVExtractor(),
    "png": ImageExtractor(),
    "jpg": ImageExtractor(),
    "jpeg": ImageExtractor(),
}


def get_extractor_for(filename: str) -> BaseExtractor:
    ext = get_extension(filename)
    if ext not in _REGISTRY:
        raise UnsupportedFileError(f"No extractor available for '.{ext}'")
    return _REGISTRY[ext]


def extract_from_file(file_path: Path) -> ExtractionResult:
    extractor = get_extractor_for(file_path.name)
    return extractor.extract(file_path)
