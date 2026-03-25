"""Sync and async HTTP clients for the html4pdf API."""

from __future__ import annotations

from typing import Any, Dict, Literal, Optional, Union

import httpx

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
    InvoiceData,
    PDFOptions,
    ReceiptData,
    TemplateRequest,
)

_BASE_URL = "https://api.html4pdf.com"
_GENERATE_PATH = "/generate-pdf"

ResponseFormat = Literal["base64", "binary"]


def _build_headers(api_key: str) -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }


def _build_body(
    *,
    html: Optional[str] = None,
    url: Optional[str] = None,
    template: Optional[
        Union[InvoiceData, ReceiptData, ContractData, TemplateRequest, Dict[str, Any]]
    ] = None,
    options: Optional[Union[PDFOptions, Dict[str, Any]]] = None,
    response_format: ResponseFormat = "base64",
    webhook: Optional[bool] = None,
) -> Dict[str, Any]:
    # Validate exactly one input
    inputs = sum(x is not None for x in (html, url, template))
    if inputs == 0:
        raise InvalidRequestError("Must provide exactly one of: html, url, or template")
    if inputs > 1:
        raise InvalidRequestError("Must provide exactly one of: html, url, or template")

    body: Dict[str, Any] = {}

    if html is not None:
        body["html"] = html
    elif url is not None:
        body["url"] = url
    elif template is not None:
        if isinstance(template, dict):
            body["template"] = template
        elif isinstance(template, (InvoiceData, ReceiptData, ContractData, TemplateRequest)):
            body["template"] = template.to_dict()
        else:
            raise InvalidRequestError(
                "template must be InvoiceData, ReceiptData, ContractData, "
                "TemplateRequest, or a dict"
            )

    if response_format == "binary":
        body["responseFormat"] = "binary"

    if options is not None:
        if isinstance(options, PDFOptions):
            opts = options.to_dict()
        else:
            opts = options
        if opts:
            body["options"] = opts

    if webhook is not None:
        body["webhook"] = webhook

    return body


def _raise_for_status(response: httpx.Response) -> None:
    """Raise a typed exception based on the HTTP status code."""
    if response.status_code < 400:
        return

    # Try to extract error message from JSON body
    message = ""
    try:
        data = response.json()
        message = data.get("error", data.get("message", ""))
    except Exception:
        message = response.text or ""

    status = response.status_code
    if status == 401:
        raise AuthenticationError(message or "Invalid or missing API key")
    elif status == 402:
        raise InsufficientCreditsError(message or "Insufficient credits")
    elif status == 400:
        raise InvalidRequestError(message or "Invalid request")
    elif status == 429:
        raise RateLimitError(message or "Rate limit exceeded")
    elif status >= 500:
        raise GenerationError(message or "PDF generation failed")
    else:
        raise Html4PdfError(message or f"HTTP {status}", status_code=status)


def _parse_result(response: httpx.Response, response_format: ResponseFormat) -> PDFResult:
    """Parse an httpx response into a PDFResult."""
    if response_format == "binary":
        credits_charged_str = response.headers.get("X-Credits-Charged")
        credits_remaining_str = response.headers.get("X-Credits-Remaining")
        return PDFResult.from_binary_response(
            content=response.content,
            credits_charged=int(credits_charged_str) if credits_charged_str else None,
            credits_remaining=int(credits_remaining_str) if credits_remaining_str else None,
        )
    else:
        data = response.json()
        return PDFResult.from_json_response(data)


# ---------------------------------------------------------------------------
# Sync client
# ---------------------------------------------------------------------------


