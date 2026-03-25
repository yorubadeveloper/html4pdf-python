"""Tests for the html4pdf Python SDK."""

from __future__ import annotations

import base64
import json
import tempfile
from pathlib import Path

import httpx
import pytest
import respx

from html4pdf import (
    AsyncClient,
    AuthenticationError,
    Client,
    ContractData,
    ContractParty,
    ContractSignature,
    ContractTerm,
    GenerationError,
    Html4PdfError,
    InsufficientCreditsError,
    InvalidRequestError,
    InvoiceData,
    InvoiceItem,
    Margins,
    PDFMetadata,
    PDFOptions,
    PDFResult,
    RateLimitError,
    ReceiptData,
    ReceiptItem,
    TemplateRequest,
    WebhookPayload,
)

# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

API_KEY = "test-api-key-123"
BASE_URL = "https://api.html4pdf.com"
FAKE_PDF = b"%PDF-1.4 fake pdf content"
FAKE_PDF_B64 = base64.b64encode(FAKE_PDF).decode()


def _json_response(
    pdf_b64: str = FAKE_PDF_B64,
    credits_remaining: int = 9,
    metadata: dict | None = None,
) -> dict:
    return {
        "success": True,
        "pdf": pdf_b64,
        "creditsRemaining": credits_remaining,
        "metadata": metadata or {"fileSize": len(FAKE_PDF), "processingTime": 1.23},
    }


# ---------------------------------------------------------------------------
# Types tests
# ---------------------------------------------------------------------------


class TestPDFOptions:
    def test_to_dict_empty(self):
        opts = PDFOptions()
        assert opts.to_dict() == {}

    def test_to_dict_full(self):
        opts = PDFOptions(
            format="A4",
            landscape=True,
            print_background=True,
            scale=1.5,
            width="210mm",
            height="297mm",
            margins=Margins(top="10px", right="20px", bottom="10px", left="20px"),
            wait_for_selector="#content",
            timeout=30000,
        )
        d = opts.to_dict()
        assert d["format"] == "A4"
        assert d["landscape"] is True
        assert d["printBackground"] is True
        assert d["scale"] == 1.5
        assert d["width"] == "210mm"
        assert d["height"] == "297mm"
        assert d["margins"] == {"top": "10px", "right": "20px", "bottom": "10px", "left": "20px"}
        assert d["waitForSelector"] == "#content"
        assert d["timeout"] == 30000

    def test_margins_partial(self):
        m = Margins(top="1in")
        assert m.to_dict() == {"top": "1in"}


class TestInvoiceData:
    def test_to_dict_minimal(self):
        invoice = InvoiceData(
            company_name="Acme",
            client_name="Client Co",
            invoice_number="INV-001",
            invoice_date="2026-01-01",
            items=[InvoiceItem("Widget", 2, 10.0, 20.0)],
            subtotal=20.0,
            total=20.0,
        )
        d = invoice.to_dict()
        assert d["type"] == "invoice"
        assert d["data"]["company"]["name"] == "Acme"
        assert d["data"]["client"]["name"] == "Client Co"
        assert d["data"]["invoice"]["number"] == "INV-001"
        assert len(d["data"]["items"]) == 1
        assert d["data"]["total"] == 20.0
        assert "theme" not in d

    def test_to_dict_full(self):
        invoice = InvoiceData(
            company_name="Acme",
            client_name="Client Co",
            invoice_number="INV-001",
            invoice_date="2026-01-01",
            items=[InvoiceItem("Widget", 2, 10.0, 20.0)],
            subtotal=20.0,
            total=22.0,
            company_email="hi@acme.com",
            client_email="client@co.com",
            due_date="2026-02-01",
            tax=2.0,
            discount=0.0,
            notes="Thank you!",
            primary_color="#2563eb",
        )
        d = invoice.to_dict()
        assert d["data"]["company"]["email"] == "hi@acme.com"
        assert d["data"]["invoice"]["dueDate"] == "2026-02-01"
        assert d["data"]["tax"] == 2.0
        assert d["theme"]["primaryColor"] == "#2563eb"


