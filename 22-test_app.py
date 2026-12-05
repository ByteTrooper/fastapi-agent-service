from fastapi.testclient import TestClient
import app as appmod

client = TestClient(appmod.app)


def test_health():
    assert client.get("/healthz").json()["status"] == "ok"


def test_session_memory_across_turns():
    r1 = client.post("/chat", json={"message": "my name is asha"}).json()
    sid = r1["session_id"]
    r2 = client.post("/chat", json={"message": "what is my name?", "session_id": sid}).json()
    assert "Asha" in r2["reply"] and r2["turns"] == 2
    assert len(client.get(f"/sessions/{sid}").json()["history"]) == 4


def test_validation_and_missing_session():
    assert client.post("/chat", json={"message": ""}).status_code == 422
    assert client.get("/sessions/nope").status_code == 404


def test_expiry():
    s = appmod.MemoryStore()
    s.set("k", "v", ttl=-1)
    assert s.get("k") is None
