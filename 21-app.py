"""Minimal agent-style chat service: FastAPI + session memory in Redis (in-memory fallback).

The "agent" is a rule-based stub so the service runs without any model key.
Replace `agent_reply` with a real LLM or LangGraph call.
"""
import json
import os
import time
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

SESSION_TTL = int(os.getenv("SESSION_TTL_SECONDS", "1800"))
MAX_TURNS = 20


class MemoryStore:
    """Dict store with expiry, same interface as the Redis one."""

    def __init__(self):
        self.d = {}

    def get(self, key):
        v = self.d.get(key)
        if not v or v[1] < time.time():
            self.d.pop(key, None)
            return None
        return v[0]

    def set(self, key, value, ttl):
        self.d[key] = (value, time.time() + ttl)

    def ping(self):
        return "memory"


class RedisStore:
    def __init__(self, url):
        import redis
        self.r = redis.Redis.from_url(url, decode_responses=True)

    def get(self, key):
        return self.r.get(key)

    def set(self, key, value, ttl):
        self.r.set(key, value, ex=ttl)

    def ping(self):
        self.r.ping()
        return "redis"


def make_store():
    url = os.getenv("REDIS_URL")
    if url:
        try:
            s = RedisStore(url)
            s.ping()
            return s
        except Exception:
            pass
    return MemoryStore()


store = make_store()
app = FastAPI(title="fastapi-agent-service")


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = None


def agent_reply(history, message):
    text = message.lower()
    if "name" in text and "my" in text:
        for turn in reversed(history):
            if turn["role"] == "user" and "my name is" in turn["text"].lower():
                return "You told me your name is " + turn["text"].lower().split("my name is")[1].strip(" .!").title() + "."
        return "You haven't told me your name yet."
    return f"You said: {message}. This is turn {len(history) // 2 + 1} of our session."


@app.get("/healthz")
def healthz():
    return {"status": "ok", "store": store.ping()}


@app.post("/chat")
def chat(body: ChatIn):
    sid = body.session_id or uuid.uuid4().hex
    raw = store.get(f"session:{sid}")
    history = json.loads(raw) if raw else []
    reply = agent_reply(history, body.message)
    history += [{"role": "user", "text": body.message}, {"role": "agent", "text": reply}]
    store.set(f"session:{sid}", json.dumps(history[-MAX_TURNS * 2:]), SESSION_TTL)
    return {"session_id": sid, "reply": reply, "turns": len(history) // 2}


@app.get("/sessions/{sid}")
def get_session(sid: str):
    raw = store.get(f"session:{sid}")
    if raw is None:
        raise HTTPException(404, "session not found or expired")
    return {"session_id": sid, "history": json.loads(raw)}
