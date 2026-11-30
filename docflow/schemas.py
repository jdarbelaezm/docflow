"""Pydantic schemas describing the structured data we want the LLM to extract.

Each schema is registered in SCHEMAS so the CLI/API can pick one by name.
To support a new document type, add a model here and register it.
"""
from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class LineItem(BaseModel):
    description: str = Field(description="What was sold or billed")
    quantity: float = Field(default=1, ge=0)
    unit_price: float = Field(ge=0, description="Price per unit")
    total: float = Field(ge=0, description="quantity * unit_price")


class Invoice(BaseModel):
    """An invoice or receipt."""

    invoice_number: Optional[str] = Field(default=None, description="Invoice/receipt ID")
    vendor: str = Field(description="Company or person issuing the invoice")
    customer: Optional[str] = Field(default=None, description="Who is being billed")
    issue_date: Optional[date] = Field(default=None, description="Date in ISO format YYYY-MM-DD")
    due_date: Optional[date] = Field(default=None, description="Date in ISO format YYYY-MM-DD")
    currency: str = Field(default="USD", description="ISO 4217 code, e.g. USD, COP, EUR")
    items: list[LineItem] = Field(default_factory=list)
    subtotal: Optional[float] = Field(default=None, ge=0)
    tax: Optional[float] = Field(default=None, ge=0)
    total: float = Field(ge=0, description="Grand total to pay")


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    urgent = "urgent"


class Category(str, Enum):
    billing = "billing"
    technical = "technical"
    account = "account"
    shipping = "shipping"
    other = "other"


class SupportTicket(BaseModel):
    """A customer support message (email or chat) triaged into a ticket."""

    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    category: Category
    priority: Priority = Field(description="urgent = money lost or service down right now")
    sentiment: str = Field(description="One of: positive, neutral, negative, angry")
    summary: str = Field(description="One-sentence summary of the problem, in English")
    order_or_account_id: Optional[str] = Field(default=None, description="Any order/account/transaction ID mentioned")
    requested_action: Optional[str] = Field(default=None, description="What the customer wants us to do")
    language: str = Field(default="en", description="ISO 639-1 code of the original message")


SCHEMAS: dict[str, type[BaseModel]] = {
    "invoice": Invoice,
    "ticket": SupportTicket,
}


def get_schema(name: str) -> type[BaseModel]:
    try:
        return SCHEMAS[name]
    except KeyError:
        raise ValueError(f"Unknown schema '{name}'. Available: {', '.join(SCHEMAS)}") from None
