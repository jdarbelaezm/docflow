"""REST API.

Run:  uvicorn docflow.api:app --reload
Docs: http://localhost:8000/docs
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from .extractor import ExtractionError, extract
from .llm import LLMClient, OpenAICompatibleClient
from .loaders import SUPPORTED, load_text
from .schemas import SCHEMAS, get_schema

load_dotenv()
app = FastAPI(title="docflow", version="0.1.0", description="Extract structured data from documents with LLMs")


def get_llm() -> LLMClient:
    return OpenAICompatibleClient()


class TextRequest(BaseModel):
    schema_name: str
    text: str


class ExtractResponse(BaseModel):
    schema_name: str
    attempts: int
    data: dict


@app.get("/schemas")
def list_schemas() -> dict:
    return {name: model.model_json_schema() for name, model in SCHEMAS.items()}


@app.post("/extract/text", response_model=ExtractResponse)
def extract_text(req: TextRequest, llm: LLMClient = Depends(get_llm)):
    return _run(req.text, req.schema_name, llm)


@app.post("/extract/file", response_model=ExtractResponse)
async def extract_file(
    schema_name: str = Form(...),
    file: UploadFile = File(...),
    llm: LLMClient = Depends(get_llm),
):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in SUPPORTED:
        raise HTTPException(400, f"Unsupported file type '{suffix}'")
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        text = load_text(tmp_path)
    finally:
        Path(tmp_path).unlink(missing_ok=True)
    return _run(text, schema_name, llm)


def _run(text: str, schema_name: str, llm: LLMClient) -> ExtractResponse:
    try:
        schema = get_schema(schema_name)
    except ValueError as e:
        raise HTTPException(400, str(e))
    try:
        result = extract(text, schema, llm)
    except ExtractionError as e:
        raise HTTPException(422, str(e))
    return ExtractResponse(schema_name=schema_name, attempts=result.attempts, data=result.data.model_dump(mode="json"))
