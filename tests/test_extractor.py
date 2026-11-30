"""Tests run without any API key: a FakeLLM returns scripted responses."""
import json

import pytest

from docflow.extractor import ExtractionError, extract
from docflow.loaders import load_text
from docflow.schemas import Invoice, SupportTicket
from docflow.storage import Store


class FakeLLM:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def complete_json(self, messages):
        self.calls.append(messages)
        return self.responses.pop(0)


VALID_INVOICE = {
    "invoice_number": "INV-2026-0417",
    "vendor": "ACME Cloud Services LLC",
    "customer": "Andes Logistics S.A.S.",
    "issue_date": "2026-11-03",
    "due_date": "2026-12-03",
    "currency": "USD",
    "items": [{"description": "Cloud hosting - Pro plan", "quantity": 1, "unit_price": 249, "total": 249}],
    "subtotal": 385.5,
    "tax": 30.84,
    "total": 416.34,
}


def test_valid_output_first_try():
    llm = FakeLLM([json.dumps(VALID_INVOICE)])
    result = extract("some invoice", Invoice, llm)
    assert result.attempts == 1
    assert result.data.total == 416.34
    assert str(result.data.issue_date) == "2026-11-03"


def test_schema_is_sent_in_system_prompt():
    llm = FakeLLM([json.dumps(VALID_INVOICE)])
    extract("x", Invoice, llm)
    assert '"invoice_number"' in llm.calls[0][0]["content"]


def test_self_correction_after_invalid_output():
    bad = {**VALID_INVOICE, "total": "four hundred"}  # wrong type
    llm = FakeLLM([json.dumps(bad), json.dumps(VALID_INVOICE)])
    result = extract("x", Invoice, llm)
    assert result.attempts == 2
    # The second call must include the validation error as feedback
    assert "did not match the schema" in llm.calls[1][-1]["content"]


def test_markdown_fences_are_stripped():
    llm = FakeLLM(["```json\n" + json.dumps(VALID_INVOICE) + "\n```"])
    assert extract("x", Invoice, llm).attempts == 1


def test_gives_up_after_max_retries():
    llm = FakeLLM(["not json"] * 3)
    with pytest.raises(ExtractionError):
        extract("x", Invoice, llm, max_retries=2)


def test_ticket_enum_validation():
    ticket = {"category": "billing", "priority": "urgent", "sentiment": "angry", "summary": "Double charge"}
    result = extract("x", SupportTicket, FakeLLM([json.dumps(ticket)]))
    assert result.data.priority.value == "urgent"


def test_load_email():
    text = load_text("samples/tickets/refund_request.eml")
    assert "Subject: Charged twice" in text
    assert "#A-55812" in text


def test_store_and_export(tmp_path):
    store = Store(tmp_path / "t.db")
    store.save("a.txt", "invoice", Invoice.model_validate(VALID_INVOICE), 1)
    out = tmp_path / "out.csv"
    assert store.export_csv("invoice", out) == 1
    header = out.read_text().splitlines()[0]
    assert header.startswith("source,")
    assert "total" in header
