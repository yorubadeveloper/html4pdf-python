"""html4pdf — Official Python SDK for the html4pdf API.

A simple, privacy-first HTML to PDF generation API.

Usage:
    from html4pdf import Client

    client = Client("your-api-key")
    result = client.from_html("<h1>Hello World</h1>")
    result.save("output.pdf")

Async usage:
    from html4pdf import AsyncClient

    async with AsyncClient("your-api-key") as client:
        result = await client.from_html("<h1>Hello World</h1>")
        result.save("output.pdf")
"""

from html4pdf._client import AsyncClient, Client
from html4pdf._exceptions import (
    AuthenticationError,
    GenerationError,
    Html4PdfError,
    InsufficientCreditsError,
    InvalidRequestError,
    RateLimitError,
)
from html4pdf._result import PDFResult
from html4pdf._types import (
    ContractData,
    ContractParty,
    ContractSignature,
    ContractTerm,
    InvoiceData,
    InvoiceItem,
    Margins,
    PDFMetadata,
    PDFOptions,
    ReceiptData,
    ReceiptItem,
    TemplateRequest,
    WebhookPayload,
)

__version__ = "0.1.0"

__all__ = [
    # Clients
    "Client",
    "AsyncClient",
    # Result
    "PDFResult",
    # Exceptions
    "Html4PdfError",
    "AuthenticationError",
    "InsufficientCreditsError",
    "InvalidRequestError",
    "GenerationError",
    "RateLimitError",
    # Types — PDF options
    "PDFOptions",
    "Margins",
    "PDFMetadata",
    # Types — Templates
    "TemplateRequest",
    "InvoiceData",
    "InvoiceItem",
    "ReceiptData",
    "ReceiptItem",
    "ContractData",
    "ContractParty",
    "ContractTerm",
    "ContractSignature",
    # Types — Webhook
    "WebhookPayload",
]