class TestReceiptData:
    def test_to_dict(self):
        receipt = ReceiptData(
            business_name="Coffee Shop",
            receipt_number="R-001",
            receipt_date="2026-03-15",
            items=[ReceiptItem("Latte", 4.50, 2, 9.00)],
            subtotal=9.0,
            total=9.72,
            tax=0.72,
            payment_method="Credit Card",
            primary_color="#16a34a",
        )
        d = receipt.to_dict()
        assert d["type"] == "receipt"
        assert d["data"]["business"]["name"] == "Coffee Shop"
        assert d["data"]["items"][0]["name"] == "Latte"
        assert d["data"]["paymentMethod"] == "Credit Card"
        assert d["theme"]["primaryColor"] == "#16a34a"


class TestContractData:
    def test_to_dict(self):
        contract = ContractData(
            title="Service Agreement",
            date="2026-06-01",
            parties=[
                ContractParty("Alice", title="CEO", company="Acme"),
                ContractParty("Bob", company="Client Co"),
            ],
            terms=[
                ContractTerm("Scope", "We do stuff."),
                ContractTerm("Payment", "You pay us."),
            ],
            signatures=[
                ContractSignature("Alice", title="CEO", date="2026-06-01"),
                ContractSignature("Bob", date="2026-06-01"),
            ],
            primary_color="#475569",
        )
        d = contract.to_dict()
        assert d["type"] == "contract"
        assert len(d["data"]["parties"]) == 2
        assert d["data"]["parties"][0]["company"] == "Acme"
        assert len(d["data"]["terms"]) == 2
        assert len(d["data"]["signatures"]) == 2
        assert d["theme"]["primaryColor"] == "#475569"


class TestTemplateRequest:
    def test_to_dict(self):
        t = TemplateRequest(
            type="invoice",
            data={"company": {"name": "Acme"}, "total": 100},
            theme={"primaryColor": "#000"},
        )
        d = t.to_dict()
        assert d["type"] == "invoice"
        assert d["data"]["company"]["name"] == "Acme"
        assert d["theme"]["primaryColor"] == "#000"


class TestPDFMetadata:
    def test_from_dict(self):
        meta = PDFMetadata.from_dict({"fileSize": 1024, "processingTime": 2.5, "source": "html"})
        assert meta.file_size == 1024
        assert meta.processing_time == 2.5
        assert meta.source == "html"


class TestWebhookPayload:
    def test_from_dict(self):
        wp = WebhookPayload.from_dict(
            {
                "success": True,
                "pdf": FAKE_PDF_B64,
                "creditsRemaining": 8,
                "metadata": {"fileSize": 100},
            }
        )
        assert wp.success is True
        assert wp.pdf == FAKE_PDF_B64
        assert wp.credits_remaining == 8
        assert wp.metadata is not None
        assert wp.metadata.file_size == 100


# ---------------------------------------------------------------------------
# PDFResult tests
# ---------------------------------------------------------------------------


class TestPDFResult:
    def test_from_json_response(self):
        result = PDFResult.from_json_response(_json_response())
        assert result.pdf_bytes == FAKE_PDF
        assert result.credits_remaining == 9
        assert result.metadata is not None
        assert result.metadata.file_size == len(FAKE_PDF)

    def test_from_binary_response(self):
        result = PDFResult.from_binary_response(FAKE_PDF, credits_remaining=8)
        assert result.pdf_bytes == FAKE_PDF
        assert result.credits_remaining == 8
        assert result.size == len(FAKE_PDF)

    def test_save(self):
        result = PDFResult(pdf_bytes=FAKE_PDF)
        with tempfile.TemporaryDirectory() as tmpdir:
            path = result.save(Path(tmpdir) / "test.pdf")
            assert path.exists()
            assert path.read_bytes() == FAKE_PDF

    def test_len_and_repr(self):
        result = PDFResult(pdf_bytes=FAKE_PDF, credits_remaining=5)
        assert len(result) == len(FAKE_PDF)
        assert "credits_remaining=5" in repr(result)


# ---------------------------------------------------------------------------
# Exception tests
# ---------------------------------------------------------------------------


