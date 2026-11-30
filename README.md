# docflow

**Turn messy documents into clean, validated, structured data with LLMs.**

docflow reads invoices, receipts, emails and support chats (`.txt`, `.eml`, `.pdf`), uses a large language model to extract the fields you care about, **validates them against a strict schema**, and stores the results in SQLite, ready to export to CSV/Excel.

It works with **OpenAI, Google Gemini, Groq, or a fully local model through Ollama**. You can run it for free.

!\[python](https://img.shields.io/badge/python-3.10+-blue) !\[tests](https://img.shields.io/badge/tests-passing-brightgreen) !\[license](https://img.shields.io/badge/license-MIT-lightgrey)

\---

## Why

Businesses lose hours copying data by hand from emails and PDFs into spreadsheets. LLMs can read those documents, but their raw output isn't reliable enough to feed into a system. docflow closes that gap:

* **Schema-first:** every result is a typed Pydantic model. If the LLM returns a wrong type or misses a required field, the result is rejected.
* **Self-correcting:** validation errors go back to the model, and it retries automatically.
* **Provider-agnostic:** you switch models with one environment variable.
* **Multilingual:** handles Spanish and English documents (for example, Colombian invoices with `$116.620 COP` → `116620`).

## Example

Input (`samples/tickets/refund\_request.eml`):

```
Subject: Charged twice for order #A-55812 - need refund ASAP
I placed order #A-55812 last Friday and my card was charged TWICE ($189.99 each)...
```

Output:

```json
✓ login_issue.txt (1 attempt)
{
  "customer_name": "Andrés G.",
  "customer_email": null,
  "category": "account",
  "priority": "medium",
  "sentiment": "neutral",
  "summary": "The customer cannot log into their account because the password is reported as incorrect immediately after changing it.",
  "order_or_account_id": "andres.g92",
  "requested_action": "Help reset the account password.",
  "language": "es"
}
✓ refund_request.eml (1 attempt)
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

Done: 2 extracted, 0 failed → docflow.db
```
*Real output from `gemini-4-hydrogen`.**Real output from `gemini-4-hydrogen`.*

## How it works

```mermaid
flowchart LR
    A\[.txt / .eml / .pdf] --> B\[Loader]
    B --> C\[Prompt + JSON Schema]
    C --> D\[LLM]
    D --> E{Pydantic validation}
    E -- valid --> F\[(SQLite)]
    E -- errors --> C
    F --> G\[CSV export]
    F -.-> H\[REST API]
```

## Quick start

```bash
git clone https://github.com/jdarbelaezm/docflow.git
cd docflow
python -m venv .venv \&\& source .venv/bin/activate   # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env   # then add one API key (or use Ollama)
```

### Pick a provider

|Provider|Cost|Setup|
|-|-|-|
|`gemini`|Free tier|Get a key at Google AI Studio → `GEMINI\_API\_KEY`|
|`groq`|Free tier|Get a key at console.groq.com → `GROQ\_API\_KEY`|
|`ollama`|Free, runs locally|Install Ollama, then `ollama pull llama3.1`|
|`openai`|Pay per use|`OPENAI\_API\_KEY`|

### CLI

```bash
# Extract all invoices in a folder
python -m docflow process samples/invoices --schema invoice -v

# Triage support emails/chats
python -m docflow process samples/tickets --schema ticket --provider groq

# Export to CSV (opens in Excel / Google Sheets)
python -m docflow export --schema invoice --out invoices.csv
```

### REST API

```bash
uvicorn docflow.api:app --reload
# Interactive docs at http://localhost:8000/docs
```

|Method|Endpoint|Description|
|-|-|-|
|`GET`|`/schemas`|Lists available schemas and their JSON Schema|
|`POST`|`/extract/text`|`{"schema\_name": "ticket", "text": "..."}`|
|`POST`|`/extract/file`|multipart upload: `schema\_name` + `file`|

## Adding a new document type

Define a Pydantic model in `docflow/schemas.py` and register it:

```python
class Resume(BaseModel):
    full\_name: str
    email: Optional\[str] = None
    skills: list\[str] = \[]
    years\_experience: Optional\[float] = None

SCHEMAS\["resume"] = Resume
```

That's it. The CLI and the API pick it up automatically.

## Tests

```bash
pytest
```

The tests use a fake LLM, so they run offline and without API keys. They cover validation, the self-correction loop, file loading, storage and the API.

## Project structure

```
docflow/
├── schemas.py     # Pydantic models (Invoice, SupportTicket)
├── llm.py         # OpenAI-compatible client for all providers
├── extractor.py   # prompt → LLM → validate → retry loop
├── loaders.py     # .txt / .eml / .pdf → text
├── storage.py     # SQLite + CSV export
├── cli.py         # command-line interface
└── api.py         # FastAPI service
```

## Roadmap

* \[ ] Watch a folder / Gmail inbox and process new documents automatically
* \[ ] Confidence scores and a human-review queue for uncertain fields
* \[ ] Streamlit UI for uploading and reviewing results
* \[ ] Docker image + deployment
* \[ ] Accuracy benchmark comparing providers

## License

MIT

