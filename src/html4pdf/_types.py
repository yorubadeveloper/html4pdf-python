"""Typed dataclasses for html4pdf API requests and responses."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional


# ---------------------------------------------------------------------------
# PDF options
# ---------------------------------------------------------------------------

@dataclass
class Margins:
    """Page margins for the generated PDF.

    Values can include units: px, in, cm, mm. Defaults to px if omitted.
    """

    top: Optional[str] = None
    right: Optional[str] = None
    bottom: Optional[str] = None
    left: Optional[str] = None

    def to_dict(self) -> Dict[str, str]:
        d: Dict[str, str] = {}
        if self.top is not None:
            d["top"] = self.top
        if self.right is not None:
            d["right"] = self.right
        if self.bottom is not None:
            d["bottom"] = self.bottom
        if self.left is not None:
            d["left"] = self.left
        return d


PageFormat = Literal["A3", "A4", "A5", "Letter", "Legal", "Tabloid"]


@dataclass
class PDFOptions:
    """Rendering and layout options for PDF generation.

    Attributes:
        format: Page size — A3, A4, A5, Letter, Legal, or Tabloid.
        landscape: If True, render in landscape orientation.
        print_background: If True, include background graphics.
        scale: Scale of the webpage rendering (0.1 – 2.0).
        width: Override page width (e.g. "210mm").
        height: Override page height (e.g. "297mm").
        margins: Page margins.
        wait_for_selector: CSS selector to wait for before rendering.
        timeout: Maximum wait time in milliseconds for page load.
    """

    format: Optional[PageFormat] = None
    landscape: Optional[bool] = None
    print_background: Optional[bool] = None
    scale: Optional[float] = None
    width: Optional[str] = None
    height: Optional[str] = None
    margins: Optional[Margins] = None
    wait_for_selector: Optional[str] = None
    timeout: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {}
        if self.format is not None:
            d["format"] = self.format
        if self.landscape is not None:
            d["landscape"] = self.landscape
        if self.print_background is not None:
            d["printBackground"] = self.print_background
        if self.scale is not None:
            d["scale"] = self.scale
        if self.width is not None:
            d["width"] = self.width
        if self.height is not None:
            d["height"] = self.height
        if self.margins is not None:
            d["margins"] = self.margins.to_dict()
        if self.wait_for_selector is not None:
            d["waitForSelector"] = self.wait_for_selector
        if self.timeout is not None:
            d["timeout"] = self.timeout
        return d


# ---------------------------------------------------------------------------
# Response metadata
# ---------------------------------------------------------------------------

@dataclass
class PDFMetadata:
    """Metadata returned alongside a generated PDF."""

    file_size: Optional[int] = None
    processing_time: Optional[float] = None
    source: Optional[str] = None
    format: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PDFMetadata":
        return cls(
            file_size=data.get("fileSize") or data.get("file_size"),
            processing_time=data.get("processingTime") or data.get("processing_time"),
            source=data.get("source"),
            format=data.get("format"),
        )


# ---------------------------------------------------------------------------
# Invoice template types
# ---------------------------------------------------------------------------

@dataclass
class InvoiceItem:
    """A single line item on an invoice."""

    description: str
    quantity: int
    rate: float
    amount: float


@dataclass
class InvoiceData:
    """Data for the invoice template.

    Required fields: company.name, client.name, invoice.number, invoice.date,
    items, subtotal, total.
    """

    # Company info
    company_name: str
    client_name: str

    # Invoice info
    invoice_number: str
    invoice_date: str
    items: List[InvoiceItem]
    subtotal: float
    total: float

    # Optional company info
    company_email: Optional[str] = None
    company_phone: Optional[str] = None
    company_address: Optional[str] = None
    company_logo: Optional[str] = None

    # Optional client info
    client_email: Optional[str] = None
    client_phone: Optional[str] = None
    client_address: Optional[str] = None

    # Optional invoice info
    due_date: Optional[str] = None
    tax: Optional[float] = None
    discount: Optional[float] = None
    notes: Optional[str] = None

    # Theme
    primary_color: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        company: Dict[str, Any] = {"name": self.company_name}
        if self.company_email:
            company["email"] = self.company_email
        if self.company_phone:
            company["phone"] = self.company_phone
        if self.company_address:
            company["address"] = self.company_address
        if self.company_logo:
            company["logo"] = self.company_logo

        client: Dict[str, Any] = {"name": self.client_name}
        if self.client_email:
            client["email"] = self.client_email
        if self.client_phone:
            client["phone"] = self.client_phone
        if self.client_address:
            client["address"] = self.client_address

        invoice: Dict[str, Any] = {
            "number": self.invoice_number,
            "date": self.invoice_date,
        }
        if self.due_date:
            invoice["dueDate"] = self.due_date

        items = [
            {
                "description": item.description,
                "quantity": item.quantity,
                "rate": item.rate,
                "amount": item.amount,
            }
            for item in self.items
        ]

        data: Dict[str, Any] = {
            "company": company,
            "client": client,
            "invoice": invoice,
            "items": items,
            "subtotal": self.subtotal,
            "total": self.total,
        }

        if self.tax is not None:
            data["tax"] = self.tax
        if self.discount is not None:
            data["discount"] = self.discount
        if self.notes:
            data["notes"] = self.notes

        result: Dict[str, Any] = {
            "type": "invoice",
            "data": data,
        }
        if self.primary_color:
            result["theme"] = {"primaryColor": self.primary_color}

        return result


# ---------------------------------------------------------------------------
# Receipt template types
# ---------------------------------------------------------------------------

@dataclass
class ReceiptItem:
    """A single line item on a receipt."""

    name: str
    price: float
    quantity: int = 1
    total: Optional[float] = None


@dataclass
class ReceiptData:
    """Data for the receipt template.

    Required fields: business.name, receipt.number, receipt.date,
    items, subtotal, total.
    """

    # Business info
    business_name: str

    # Receipt info
    receipt_number: str
    receipt_date: str
    items: List[ReceiptItem]
    subtotal: float
    total: float

    # Optional business info
    business_email: Optional[str] = None
    business_phone: Optional[str] = None
    business_address: Optional[str] = None
    business_logo: Optional[str] = None

    # Optional receipt info
    payment_method: Optional[str] = None
    tax: Optional[float] = None
    footer: Optional[str] = None

    # Theme
    primary_color: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        business: Dict[str, Any] = {"name": self.business_name}
        if self.business_email:
            business["email"] = self.business_email
        if self.business_phone:
            business["phone"] = self.business_phone
        if self.business_address:
            business["address"] = self.business_address
        if self.business_logo:
            business["logo"] = self.business_logo

        receipt: Dict[str, Any] = {
            "number": self.receipt_number,
            "date": self.receipt_date,
        }

        items = [
            {
                "name": item.name,
                "price": item.price,
                "quantity": item.quantity,
                **({"total": item.total} if item.total is not None else {}),
            }
            for item in self.items
        ]

        data: Dict[str, Any] = {
            "business": business,
            "receipt": receipt,
            "items": items,
            "subtotal": self.subtotal,
            "total": self.total,
        }

        if self.payment_method:
            data["paymentMethod"] = self.payment_method
        if self.tax is not None:
            data["tax"] = self.tax
        if self.footer:
            data["footer"] = self.footer

        result: Dict[str, Any] = {
            "type": "receipt",
            "data": data,
        }
        if self.primary_color:
            result["theme"] = {"primaryColor": self.primary_color}

        return result


# ---------------------------------------------------------------------------
# Contract template types
# ---------------------------------------------------------------------------

@dataclass
class ContractParty:
    """A party to a contract."""

    name: str
    title: Optional[str] = None
    company: Optional[str] = None
    address: Optional[str] = None


@dataclass
class ContractTerm:
    """A term/clause in a contract."""

    title: str
    content: str


@dataclass
class ContractSignature:
    """A signature block on a contract."""

    name: str
    title: Optional[str] = None
    date: Optional[str] = None


@dataclass
class ContractData:
    """Data for the contract template.

    Required fields: title, date, parties, terms.
    """

    title: str
    date: str
    parties: List[ContractParty]
    terms: List[ContractTerm]

    # Optional
    signatures: Optional[List[ContractSignature]] = None

    # Theme
    primary_color: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        parties = [
            {
                "name": p.name,
                **({"title": p.title} if p.title else {}),
                **({"company": p.company} if p.company else {}),
                **({"address": p.address} if p.address else {}),
            }
            for p in self.parties
        ]

        terms = [{"title": t.title, "content": t.content} for t in self.terms]

        data: Dict[str, Any] = {
            "title": self.title,
            "date": self.date,
            "parties": parties,
            "terms": terms,
        }

        if self.signatures:
            data["signatures"] = [
                {
                    "name": s.name,
                    **({"title": s.title} if s.title else {}),
                    **({"date": s.date} if s.date else {}),
                }
                for s in self.signatures
            ]

        result: Dict[str, Any] = {
            "type": "contract",
            "data": data,
        }
        if self.primary_color:
            result["theme"] = {"primaryColor": self.primary_color}

        return result


# ---------------------------------------------------------------------------
# Template request (generic wrapper)
# ---------------------------------------------------------------------------

@dataclass
class TemplateRequest:
    """Generic template request — use InvoiceData / ReceiptData / ContractData
    for typed convenience, or pass a raw dict here.
    """

    type: Literal["invoice", "receipt", "contract"]
    data: Dict[str, Any]
    theme: Optional[Dict[str, str]] = None

    def to_dict(self) -> Dict[str, Any]:
        result: Dict[str, Any] = {
            "type": self.type,
            "data": self.data,
        }
        if self.theme:
            result["theme"] = self.theme
        return result


# ---------------------------------------------------------------------------
# Webhook payload
# ---------------------------------------------------------------------------

@dataclass
class WebhookPayload:
    """Parsed webhook payload received from html4pdf."""

    success: bool
    pdf: Optional[str] = None  # Base64 encoded PDF
    credits_remaining: Optional[int] = None
    metadata: Optional[PDFMetadata] = None
    error: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WebhookPayload":
        meta = data.get("metadata")
        return cls(
            success=data.get("success", False),
            pdf=data.get("pdf"),
            credits_remaining=data.get("creditsRemaining"),
            metadata=PDFMetadata.from_dict(meta) if meta else None,
            error=data.get("error"),
        )
