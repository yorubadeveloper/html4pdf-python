"""PDFResult — wraps the generated PDF bytes and metadata."""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any, Dict, Optional, Union

from html4pdf._types import PDFMetadata


class PDFResult:
    """Result of a PDF generation request.

    Attributes:
        pdf_bytes: Raw PDF file content as bytes.
        credits_remaining: Number of API credits remaining.
        metadata: Optional metadata about the generated PDF.
    """

    def __init__(
        self,
        pdf_bytes: bytes,
        credits_remaining: Optional[int] = None,
        metadata: Optional[PDFMetadata] = None,
    ) -> None:
        self.pdf_bytes = pdf_bytes
        self.credits_remaining = credits_remaining
        self.metadata = metadata

    @classmethod
    def from_json_response(cls, data: Dict[str, Any]) -> "PDFResult":
        """Create a PDFResult from a JSON API response with Base64-encoded PDF."""
        pdf_b64 = data.get("pdf", "")
        pdf_bytes = base64.b64decode(pdf_b64)
        meta = data.get("metadata")
        return cls(
            pdf_bytes=pdf_bytes,
            credits_remaining=data.get("creditsRemaining"),
            metadata=PDFMetadata.from_dict(meta) if meta else None,
        )

    @classmethod
    def from_binary_response(
        cls,
        content: bytes,
        credits_charged: Optional[int] = None,
        credits_remaining: Optional[int] = None,
    ) -> "PDFResult":
        """Create a PDFResult from a binary API response."""
        return cls(
            pdf_bytes=content,
            credits_remaining=credits_remaining,
            metadata=PDFMetadata(file_size=len(content)),
        )

    def save(self, path: Union[str, Path]) -> Path:
        """Write the PDF to a file.

        Args:
            path: File path to write the PDF to.

        Returns:
            The resolved Path object.
        """
        p = Path(path)
        p.write_bytes(self.pdf_bytes)
        return p

    @property
    def size(self) -> int:
        """Size of the PDF in bytes."""
        return len(self.pdf_bytes)

    def __repr__(self) -> str:
        return (
            f"PDFResult(size={self.size}, "
            f"credits_remaining={self.credits_remaining})"
        )

    def __len__(self) -> int:
        return self.size
