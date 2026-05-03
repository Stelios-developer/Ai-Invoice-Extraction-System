"""Strategy pattern base class for invoice extractors."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List


@dataclass
class ExtractionResult:
    """Container for one or more extracted invoice payloads.

    Some sources (CSV) yield many invoices; PDFs/images yield one. The
    extractor pipeline is uniform either way.
    """
    invoices: List[Dict[str, Any]] = field(default_factory=list)
    method: str = "unknown"
    file_type: str = "unknown"
    confidence_score: float = 0.0
    errors: List[str] = field(default_factory=list)


class BaseExtractor(ABC):
    """All concrete extractors must implement `extract()`."""

    method: str = "base"

    @abstractmethod
    def extract(self, file_path: Path) -> ExtractionResult:
        """Extract one or more invoice payloads from `file_path`."""

    @staticmethod
    def empty_result(method: str, file_type: str, error: str) -> ExtractionResult:
        return ExtractionResult(
            invoices=[],
            method=method,
            file_type=file_type,
            confidence_score=0.0,
            errors=[error],
        )
