"""demo-api: a small HTTP service used as the demo workload for SentinelML.

It behaves normally by default. Faults (latency, HTTP 5xx, readiness loss, CPU
load) can be injected through configuration (ConfigMap) or at runtime through
the token-protected /chaos endpoint, so that abnormal behaviour can be produced
on demand and later detected by SentinelML.
"""

import hmac
import os
import random
import socket
import time

from fastapi import FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field

SERVICE = "demo-api"
VERSION = os.getenv("APP_VERSION", "dev")
POD = socket.gethostname()
CHAOS_TOKEN = os.getenv("CHAOS_TOKEN", "")

state = {
    "latency_ms": int(os.getenv("FAULT_LATENCY_MS", "0")),
    "error_rate": float(os.getenv("FAULT_ERROR_RATE", "0")),
    "ready": True,
}

app = FastAPI(title=SERVICE, version=VERSION)


class ChaosSettings(BaseModel):
    latency_ms: int | None = Field(default=None, ge=0, le=10_000)
    error_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    ready: bool | None = None


@app.get("/")
def root() -> dict:
    """Main endpoint. Subject to injected latency and errors."""
    if state["latency_ms"]:
        time.sleep(state["latency_ms"] / 1000)
    if random.random() < state["error_rate"]:
        raise HTTPException(status_code=500, detail="injected error")
    return {"service": SERVICE, "version": VERSION, "pod": POD}


@app.get("/healthz")
def healthz() -> dict:
    """Liveness: the process is running and can serve HTTP."""
    return {"status": "ok"}


@app.get("/readyz")
def readyz() -> dict:
    """Readiness: the pod is willing to receive traffic."""
    if not state["ready"]:
        raise HTTPException(status_code=503, detail="not ready")
    return {"status": "ready"}


@app.get("/work")
def work(cpu_ms: int = Query(default=100, ge=0, le=2_000)) -> dict:
    """Burn CPU for cpu_ms milliseconds to simulate a CPU-heavy request."""
    deadline = time.perf_counter() + cpu_ms / 1000
    iterations = 0
    while time.perf_counter() < deadline:
        iterations += 1
    return {"cpu_ms": cpu_ms, "iterations": iterations, "pod": POD}


@app.get("/chaos")
def get_chaos() -> dict:
    """Current fault-injection settings of this pod."""
    return {"pod": POD, **state}


@app.post("/chaos")
def set_chaos(
    settings: ChaosSettings,
    x_chaos_token: str = Header(default=""),
) -> dict:
    """Change fault-injection settings of this pod at runtime (token required)."""
    if not CHAOS_TOKEN:
        raise HTTPException(status_code=403, detail="chaos endpoint disabled")
    if not hmac.compare_digest(x_chaos_token, CHAOS_TOKEN):
        raise HTTPException(status_code=401, detail="invalid chaos token")
    state.update(settings.model_dump(exclude_none=True))
    return {"pod": POD, **state}
