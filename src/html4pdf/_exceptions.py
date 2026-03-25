"""Exception hierarchy for the html4pdf SDK."""

from __future__ import annotations


class Html4PdfError(Exception):
    """Base exception for all html4pdf errors."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(message)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(message={self.message!r}, status_code={self.status_code})"


class AuthenticationError(Html4PdfError):
    """Raised when the API key is invalid or missing (HTTP 401)."""

    def __init__(self, message: str = "Invalid or missing API key") -> None:
        super().__init__(message, status_code=401)


class InsufficientCreditsError(Html4PdfError):
    """Raised when the account has insufficient credits (HTTP 402)."""

    def __init__(self, message: str = "Insufficient credits") -> None:
        super().__init__(message, status_code=402)


class InvalidRequestError(Html4PdfError):
    """Raised when the request is malformed or missing required fields (HTTP 400)."""

    def __init__(self, message: str = "Invalid request") -> None:
        super().__init__(message, status_code=400)


class RateLimitError(Html4PdfError):
    """Raised when the rate limit is exceeded (HTTP 429)."""

    def __init__(self, message: str = "Rate limit exceeded") -> None:
        super().__init__(message, status_code=429)


class GenerationError(Html4PdfError):
    """Raised when PDF generation fails on the server (HTTP 500)."""

    def __init__(self, message: str = "PDF generation failed") -> None:
        super().__init__(message, status_code=500)
