from __future__ import annotations

import asyncio
import hmac
import json
import os
import uuid

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from leanbenchmark.verifier import frame_source, make_source, parse_kernel, validate_imports

app = FastAPI(title="LEANBENCHMARK isolated runner", docs_url=None, redoc_url=None)
TOKEN = os.environ.get("RUNNER_TOKEN", "")
IMAGE = os.environ.get("LEAN_IMAGE", "leanbenchmark-lean:4.33.1")
gate = asyncio.Semaphore(1)


@app.middleware("http")
async def authenticate(request: Request, call_next):
    if len(TOKEN) < 32 or not hmac.compare_digest(request.headers.get("X-Runner-Token", "").encode(), TOKEN.encode()):
        raise_response = {"detail": "Runner authentication required"}
        from fastapi.responses import JSONResponse
        return JSONResponse(raise_response, status_code=401)
    return await call_next(request)


async def command(*args, timeout=10):
    proc = await asyncio.create_subprocess_exec(
        *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
    )
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), timeout)
        return proc.returncode, out.decode(errors="replace")
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        return 124, "Command timeout"


@app.get("/health")
async def health():
    code, raw = await command("docker", "image", "inspect", "--format", "{{json .}}", IMAGE)
    image = json.loads(raw) if code == 0 else {}
    labels = image.get("Config", {}).get("Labels", {}) or {}
    compatible = (
        labels.get("org.leanbenchmark.protocol") == "length-v1-path-v1"
        and labels.get("org.leanbenchmark.toolchain") == "leanprover/lean4:v4.33.1"
        and labels.get("org.leanbenchmark.mathlib") == "0df444a360eaa60ab8c11dca51a86af692955474"
    )
    return {
        "available": code == 0 and compatible, "image": IMAGE, "image_id": image.get("Id"),
        "reason": "Ready" if compatible else "Image missing or verification protocol needs rebuilding",
        "toolchain": "leanprover/lean4:v4.33.1",
        "mathlib_commit": "0df444a360eaa60ab8c11dca51a86af692955474",
        "isolation": "network=none; read-only; cap-drop=ALL; nonroot; 2GiB; 1CPU; 128pids",
    }


class Submission(BaseModel):
    statement: str = Field(min_length=1, max_length=30_000)
    proof: str = Field(min_length=1, max_length=50_000)
    imports: list[str] = Field(default_factory=lambda: ["Mathlib"], min_length=1, max_length=32)


@app.post("/verify")
async def verify(payload: Submission):
    try:
        code = make_source(payload.statement, payload.proof, validate_imports(payload.imports))
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    async with gate:
        environment = await health()
        if not environment["available"]:
            raise HTTPException(503, environment["reason"])
        name = "leanbenchmark-check-" + uuid.uuid4().hex
        process = await asyncio.create_subprocess_exec(
            "docker", "run", "--rm", "--name", name, "--interactive",
            "--network", "none", "--memory", "2g", "--memory-swap", "2g",
            "--cpus", "1", "--pids-limit", "128", "--read-only",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=256m",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--user", "10001:10001", "--env", "HOME=/tmp", environment["image_id"],
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        try:
            output, _ = await asyncio.wait_for(process.communicate(frame_source(code)), timeout=120)
            text = output.decode(errors="replace")
            result = parse_kernel(process.returncode, text)
            return {**result, "output": text[-32_000:], "exit_code": process.returncode,
                    "image_id": environment["image_id"], "toolchain": environment["toolchain"]}
        except asyncio.TimeoutError:
            return {"passed": False, "output": "Lean sandbox exceeded 120 seconds", "axioms": [],
                    "exit_code": 124, "reason": "Timeout"}
        finally:
            await command("docker", "rm", "-f", name, timeout=10)
            if process.returncode is None:
                process.kill()
                await process.wait()