class TestExceptions:
    def test_hierarchy(self):
        assert issubclass(AuthenticationError, Html4PdfError)
        assert issubclass(InsufficientCreditsError, Html4PdfError)
        assert issubclass(InvalidRequestError, Html4PdfError)
        assert issubclass(GenerationError, Html4PdfError)
        assert issubclass(RateLimitError, Html4PdfError)

    def test_status_codes(self):
        assert AuthenticationError().status_code == 401
        assert InsufficientCreditsError().status_code == 402
        assert InvalidRequestError().status_code == 400
        assert GenerationError().status_code == 500
        assert RateLimitError().status_code == 429

    def test_repr(self):
        e = AuthenticationError("bad key")
        assert "AuthenticationError" in repr(e)
        assert "bad key" in repr(e)


# ---------------------------------------------------------------------------
# Sync client tests
# ---------------------------------------------------------------------------


class TestClient:
    @respx.mock
    def test_from_html_base64(self):
        route = respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(200, json=_json_response())
        )
        with Client(API_KEY) as client:
            result = client.from_html("<h1>Hello</h1>")
        assert result.pdf_bytes == FAKE_PDF
        assert result.credits_remaining == 9
        assert route.called

        # Verify the request body
        req = route.calls[0].request
        body = json.loads(req.content)
        assert body["html"] == "<h1>Hello</h1>"
        assert "responseFormat" not in body

    @respx.mock
    def test_from_html_binary(self):
        route = respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(
                200,
                content=FAKE_PDF,
                headers={
                    "X-Credits-Charged": "1",
                    "X-Credits-Remaining": "9",
                    "Content-Type": "application/pdf",
                },
            )
        )
        with Client(API_KEY) as client:
            result = client.from_html("<h1>Hello</h1>", response_format="binary")
        assert result.pdf_bytes == FAKE_PDF
        assert result.credits_remaining == 9

        req = route.calls[0].request
        body = json.loads(req.content)
        assert body["responseFormat"] == "binary"

    @respx.mock
    def test_from_html_with_options(self):
        route = respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(200, json=_json_response())
        )
        opts = PDFOptions(format="A4", landscape=True, margins=Margins(top="1in"))
        with Client(API_KEY) as client:
            client.from_html("<p>Test</p>", options=opts)

        body = json.loads(route.calls[0].request.content)
        assert body["options"]["format"] == "A4"
        assert body["options"]["landscape"] is True
        assert body["options"]["margins"]["top"] == "1in"

    @respx.mock
    def test_from_url(self):
        route = respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(200, json=_json_response())
        )
        with Client(API_KEY) as client:
            result = client.from_url("https://example.com")
        body = json.loads(route.calls[0].request.content)
        assert body["url"] == "https://example.com"

    @respx.mock
    def test_from_template_invoice(self):
        route = respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(200, json=_json_response())
        )
        invoice = InvoiceData(
            company_name="Acme",
            client_name="Client",
            invoice_number="INV-001",
            invoice_date="2026-01-01",
            items=[InvoiceItem("Widget", 1, 10.0, 10.0)],
            subtotal=10.0,
            total=10.0,
        )
        with Client(API_KEY) as client:
            client.from_template(invoice)

        body = json.loads(route.calls[0].request.content)
        assert body["template"]["type"] == "invoice"
        assert body["template"]["data"]["company"]["name"] == "Acme"

    @respx.mock
    def test_from_template_dict(self):
        route = respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(200, json=_json_response())
        )
        with Client(API_KEY) as client:
            client.from_template({"type": "receipt", "data": {"total": 5}})

        body = json.loads(route.calls[0].request.content)
        assert body["template"]["type"] == "receipt"

    @respx.mock
    def test_webhook_param(self):
        route = respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(200, json=_json_response())
        )
        with Client(API_KEY) as client:
            client.from_html("<p>hi</p>", webhook=True)

        body = json.loads(route.calls[0].request.content)
        assert body["webhook"] is True

    @respx.mock
    def test_401_raises_authentication_error(self):
        respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(401, json={"error": "Invalid API key"})
        )
        with Client(API_KEY) as client:
            with pytest.raises(AuthenticationError) as exc_info:
                client.from_html("<h1>fail</h1>")
        assert "Invalid API key" in str(exc_info.value)

    @respx.mock
    def test_402_raises_insufficient_credits(self):
        respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(402, json={"error": "No credits"})
        )
        with Client(API_KEY) as client:
            with pytest.raises(InsufficientCreditsError):
                client.from_html("<h1>fail</h1>")

    @respx.mock
    def test_400_raises_invalid_request(self):
        respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(400, json={"error": "Missing input"})
        )
        with Client(API_KEY) as client:
            with pytest.raises(InvalidRequestError):
                client.from_html("<h1>fail</h1>")

    @respx.mock
    def test_429_raises_rate_limit(self):
        respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(429, json={"error": "Too many requests"})
        )
        with Client(API_KEY) as client:
            with pytest.raises(RateLimitError):
                client.from_html("<h1>fail</h1>")

    @respx.mock
    def test_500_raises_generation_error(self):
        respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(500, json={"error": "Server error"})
        )
        with Client(API_KEY) as client:
            with pytest.raises(GenerationError):
                client.from_html("<h1>fail</h1>")

    def test_no_input_raises_invalid_request(self):
        # This should raise before even making a request
        with Client(API_KEY) as client:
            with pytest.raises(InvalidRequestError, match="exactly one"):
                client.generate()

    def test_multiple_inputs_raises_invalid_request(self):
        with Client(API_KEY) as client:
            with pytest.raises(InvalidRequestError, match="exactly one"):
                client.generate(html="<p>hi</p>", url="https://example.com")

    @respx.mock
    def test_auth_header_sent(self):
        route = respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(200, json=_json_response())
        )
        with Client(API_KEY) as client:
            client.from_html("<p>hi</p>")

        req = route.calls[0].request
        assert req.headers["authorization"] == f"Bearer {API_KEY}"


