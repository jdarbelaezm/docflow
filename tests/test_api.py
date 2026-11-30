import json

from fastapi.testclient import TestClient

from docflow.api import app, get_llm


class FakeLLM:
    def complete_json(self, messages):
        return json.dumps(
            {"category": "account", "priority": "medium", "sentiment": "neutral",
             "summary": "Cannot log in after password change", "language": "es"}
        )


app.dependency_overrides[get_llm] = lambda: FakeLLM()
client = TestClient(app)


def test_list_schemas():
    assert set(client.get("/schemas").json()) == {"invoice", "ticket"}


def test_extract_text():
    r = client.post("/extract/text", json={"schema_name": "ticket", "text": "no puedo entrar"})
    assert r.status_code == 200
    assert r.json()["data"]["category"] == "account"


def test_extract_file():
    with open("samples/tickets/login_issue.txt", "rb") as f:
        r = client.post("/extract/file", data={"schema_name": "ticket"}, files={"file": ("login.txt", f)})
    assert r.status_code == 200


def test_unknown_schema():
    assert client.post("/extract/text", json={"schema_name": "nope", "text": "x"}).status_code == 400
