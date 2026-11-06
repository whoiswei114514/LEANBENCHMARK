from __future__ import annotations

import asyncio
import hmac
import hashlib
import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .bundles import validate_task_source
from .daily import Daily
from .domain import (
    FULL_COUNT, FULL_SCORE, TIERS, CurateRequest, ReviewRequest, RunRequest, SettingsUpdate,
    Task, Tier, digest, now,
)
from .engine import Engine
from .providers import ChatProvider, ProviderError
from .sources import MAX_UPLOAD, extract_document
from .store import Store
from .verifier import Verifier, validate_fragment

ROOT = Path(__file__).resolve().parent.parent


def create_app(data_dir: Path | None = None, title_dir: Path | None = None, verifier=None) -> FastAPI:
    store = Store(data_dir or Path(os.getenv("DATA_DIR", str(ROOT / "data"))))
    checker = verifier or Verifier()
    engine = Engine(store, checker)
    daily = Daily(store, checker)
    task_locks: dict[str, asyncio.Lock] = {}

    @asynccontextmanager
    async def lifespan(app):
        store.bootstrap(title_dir or ROOT / "Title")
        engine.recover()
        daily.recover()
        scheduler = asyncio.create_task(daily.scheduler())
        yield
        scheduler.cancel()
        await asyncio.gather(scheduler, return_exceptions=True)
        await engine.close()
        await daily.close()

    app = FastAPI(title="LEANBENCHMARK", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1,web,testserver").split(","),
    )
    app.state.store, app.state.engine, app.state.daily = store, engine, daily

    @app.middleware("http")
    async def security(request: Request, call_next):
        if request.url.path.startswith("/api/") and request.method != "GET":
            origin = request.headers.get("origin")
            if origin:
                from urllib.parse import urlsplit
                try:
                    same_origin = urlsplit(origin).netloc == request.headers.get("host")
                except ValueError:
                    same_origin = False
                if not same_origin:
                    return JSONResponse({"detail": "Cross-origin mutation refused"}, status_code=403)
        admin = os.getenv("ADMIN_TOKEN", "")
        if admin and request.url.path.startswith("/api/"):
            if not hmac.compare_digest(request.headers.get("X-Admin-Token", "").encode(), admin.encode()):
                return JSONResponse({"detail": "Admin token required"}, status_code=401)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'"
        )
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(ValueError)
    async def bad_value(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=400)

    @app.exception_handler(ProviderError)
    async def provider_error(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=502)

    @app.get("/health")
    async def health():
        return {"status": "ok", "version": "0.1.0"}

    @app.get("/api/overview")
    async def overview():
        tasks = store.list("tasks")
        runner = await checker.health()
        tiers = [{
            "id": tier, **spec,
            "ready": sum(t["tier"] == tier and t["status"] == "ready" for t in tasks),
            "full_ready": sum(t["tier"] == tier and t["status"] == "ready"
                              and t.get("full_eligible", False) for t in tasks),
            "candidates": sum(t["tier"] == tier and t["status"] == "candidate" for t in tasks),
        } for tier, spec in TIERS.items()]
        return {
            "tiers": tiers, "max_score": FULL_SCORE, "full_count": FULL_COUNT,
            "recent_runs": [run_summary(r) for r in store.list("runs")[:5]],
            "health": {"lean": runner.get("available", False), "runner": runner},
            "daily": {"enabled": store.settings()["daily_enabled"], "jobs": store.list("jobs")[:3]},
        }

    @app.get("/api/settings")
    async def settings():
        return store.settings()

    @app.put("/api/settings")
    async def save_settings(payload: SettingsUpdate):
        store.save_settings(payload.model_dump())
        return store.settings()

    class TestProvider(BaseModel):
        role: Literal["solver", "reviewer"]

    @app.post("/api/settings/test")
    async def test_settings(payload: TestProvider):
        cfg = store.settings(secrets=True)[payload.role]
        response = await ChatProvider(cfg).complete([
            {"role": "user", "content": "Reply with only OK."}
        ], max_tokens=32)
        return {"ok": True, "model": response["model"], "usage": response["usage"]}

    @app.get("/api/tasks")
    async def tasks(tier: Tier | None = None, status: str | None = None):
        return [{k: v for k, v in t.items() if k != "reference_proof"} for t in store.list("tasks")
                if (not tier or t["tier"] == tier) and (not status or t["status"] == status)]

    def get_task(task_id):
        task = store.get("tasks", task_id)
        if not task:
            raise HTTPException(404, "Task not found")
        return task

    @app.get("/api/tasks/{task_id}")
    async def task_detail(task_id: str):
        return get_task(task_id)

    @app.post("/api/tasks/import")
    async def import_task(payload: Task):
        if store.get("tasks", payload.id):
            raise HTTPException(409, "Task ID already exists")
        task = payload.model_dump()
        task["status"], task["verification"] = "candidate", None
        store.put("tasks", task)
        return task

    async def validate(task):
        async with task_locks.setdefault(task["id"], asyncio.Lock()):
            return await validate_locked(get_task(task["id"]))

    async def validate_locked(task):
        if task["status"] == "rejected":
            raise ValueError("Rejected tasks require explicit curator approval before revalidation")
        if not task["formal_statement"] or not task["reference_proof"]:
            raise ValueError("No executable target/reference pair; use explicit target curation")
        result = await checker.check(
            task["formal_statement"], task["reference_proof"], task.get("imports", ["Mathlib"])
        )
        task["verification"] = result
        if result["passed"] and task["tier"] in ("low", "medium", "high"):
            task["status"] = "ready"
        elif not result["passed"]:
            task["status"] = "candidate"
        task["validated_at"] = now()
        store.put("tasks", task)
        return task

    @app.post("/api/tasks/{task_id}/validate")
    async def validate_task(task_id: str):
        return await validate(get_task(task_id))

    @app.post("/api/corpus/validate")
    async def validate_corpus():
        selected = [t for t in store.list("tasks") if t.get("reference_proof") and t["tier"] in
                    ("low", "medium", "high") and t["status"] == "candidate"]
        results = []
        for task in selected:
            checked = await validate(task)
            results.append({"id": task["id"], "passed": checked["verification"]["passed"]})
        return {"checked": len(results), "passed": sum(t["passed"] for t in results), "results": results}

    @app.post("/api/tasks/{task_id}/curate")
    async def curate(task_id: str, payload: CurateRequest):
        async with task_locks.setdefault(task_id, asyncio.Lock()):
            return await curate_locked(get_task(task_id), payload)

    async def curate_locked(task, payload: CurateRequest):
        result = None
        task.update(formal_statement=payload.formal_statement, reference_proof=payload.reference_proof)
        if payload.imports is not None:
            task["imports"] = payload.imports
        if payload.approve:
            if task.get("source_files") and (
                not task.get("source_id") or (task.get("source_bundle") or {}).get("complete") is not True
                or task.get("bundle_error")
            ):
                raise ValueError("Fetch the complete declared source bundle and restart before curating this task")
            if task.get("source_id"):
                source = store.get("sources", task["source_id"])
                if not source:
                    raise ValueError("Task source is missing")
                validate_task_source(task, source)
            validate_fragment(payload.formal_statement)
            if payload.reference_proof:
                result = await checker.check(
                    payload.formal_statement, payload.reference_proof, task.get("imports", ["Mathlib"])
                )
                if not result["passed"]:
                    raise ValueError("Reference failed: " + result["output"][-4000:])
            else:
                if task["tier"] not in ("xhigh", "max", "impossible"):
                    raise ValueError("Lower tiers require a kernel-checked reference proof")
                # A target-only check cannot establish a proof of the target.
                result = await check_target(checker, payload.formal_statement, task.get("imports", ["Mathlib"]))
                if not result["passed"]:
                    raise ValueError("Target is not a well-formed Prop: " + result["output"][-4000:])
                result["target_only"] = True
        task["verification"] = result
        task["status"] = "ready" if payload.approve else "rejected"
        task["full_eligible"] = payload.approve and payload.difficulty_confirmed
        task["curation"] = {
            "reviewer_name": payload.reviewer_name, "notes": payload.notes, "created_at": now(),
            "target_sha256": digest(payload.formal_statement),
        }
        task["readiness_notes"] = payload.notes
        store.put("tasks", task)
        store.event("target_curated", {"task_id": task["id"], **task["curation"]})
        return task

    @app.get("/api/sources")
    async def sources():
        return [{k: v for k, v in s.items() if k != "text"} for s in store.list("sources")]

    @app.get("/api/sources/{source_id}")
    async def source_detail(source_id: str):
        source = store.get("sources", source_id)
        if not source:
            raise HTTPException(404, "Source not found")
        return source

    @app.post("/api/sources")
    async def upload_source(file: UploadFile = File(...), title: str = Form(""),
                            license: str = Form("user-provided; redistribution not authorized")):
        content = await file.read(MAX_UPLOAD + 1)
        try:
            text = await asyncio.to_thread(extract_document, file.filename or "source.txt", content, max_text=None)
        except Exception as exc:
            raise HTTPException(400, str(exc) if isinstance(exc, ValueError) else "Cannot parse this document") from exc
        source = {
            "id": uuid.uuid4().hex, "title": title or Path(file.filename or "Untitled source").name,
            "filename": Path(file.filename or "source").name, "license": license,
            "text": text, "text_length": len(text), "uploaded_at": now(), "kind": "upload",
            "content_sha256": digest(text), "byte_length": len(content),
            "raw_file_sha256": hashlib.sha256(content).hexdigest(),
            "text_sha256": hashlib.sha256(text.encode("utf8")).hexdigest(),
            "extraction_truncated": False,
        }
        store.put("sources", source)
        return {k: v for k, v in source.items() if k != "text"}

    class ExtractRequest(BaseModel):
        tier: Literal["low", "medium", "high", "xhigh"]
        count: int = Field(default=1, ge=1, le=20)

    @app.post("/api/sources/{source_id}/extract")
    async def extract_tasks(source_id: str, payload: ExtractRequest):
        if not store.get("sources", source_id):
            raise HTTPException(404, "Source not found")
        return daily.start(source_id, payload.tier, payload.count)

    @app.get("/api/runs")
    async def runs():
        return [run_summary(r) for r in store.list("runs")]

    @app.post("/api/runs")
    async def create_run(payload: RunRequest):
        try:
            return engine.create(payload)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    def get_run(run_id):
        run = store.get("runs", run_id)
        if not run:
            raise HTTPException(404, "Run not found")
        return run

    @app.get("/api/runs/{run_id}")
    async def run_detail(run_id: str):
        return get_run(run_id)

    @app.get("/api/runs/{run_id}/export")
    async def export_run(run_id: str):
        return JSONResponse(get_run(run_id), headers={
            "Content-Disposition": f'attachment; filename="leanbenchmark-{run_id}.json"'
        })

    @app.post("/api/runs/{run_id}/cancel")
    async def cancel_run(run_id: str):
        get_run(run_id)
        return await engine.cancel(run_id)

    @app.get("/api/reviews")
    async def reviews():
        return [{**item, "run_id": run["id"], "model": run["model"]} for run in store.list("runs")
                if run["status"] == "awaiting_review"
                for item in run["items"] if item["status"] in ("awaiting_human", "awaiting_agent")]

    @app.post("/api/reviews/{item_id}")
    async def review(item_id: str, payload: ReviewRequest):
        for run in store.list("runs"):
            item = next((i for i in run["items"] if i["id"] == item_id), None)
            if item:
                try:
                    return await engine.human_review(run["id"], item_id, payload)
                except ValueError as exc:
                    raise HTTPException(409, str(exc)) from exc
        raise HTTPException(404, "Review item not found")

    @app.post("/api/reviews/{item_id}/agent")
    async def retry_agent_review(item_id: str):
        for run in store.list("runs"):
            if any(i["id"] == item_id for i in run["items"]):
                return await engine.retry_agent(run["id"], item_id)
        raise HTTPException(404, "Review item not found")

    @app.get("/api/daily")
    async def daily_jobs():
        return store.list("jobs")

    @app.post("/api/daily/run")
    async def daily_run():
        return daily.start()

    dist = ROOT / "frontend" / "dist"
    if dist.exists():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        async def frontend(path: str):
            if path.startswith("api/"):
                raise HTTPException(404, "API endpoint not found")
            requested = (dist / path).resolve()
            if requested.is_relative_to(dist.resolve()) and requested.is_file():
                return FileResponse(requested)
            return FileResponse(dist / "index.html")
    return app


async def check_target(checker, statement, imports=None):
    # A theorem P -> P checks that P is a Prop; this is NOT a proof of P.
    result = await checker.check(
        f"({statement}) -> ({statement})", "by\n  intro h\n  exact h", imports or ["Mathlib"]
    )
    return result


def run_summary(run):
    return {**{k: v for k, v in run.items() if k not in ("items", "source_snapshots")},
            "item_count": len(run["items"]),
            "passed_count": sum(i["status"] == "passed" for i in run["items"]),
            "completed_count": sum(i["status"] not in ("queued", "running") for i in run["items"])}


app = create_app()
