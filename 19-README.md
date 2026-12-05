# fastapi-agent-service

A small, deployable skeleton for a chat agent service: FastAPI, per-session memory with expiry in Redis (falls back to in-process memory when Redis is not configured), Docker, Compose, Kubernetes manifests and a load test script.

The "agent" is a rule-based stub so it runs with no API key. Swap `agent_reply` in `app.py` for a real LLM or LangGraph call.

## Endpoints

- `POST /chat` with `{"message": "...", "session_id": null}` returns the reply and a session id
- `GET /sessions/{id}` returns the stored history (404 after expiry)
- `GET /healthz` reports which store is active (used by the probes)

## Run

```bash
pip install -r requirements.txt
uvicorn app:app --reload                    # in-memory sessions
docker compose up --build                   # API + Redis sessions
python load_test.py http://localhost:8000 8 50
python -m pytest -q
kubectl apply -f k8s.yaml                   # set your own image first
```

## Notes

- Tests cover the in-memory store only. The Redis path, Dockerfile and manifests are written to the usual pattern but are not exercised by the test suite.
- The in-memory store is per process, so use Redis when running more than one replica.
- No auth or rate limiting. Add both before exposing it.
