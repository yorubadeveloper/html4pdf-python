# html4pdf

Official Python SDK for the [html4pdf](https://www.html4pdf.com) API — a simple, privacy-first HTML to PDF generation service.

## Installation

```bash
pip install html4pdf
```

## Quick Start

```python
from html4pdf import Client

client = Client("your-api-key")
result = client.from_html("<h1>Hello World</h1>")
result.save("hello.pdf")
```

## Features

- **Sync + Async clients** — `Client` for synchronous code, `AsyncClient` for async/await
- **Three input modes** — raw HTML, public URL, or built-in templates (invoice, receipt, contract)
- **Two output formats** — Base64 JSON response or direct binary PDF
- **Typed dataclasses** — `InvoiceData`, `ReceiptData`, `ContractData` with full IDE autocomplete
- **`result.save("file.pdf")`** — one-line file saving
- **Proper exception hierarchy** — catch `AuthenticationError`, `InsufficientCreditsError`, etc.
- **Context manager support** — `with Client(...) as client:` / `async with AsyncClient(...) as client:`
- **Single dependency** — only `httpx`

## Usage

### HTML to PDF

```python
from html4pdf import Client, PDFOptions, Margins

client = Client("your-api-key")

# Basic
result = client.from_html("<h1>Hello World</h1>")
result.save("hello.pdf")

# With options
result = client.from_html(
    "<h1>Styled PDF</h1>",
    options=PDFOptions(
        format="A4",
        landscape=True,
        print_background=True,
        margins=Margins(top="1in", bottom="1in"),
    ),
)
result.save("styled.pdf")

# Binary response (skip Base64 overhead)
result = client.from_html("<h1>Fast</h1>", response_format="binary")
result.save("fast.pdf")
```

### URL to PDF

```python
# URL conversion uses webhook delivery and costs 2 credits
result = client.from_url("https://example.com")
```

### Invoice Template

```python
from html4pdf import Client, InvoiceData, InvoiceItem

client = Client("your-api-key")

invoice = InvoiceData(
    company_name="Acme Corp",
    client_name="Client LLC",
    invoice_number="INV-001",
    invoice_date="2026-01-15",
    items=[
        InvoiceItem(description="Web Development", quantity=40, rate=150.0, amount=6000.0),
        InvoiceItem(description="Design", quantity=10, rate=120.0, amount=1200.0),
    ],
    subtotal=7200.0,
    tax=648.0,
    total=7848.0,
    company_email="billing@acme.com",
    due_date="2026-02-15",
    notes="Payment due within 30 days.",
    primary_color="#2563eb",
)

result = client.from_template(invoice)
result.save("invoice.pdf")
```

### Receipt Template

```python
from html4pdf import Client, ReceiptData, ReceiptItem

client = Client("your-api-key")

receipt = ReceiptData(
    business_name="Coffee Shop",
    receipt_number="R-1042",
    receipt_date="2026-03-15",
    items=[
        ReceiptItem(name="Latte", price=4.50, quantity=2, total=9.00),
        ReceiptItem(name="Croissant", price=3.00, quantity=1, total=3.00),
    ],
    subtotal=12.00,
    tax=0.96,
    total=12.96,
    payment_method="Credit Card",
    primary_color="#16a34a",
)

result = client.from_template(receipt)
result.save("receipt.pdf")
```

### Contract Template

```python
from html4pdf import (
    Client, ContractData, ContractParty, ContractTerm, ContractSignature
)

client = Client("your-api-key")

contract = ContractData(
    title="Service Agreement",
    date="2026-06-01",
    parties=[
        ContractParty(name="Acme Corp", title="Provider", company="Acme Corp"),
        ContractParty(name="Client LLC", title="Client", company="Client LLC"),
    ],
    terms=[
        ContractTerm(title="Scope of Work", content="Provider will deliver..."),
        ContractTerm(title="Payment Terms", content="Client will pay..."),
    ],
    signatures=[
        ContractSignature(name="Jane Doe", title="CEO", date="2026-06-01"),
        ContractSignature(name="John Smith", title="CTO", date="2026-06-01"),
    ],
    primary_color="#475569",
)

result = client.from_template(contract)
result.save("contract.pdf")
```

### Async Usage

```python
import asyncio
from html4pdf import AsyncClient

async def main():
    async with AsyncClient("your-api-key") as client:
        result = await client.from_html("<h1>Async PDF</h1>")
        result.save("async.pdf")
        print(f"Credits remaining: {result.credits_remaining}")

asyncio.run(main())
```

### Webhook Delivery

```python
# Force async webhook delivery for HTML
result = client.from_html("<h1>Hello</h1>", webhook=True)

# URL conversion always uses webhooks
result = client.from_url("https://example.com")
```

### Using Raw Dicts

```python
# You can bypass typed dataclasses and pass raw dicts
result = client.generate(
    template={
        "type": "invoice",
        "data": {"company": {"name": "Acme"}, "total": 100},
        "theme": {"primaryColor": "#2563eb"},
    }
)
```

## Error Handling

```python
from html4pdf import (
    Client,
    Html4PdfError,
    AuthenticationError,
    InsufficientCreditsError,
    InvalidRequestError,
    GenerationError,
    RateLimitError,
)

client = Client("your-api-key")

try:
    result = client.from_html("<h1>Hello</h1>")
    result.save("output.pdf")
except AuthenticationError:
    print("Invalid API key")
except InsufficientCreditsError:
    print("Buy more credits at html4pdf.com")
except InvalidRequestError as e:
    print(f"Bad request: {e.message}")
except RateLimitError:
    print("Slow down — rate limit exceeded")
except GenerationError:
    print("Server failed to generate PDF")
except Html4PdfError as e:
    print(f"Unexpected error (HTTP {e.status_code}): {e.message}")
```

## PDFResult Properties

```python
result = client.from_html("<h1>Hello</h1>")

result.pdf_bytes          # Raw PDF bytes
result.size               # Size in bytes (also via len(result))
result.credits_remaining  # Credits remaining after this request
result.metadata           # PDFMetadata (file_size, processing_time, etc.)
result.save("out.pdf")    # Write to file, returns Path
```

## API Reference

### Client / AsyncClient

| Method | Description |
|---|---|
| `from_html(html, *, options, response_format, webhook)` | Convert raw HTML to PDF |
| `from_url(url, *, options, webhook)` | Convert a public URL to PDF |
| `from_template(template, *, options, response_format, webhook)` | Generate PDF from a template |
| `generate(*, html, url, template, options, response_format, webhook)` | Low-level method accepting any input |
| `close()` | Close the underlying HTTP client |

### PDFOptions

| Field | Type | Description |
|---|---|---|
| `format` | `A3 \| A4 \| A5 \| Letter \| Legal \| Tabloid` | Page size |
| `landscape` | `bool` | Landscape orientation |
| `print_background` | `bool` | Include background graphics |
| `scale` | `float` | Rendering scale (0.1–2.0) |
| `width` / `height` | `str` | Custom dimensions (e.g. `"210mm"`) |
| `margins` | `Margins` | Page margins with `top`, `right`, `bottom`, `left` |
| `wait_for_selector` | `str` | CSS selector to wait for before rendering |
| `timeout` | `int` | Max wait time in ms |

## Credits

| Operation | Cost |
|---|---|
| HTML (sync) | 1 credit |
| HTML (webhook) | 2 credits |
| URL conversion | 2 credits |
| Templates | Same as HTML |

New accounts get **10 free credits**. Credits never expire.

## Links

- [html4pdf Documentation](https://www.html4pdf.com/docs)
- [API Reference](https://www.html4pdf.com/docs/api-reference)
- [GitHub](https://github.com/yorubadeveloper/html4pdf-python)

## License

MIT
