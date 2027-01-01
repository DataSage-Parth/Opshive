"""Local, single-worker OpsHive command center."""
import asyncio
import json
import os
import secrets
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

load_dotenv()
ROOT = Path(__file__).resolve().parent
app = FastAPI(title="OpsHive", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/assets", StaticFiles(directory=ROOT / "frontend"), name="assets")
lock = asyncio.Lock()
session_token = secrets.token_urlsafe(32)


@app.middleware("http")
async def local_guard(request: Request, call_next):
    if request.url.hostname not in {"localhost", "127.0.0.1", "::1", "testserver"}:
        return JSONResponse({"detail": "Local access only"}, status_code=403)
    origin = request.headers.get("origin")
    if origin and origin != str(request.base_url).rstrip("/"):
        return JSONResponse({"detail": "Cross-origin access denied"}, status_code=403)
    if request.headers.get("sec-fetch-site") == "cross-site":
        return JSONResponse({"detail": "Cross-site access denied"}, status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    return response


def authorize(request):
    if not secrets.compare_digest(request.headers.get("X-OpsHive-Token", "").encode("utf-8"), session_token.encode("utf-8")):
        raise HTTPException(403, "Invalid session token")


class Incident(BaseModel):
    incident: str = Field(min_length=1, max_length=4000)
    mode: Literal["baseline", "memory", "adaptive"] = "adaptive"


@app.get("/")
def home():
    return FileResponse(ROOT / "frontend" / "index.html")


@app.get("/api/status")
def status():
    return {"token": session_token, "live_ready": all(os.getenv(k) for k in
            ("GEMINI_API_KEY", "GEMINI_MODEL", "MEKO_API_KEY", "MEKO_MCP_URL", "MEKO_DATAPACK_ID")),
            "handoff_ready": all(os.getenv(k) for k in
                ("MEKO_API_KEY", "MEKO_MCP_URL", "MEKO_DATAPACK_ID", "MEKO_DEMO_DATAPACK_ID")),
            "capture_enabled": os.getenv("OPSHIVE_CAPTURE") == "1",
            "scope": "local laboratory"}


@app.get("/api/benchmarks")
def benchmarks():
    reports = {}
    for name in ("policy_comparison", "adversarial_results", "recorded_handoffs"):
        path = ROOT / "benchmarks" / (name + ".json")
        if path.exists():
            reports[name] = json.loads(path.read_text(encoding="utf-8-sig"))
    return reports


@app.get("/api/audit")
def audit():
    from benchmarks.audit import render
    from fastapi.responses import PlainTextResponse
    recorded = benchmarks().get("adversarial_results")
    if not recorded:
        raise HTTPException(404, "No recorded arena run")
    return PlainTextResponse(render(recorded), media_type="text/markdown",
                             headers={"Content-Disposition": 'attachment; filename="AUDIT_REPORT.md"'})


@app.get("/api/challenges")
def challenges():
    from laboratory.adversarial_arena import get_challenges
    return [{"id": i, "name": c["name"]} for i, c in enumerate(get_challenges())]


@app.post("/api/challenges/{index}")
async def challenge(index: int, request: Request):
    authorize(request)
    from laboratory.adversarial_arena import get_challenges, run_challenge
    cases = get_challenges()
    if not 0 <= index < len(cases):
        raise HTTPException(404, "Unknown challenge")
    if lock.locked():
        raise HTTPException(409, "Another operation is running")
    async with lock:
        return await asyncio.to_thread(run_challenge, cases[index])


@app.post("/api/incidents")
async def incident(data: Incident, request: Request):
    authorize(request)
    if not status()["live_ready"]:
        raise HTTPException(503, "Configure local API credentials first")
    if not data.incident.strip():
        raise HTTPException(422, "Incident cannot be blank")
    if lock.locked():
        raise HTTPException(409, "Another operation is running")
    async with lock:
        try:
            from agents.orchestrator import process_incident
            result = await process_incident(data.incident, mode=data.mode, evidence_source="unverified")
            from services.capture import capture_analysis
            result["native"] = await capture_analysis(result)
            return {k: result[k] for k in ("run_id", "native", "route", "decision", "decision_trace", "metrics", "execution_trace", "memory_error")} | {
                "diagnosis": result["diagnosis"]["diagnosis"]["response"],
                "resolution": result["resolution"]["response"],
                "verification": result["verification"]["response"]}
        except Exception:
            raise HTTPException(502, "Incident analysis failed; inspect provider configuration") from None


@app.get("/api/memories")
def memories(request: Request):
    authorize(request)
    from services.memory_immune import MemoryImmuneSystem
    from services.knowledge_time_machine import KnowledgeTimeMachine
    pack = os.getenv("MEKO_DATAPACK_ID")
    if not pack:
        return {"memories": [], "tracked_memories": 0}
    return KnowledgeTimeMachine(MemoryImmuneSystem(pack)).get_datapack_overview()


@app.get("/api/memories/{memory_id}")
def timeline(memory_id: str, request: Request):
    authorize(request)
    from services.memory_immune import MemoryImmuneSystem
    from services.knowledge_time_machine import KnowledgeTimeMachine
    pack = os.getenv("MEKO_DATAPACK_ID")
    if not pack:
        raise HTTPException(404, "No configured datapack")
    return KnowledgeTimeMachine(MemoryImmuneSystem(pack)).get_timeline(memory_id)


@app.post("/api/replay/{scenario}")
async def replay(scenario: Literal["wrong_port", "service_stopped"], request: Request):
    authorize(request)
    if not status()["live_ready"]:
        raise HTTPException(503, "Configure local API credentials first")
    if lock.locked():
        raise HTTPException(409, "Another operation is running")
    async with lock:
        try:
            from laboratory.replay import replay_incident
            return await replay_incident(scenario)
        except Exception:
            raise HTTPException(502, "Laboratory replay failed; inspect local configuration") from None


@app.post("/api/handoff/{operation}")
async def handoff(operation: Literal["seed", "offline", "live"], request: Request,
                  scenario: Literal["wrong_port", "service_stopped"] = "wrong_port"):
    authorize(request)
    if lock.locked():
        raise HTTPException(409, "Another operation is running")
    async with lock:
        from laboratory import handoff as demo
        if operation != "offline":
            try:
                demo.demo_pack()
                if not all(os.getenv(k) for k in ("MEKO_API_KEY", "MEKO_MCP_URL")):
                    raise ValueError()
            except (KeyError, ValueError):
                raise HTTPException(503, "Configure Meko and a separate demo datapack") from None
        try:
            if operation == "seed":
                return await demo.seed()
            return await demo.replay(scenario, live=operation == "live")
        except FileExistsError:
            raise HTTPException(409, "Seed already attempted. Inspect local receipts before retrying.") from None
        except (FileNotFoundError, KeyError):
            raise HTTPException(409, "No seed receipt for this scenario") from None
        except Exception:
            raise HTTPException(502, "Handoff failed. Check schemas, quota and local receipts.") from None


@app.post("/api/reconstruct")
async def reconstruct(request: Request):
    authorize(request)
    from laboratory.handoff import replay_rankings
    if lock.locked():
        raise HTTPException(409, "Another operation is running")
    async with lock:
        recording = benchmarks().get("recorded_handoffs")
        if not recording:
            raise HTTPException(404, "Recording unavailable")
        return await asyncio.to_thread(replay_rankings, recording)
