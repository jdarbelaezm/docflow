# docflow

**Turn messy documents into clean, validated, structured data with LLMs.**

docflow reads invoices, receipts, emails and support chats (`.txt`, `.eml`, `.pdf`), uses a large language model to extract the fields you care about, **validates them against a strict schema**, and stores the results in SQLite, ready to export to CSV/Excel.

It works with **OpenAI, Google Gemini, Groq, or a fully local model through Ollama**. You can run it for free.

![python](https://img.shields.io/badge/python-3.10%2B-blue)
![tests](https://img.shields.io/badge/tests-passing-brightgreen)
![license](https://img.shields.io/badge/license-MIT-lightgrey)

---

## Why

Businesses lose hours copying data by hand from emails and PDFs into spreadsheets. LLMs can read those documents, but their raw output isn't reliable enough to feed into a system. docflow closes that gap:

- **Schema-first:** every result is a typed Pydantic model. If the LLM returns a wrong type or misses a required field, the result is rejected.
- **Self-correcting:** validation errors go back to the model, and it retries automatically.
- **Provider-agnostic:** you switch models with one environment variable.
- **Multilingual:** handles Spanish and English documents (for example, Colombian invoices with `$116.620 COP` → `116620`).

## Example

Input (`samples/tickets/refund_request.eml`):

```
Subject: Charged twice for order #A-55812 - need refund ASAP
I placed order #A-55812 last Friday and my card was charged TWICE ($189.99 each)...
```

Output:

```json
{
  "customer_name": "Sarah Mitchell",
  "customer_email": "sarah.mitchell@example.com",
  "category": "billing",
  "priority": "urgent",
  "sentiment": "angry",
  "summary": "The customer was charged twice for order A-55812 and needs the duplicate charge refunded immediately after receiving no response to a previous message.",
  "order_or_account_id": "A-55812",
  "requested_action": "Refund the duplicate charge today",
  "language": "en"
}
```

*Real output from `gemini-4-hydrogen`.*

## How it works

```mermaid
flowchart LR
    A[.txt / .eml / .pdf] --> B[Loader]
    B --> C[Prompt + JSON Schema]
    C --> D[LLM]
    D --> E{Pydantic validation}
    E -- valid --> F[(SQLite)]
    E -- errors --> C
    F --> G[CSV export]
    F -.-> H[REST API]
```

## Quick start

```bash
git clone https://github.com/jdarbelaezm/docflow.git
cd docflow
python -m venv .venv
.venv\Scripts