# ---------------------------------------------------------------------------
# Async client tests
# ---------------------------------------------------------------------------


class TestAsyncClient:
    @respx.mock
    @pytest.mark.asyncio
    async def test_from_html_base64(self):
        respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(200, json=_json_response())
        )
        async with AsyncClient(API_KEY) as client:
            result = await client.from_html("<h1>Hello</h1>")
        assert result.pdf_bytes == FAKE_PDF
        assert result.credits_remaining == 9

    @respx.mock
    @pytest.mark.asyncio
    async def test_from_html_binary(self):
        respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(
                200,
                content=FAKE_PDF,
                headers={
                    "X-Credits-Charged": "1",
                    "X-Credits-Remaining": "9",
                },
            )
        )
        async with AsyncClient(API_KEY) as client:
            result = await client.from_html("<h1>Hello</h1>", response_format="binary")
        assert result.pdf_bytes == FAKE_PDF

    @respx.mock
    @pytest.mark.asyncio
    async def test_from_template_receipt(self):
        respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(200, json=_json_response())
        )
        receipt = ReceiptData(
            business_name="Shop",
            receipt_number="R-1",
            receipt_date="2026-01-01",
            items=[ReceiptItem("Coffee", 3.50)],
            subtotal=3.50,
            total=3.50,
        )
        async with AsyncClient(API_KEY) as client:
            result = await client.from_template(receipt)
        assert result.pdf_bytes == FAKE_PDF

    @respx.mock
    @pytest.mark.asyncio
    async def test_from_url(self):
        route = respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(200, json=_json_response())
        )
        async with AsyncClient(API_KEY) as client:
            await client.from_url("https://example.com")
        body = json.loads(route.calls[0].request.content)
        assert body["url"] == "https://example.com"

    @respx.mock
    @pytest.mark.asyncio
    async def test_401_raises_authentication_error(self):
        respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(401, json={"error": "Invalid API key"})
        )
        async with AsyncClient(API_KEY) as client:
            with pytest.raises(AuthenticationError):
                await client.from_html("<h1>fail</h1>")

    @respx.mock
    @pytest.mark.asyncio
    async def test_500_raises_generation_error(self):
        respx.post(f"{BASE_URL}/generate-pdf").mock(
            return_value=httpx.Response(500, json={"error": "Server error"})
        )
        async with AsyncClient(API_KEY) as client:
            with pytest.raises(GenerationError):
                await client.from_html("<h1>fail</h1>")