class Client:
    """Synchronous client for the html4pdf API.

    Usage:
        client = Client("your-api-key")
        result = client.from_html("<h1>Hello</h1>")
        result.save("hello.pdf")

    As a context manager:
        with Client("your-api-key") as client:
            result = client.from_html("<h1>Hello</h1>")
            result.save("hello.pdf")
    """

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = _BASE_URL,
        timeout: float = 60.0,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(
            base_url=self.base_url,
            headers=_build_headers(api_key),
            timeout=timeout,
        )

    def __enter__(self) -> "Client":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._client.close()

    def generate(
        self,
        *,
        html: Optional[str] = None,
        url: Optional[str] = None,
        template: Optional[
            Union[InvoiceData, ReceiptData, ContractData, TemplateRequest, Dict[str, Any]]
        ] = None,
        options: Optional[Union[PDFOptions, Dict[str, Any]]] = None,
        response_format: ResponseFormat = "base64",
        webhook: Optional[bool] = None,
    ) -> PDFResult:
        """Generate a PDF using the html4pdf API.

        You must provide exactly one of: html, url, or template.

        Args:
            html: Raw HTML string to convert.
            url: Public URL to convert.
            template: Template data (InvoiceData, ReceiptData, ContractData,
                       TemplateRequest, or a raw dict).
            options: PDF rendering options.
            response_format: "base64" (default) or "binary".
            webhook: Force webhook delivery (True), force sync (False),
                     or use dashboard default (None).

        Returns:
            PDFResult with the generated PDF bytes and metadata.
        """
        body = _build_body(
            html=html,
            url=url,
            template=template,
            options=options,
            response_format=response_format,
            webhook=webhook,
        )
        response = self._client.post(_GENERATE_PATH, json=body)
        _raise_for_status(response)
        return _parse_result(response, response_format)

    def from_html(
        self,
        html: str,
        *,
        options: Optional[Union[PDFOptions, Dict[str, Any]]] = None,
        response_format: ResponseFormat = "base64",
        webhook: Optional[bool] = None,
    ) -> PDFResult:
        """Generate a PDF from raw HTML.

        Args:
            html: HTML string to convert.
            options: PDF rendering options.
            response_format: "base64" or "binary".
            webhook: Force async/sync delivery.

        Returns:
            PDFResult with the generated PDF.
        """
        return self.generate(
            html=html,
            options=options,
            response_format=response_format,
            webhook=webhook,
        )

    def from_url(
        self,
        url: str,
        *,
        options: Optional[Union[PDFOptions, Dict[str, Any]]] = None,
        webhook: Optional[bool] = None,
    ) -> PDFResult:
        """Generate a PDF from a public URL.

        Note: URL conversion typically requires a configured webhook and
        costs 2 credits.

        Args:
            url: Public URL to convert.
            options: PDF rendering options.
            webhook: Force async/sync delivery.

        Returns:
            PDFResult with the generated PDF (or acknowledgment for webhook).
        """
        return self.generate(
            url=url,
            options=options,
            webhook=webhook,
        )

    def from_template(
        self,
        template: Union[InvoiceData, ReceiptData, ContractData, TemplateRequest, Dict[str, Any]],
        *,
        options: Optional[Union[PDFOptions, Dict[str, Any]]] = None,
        response_format: ResponseFormat = "base64",
        webhook: Optional[bool] = None,
    ) -> PDFResult:
        """Generate a PDF from a template.

        Args:
            template: Template data. Use InvoiceData, ReceiptData, or
                       ContractData for typed convenience.
            options: PDF rendering options.
            response_format: "base64" or "binary".
            webhook: Force async/sync delivery.

        Returns:
            PDFResult with the generated PDF.
        """
        return self.generate(
            template=template,
            options=options,
            response_format=response_format,
            webhook=webhook,
        )


# ---------------------------------------------------------------------------
# Async client
# ---------------------------------------------------------------------------


class AsyncClient:
    """Asynchronous client for the html4pdf API.

    Usage:
        async with AsyncClient("your-api-key") as client:
            result = await client.from_html("<h1>Hello</h1>")
            result.save("hello.pdf")
    """

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = _BASE_URL,
        timeout: float = 60.0,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers=_build_headers(api_key),
            timeout=timeout,
        )

    async def __aenter__(self) -> "AsyncClient":
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()

    async def generate(
        self,
        *,
        html: Optional[str] = None,
        url: Optional[str] = None,
        template: Optional[
            Union[InvoiceData, ReceiptData, ContractData, TemplateRequest, Dict[str, Any]]
        ] = None,
        options: Optional[Union[PDFOptions, Dict[str, Any]]] = None,
        response_format: ResponseFormat = "base64",
        webhook: Optional[bool] = None,
    ) -> PDFResult:
        """Generate a PDF using the html4pdf API (async).

        See Client.generate() for full documentation.
        """
        body = _build_body(
            html=html,
            url=url,
            template=template,
            options=options,
            response_format=response_format,
            webhook=webhook,
        )
        response = await self._client.post(_GENERATE_PATH, json=body)
        _raise_for_status(response)
        return _parse_result(response, response_format)

    async def from_html(
        self,
        html: str,
        *,
        options: Optional[Union[PDFOptions, Dict[str, Any]]] = None,
        response_format: ResponseFormat = "base64",
        webhook: Optional[bool] = None,
    ) -> PDFResult:
        """Generate a PDF from raw HTML (async).

        See Client.from_html() for full documentation.
        """
        return await self.generate(
            html=html,
            options=options,
            response_format=response_format,
            webhook=webhook,
        )

    async def from_url(
        self,
        url: str,
        *,
        options: Optional[Union[PDFOptions, Dict[str, Any]]] = None,
        webhook: Optional[bool] = None,
    ) -> PDFResult:
        """Generate a PDF from a public URL (async).

        See Client.from_url() for full documentation.
        """
        return await self.generate(
            url=url,
            options=options,
            webhook=webhook,
        )

    async def from_template(
        self,
        template: Union[InvoiceData, ReceiptData, ContractData, TemplateRequest, Dict[str, Any]],
        *,
        options: Optional[Union[PDFOptions, Dict[str, Any]]] = None,
        response_format: ResponseFormat = "base64",
        webhook: Optional[bool] = None,
    ) -> PDFResult:
        """Generate a PDF from a template (async).

        See Client.from_template() for full documentation.
        """
        return await self.generate(
            template=template,
            options=options,
            response_format=response_format,
            webhook=webhook,
        )
