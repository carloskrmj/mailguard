import asyncio
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


REGUA_ID = os.getenv("REGUA_ID", "regua")
REGUA_LABEL = os.getenv("REGUA_LABEL", REGUA_ID)
PROJECT_ROOT = Path(os.getenv("REGUA_PROJECT_ROOT", "/workspace/regua")).resolve()
SCRIPT_TIMEOUT_SECONDS = int(os.getenv("REGUA_SCRIPT_TIMEOUT_SECONDS", "900"))
OUTPUT_LIMIT = int(os.getenv("REGUA_OUTPUT_LIMIT", "12000"))
SCRIPT_JOB_OUTPUT_LIMIT = int(os.getenv("REGUA_JOB_OUTPUT_LIMIT", "300000"))
PROGRESS_PATTERN = re.compile(r"\[(\d+)\s*/\s*(\d+)\]")
SCRIPT_JOBS: dict[str, dict[str, Any]] = {}


app = FastAPI(title=f"Mail Guard Regua Adapter - {REGUA_LABEL}")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class ScriptRunRequest(BaseModel):
    script: str
    args: list[str] = Field(default_factory=list)
    timeout_seconds: int | None = None


def _trim_text(value: str, limit: int) -> str:
    if len(value) <= limit:
        return value
    return value[-limit:]


def _extract_progress(stdout: str) -> tuple[int, int, int] | None:
    matches = PROGRESS_PATTERN.findall(stdout or "")
    if not matches:
        return None
    current_raw, total_raw = matches[-1]
    current = int(current_raw)
    total = int(total_raw)
    if total <= 0:
        return None
    progress_pct = int((current / total) * 100)
    progress_pct = max(0, min(100, progress_pct))
    return current, total, progress_pct


def _sanitize_script_args(args: list[str]) -> list[str]:
    sanitized_args: list[str] = []
    for arg in args:
        value = str(arg)
        if "\x00" in value:
            raise HTTPException(status_code=400, detail="Argumento invalido.")
        sanitized_args.append(value)
    return sanitized_args


def _build_job_response(job: dict[str, Any]) -> dict[str, Any]:
    status = str(job.get("status", "queued"))
    done = status in {"success", "error", "timeout"}
    return {
        "success": True,
        "job_id": job.get("job_id"),
        "status": status,
        "running": not done,
        "done": done,
        "script": job.get("script"),
        "args": job.get("args", []),
        "timeout_seconds": job.get("timeout_seconds"),
        "timeout": bool(job.get("timeout", False)),
        "returncode": job.get("returncode"),
        "progress_pct": int(job.get("progress_pct", 0)),
        "progress_current": job.get("progress_current"),
        "progress_total": job.get("progress_total"),
        "started_at": job.get("started_at"),
        "finished_at": job.get("finished_at"),
        "stdout": str(job.get("stdout", ""))[-OUTPUT_LIMIT:],
        "stderr": str(job.get("stderr", ""))[-OUTPUT_LIMIT:],
    }


async def _consume_stream(stream: asyncio.StreamReader | None, chunks: list[bytes]) -> None:
    if stream is None:
        return
    while True:
        chunk = await stream.read(4096)
        if not chunk:
            break
        chunks.append(chunk)


async def _consume_job_stream(
    stream: asyncio.StreamReader | None,
    job: dict[str, Any],
    field: str,
) -> None:
    if stream is None:
        return
    while True:
        chunk = await stream.read(4096)
        if not chunk:
            break
        decoded = chunk.decode("utf-8", errors="replace")
        current_text = str(job.get(field, ""))
        job[field] = _trim_text(current_text + decoded, SCRIPT_JOB_OUTPUT_LIMIT)
        if field == "stdout":
            progress = _extract_progress(str(job.get("stdout", "")))
            if progress:
                current, total, progress_pct = progress
                if str(job.get("status")) in {"queued", "running"}:
                    progress_pct = min(progress_pct, 99)
                job["progress_current"] = current
                job["progress_total"] = total
                job["progress_pct"] = progress_pct


async def _run_script_job(
    job_id: str,
    script_path: Path,
    sanitized_args: list[str],
    timeout: int,
) -> None:
    job = SCRIPT_JOBS.get(job_id)
    if not job:
        return

    job["status"] = "running"
    job["started_at"] = asyncio.get_running_loop().time()

    try:
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            str(script_path),
            *sanitized_args,
            cwd=str(PROJECT_ROOT),
            env=_script_environment(),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        job["pid"] = process.pid

        stdout_task = asyncio.create_task(_consume_job_stream(process.stdout, job, "stdout"))
        stderr_task = asyncio.create_task(_consume_job_stream(process.stderr, job, "stderr"))

        timed_out = False
        try:
            await asyncio.wait_for(process.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            timed_out = True
            process.kill()
            await process.wait()
        finally:
            await asyncio.gather(stdout_task, stderr_task, return_exceptions=True)

        if timed_out:
            timeout_msg = f"Timeout apos {timeout}s"
            stderr_text = str(job.get("stderr", ""))
            if stderr_text:
                stderr_text = stderr_text + "\n" + timeout_msg
            else:
                stderr_text = timeout_msg
            job["stderr"] = _trim_text(stderr_text, SCRIPT_JOB_OUTPUT_LIMIT)
            job["status"] = "timeout"
            job["timeout"] = True
            job["returncode"] = None
            return

        job["timeout"] = False
        job["returncode"] = process.returncode
        if process.returncode == 0:
            job["status"] = "success"
            job["progress_pct"] = 100
            if job.get("progress_total") and job.get("progress_current") is None:
                job["progress_current"] = job["progress_total"]
        else:
            job["status"] = "error"
    except Exception as exc:
        stderr_text = str(job.get("stderr", ""))
        if stderr_text:
            stderr_text = stderr_text + "\n"
        stderr_text += f"Falha ao executar job: {exc}"
        job["stderr"] = _trim_text(stderr_text, SCRIPT_JOB_OUTPUT_LIMIT)
        job["status"] = "error"
        job["timeout"] = False
        job["returncode"] = None
    finally:
        job["finished_at"] = asyncio.get_running_loop().time()


def _ensure_project_root() -> None:
    if not PROJECT_ROOT.exists() or not PROJECT_ROOT.is_dir():
        raise HTTPException(
            status_code=500,
            detail=f"REGUA_PROJECT_ROOT invalido: {PROJECT_ROOT}",
        )


def _safe_path(relative_path: str) -> Path:
    _ensure_project_root()
    candidate = (PROJECT_ROOT / relative_path).resolve()
    try:
        candidate.relative_to(PROJECT_ROOT)
    except ValueError:
        raise HTTPException(status_code=400, detail="Caminho fora do projeto.")
    return candidate


def _is_script_allowed(path: Path) -> bool:
    name = path.name.lower()
    if path.suffix.lower() != ".py":
        return False
    if name in {"sfmc_service.py", "html_utils.py", "test_types.py"}:
        return False
    return name.startswith(("agente_", "fluxo_"))


def _iter_project_files(pattern: str) -> list[Path]:
    _ensure_project_root()
    return sorted(PROJECT_ROOT.rglob(pattern), key=lambda item: str(item).lower())


def _relative(path: Path) -> str:
    return path.relative_to(PROJECT_ROOT).as_posix()


def _read_env_value(env_path: Path, key: str) -> str | None:
    if not env_path.exists() or not env_path.is_file():
        return None
    for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, value = stripped.split("=", 1)
        if name.strip() == key:
            return value.strip().strip('"').strip("'")
    return None


def _load_regua_openai_key() -> str | None:
    key_file = PROJECT_ROOT / "Chave_openAI.txt"
    if key_file.exists() and key_file.is_file():
        key = key_file.read_text(encoding="utf-8", errors="ignore").strip()
        if key:
            return key
    return _read_env_value(PROJECT_ROOT / ".env", "OPENAI_API_KEY")


def _script_environment() -> dict[str, str]:
    env = os.environ.copy()
    adapter_root = str(Path(__file__).resolve().parent)
    current_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = (
        adapter_root
        if not current_pythonpath
        else os.pathsep.join([adapter_root, current_pythonpath])
    )
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.setdefault("PYTHONUNBUFFERED", "1")
    openai_key = _load_regua_openai_key()
    if openai_key:
        env["OPENAI_API_KEY"] = openai_key
        env["OPENAI_API_KEY_FILE"] = str(PROJECT_ROOT / "Chave_openAI.txt")
    else:
        env.pop("OPENAI_API_KEY", None)
        env.pop("OPENAI_API_KEY_FILE", None)
    return env


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok" if PROJECT_ROOT.exists() else "missing_project_root",
        "regua_id": REGUA_ID,
        "label": REGUA_LABEL,
        "project_root": str(PROJECT_ROOT),
    }


@app.get("/summary")
async def summary() -> dict[str, Any]:
    _ensure_project_root()
    html_files = _iter_project_files("*.html")
    scripts = [path for path in _iter_project_files("*.py") if _is_script_allowed(path)]
    top_dirs = [
        path.name
        for path in sorted(PROJECT_ROOT.iterdir(), key=lambda item: item.name.lower())
        if path.is_dir() and not path.name.startswith((".", "__"))
    ]
    return {
        "regua_id": REGUA_ID,
        "label": REGUA_LABEL,
        "project_root": str(PROJECT_ROOT),
        "html_count": len(html_files),
        "script_count": len(scripts),
        "top_dirs": top_dirs[:80],
    }


@app.get("/scripts")
async def list_scripts() -> dict[str, Any]:
    scripts = [
        {
            "path": _relative(path),
            "name": path.name,
            "size": path.stat().st_size,
        }
        for path in _iter_project_files("*.py")
        if _is_script_allowed(path)
    ]
    return {"items": scripts}


@app.post("/scripts/run")
async def run_script(request: ScriptRunRequest) -> dict[str, Any]:
    script_path = _safe_path(request.script)
    if not script_path.exists() or not _is_script_allowed(script_path):
        raise HTTPException(status_code=400, detail="Script nao permitido.")
    sanitized_args = _sanitize_script_args(request.args)

    timeout = request.timeout_seconds or SCRIPT_TIMEOUT_SECONDS
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        str(script_path),
        *sanitized_args,
        cwd=str(PROJECT_ROOT),
        env=_script_environment(),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    stdout_chunks: list[bytes] = []
    stderr_chunks: list[bytes] = []
    stdout_task = asyncio.create_task(_consume_stream(process.stdout, stdout_chunks))
    stderr_task = asyncio.create_task(_consume_stream(process.stderr, stderr_chunks))

    timed_out = False
    try:
        await asyncio.wait_for(process.wait(), timeout=timeout)
    except asyncio.TimeoutError:
        timed_out = True
        process.kill()
        await process.wait()
    finally:
        await asyncio.gather(stdout_task, stderr_task, return_exceptions=True)

    stdout = b"".join(stdout_chunks)
    stderr = b"".join(stderr_chunks)

    if timed_out:
        timeout_msg = f"Timeout apos {timeout}s"
        if stderr:
            stderr = stderr + b"\n" + timeout_msg.encode("utf-8")
        else:
            stderr = timeout_msg.encode("utf-8")
        return {
            "success": False,
            "returncode": None,
            "timeout": True,
            "timeout_seconds": timeout,
            "stdout": stdout.decode("utf-8", errors="replace")[-OUTPUT_LIMIT:],
            "stderr": stderr.decode("utf-8", errors="replace")[-OUTPUT_LIMIT:],
        }

    return {
        "success": process.returncode == 0,
        "returncode": process.returncode,
        "timeout": False,
        "timeout_seconds": timeout,
        "stdout": stdout.decode("utf-8", errors="replace")[-OUTPUT_LIMIT:],
        "stderr": stderr.decode("utf-8", errors="replace")[-OUTPUT_LIMIT:],
    }


@app.post("/scripts/jobs")
async def start_script_job(request: ScriptRunRequest) -> dict[str, Any]:
    script_path = _safe_path(request.script)
    if not script_path.exists() or not _is_script_allowed(script_path):
        raise HTTPException(status_code=400, detail="Script nao permitido.")
    sanitized_args = _sanitize_script_args(request.args)
    timeout = request.timeout_seconds or SCRIPT_TIMEOUT_SECONDS

    job_id = uuid.uuid4().hex
    SCRIPT_JOBS[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "script": request.script,
        "args": sanitized_args,
        "timeout_seconds": timeout,
        "timeout": False,
        "returncode": None,
        "progress_pct": 0,
        "progress_current": 0,
        "progress_total": None,
        "stdout": "",
        "stderr": "",
        "started_at": None,
        "finished_at": None,
    }

    asyncio.create_task(_run_script_job(job_id, script_path, sanitized_args, timeout))
    return {
        "success": True,
        "job_id": job_id,
        "status": "queued",
        "progress_pct": 0,
    }


@app.get("/scripts/jobs/{job_id}")
async def get_script_job(job_id: str) -> dict[str, Any]:
    job = SCRIPT_JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job nao encontrado.")
    return _build_job_response(job)


@app.get("/artifacts/html")
async def list_html_artifacts(
    folder: str | None = None,
    limit: int = Query(default=500, ge=1, le=3000),
) -> dict[str, Any]:
    base = _safe_path(folder) if folder else PROJECT_ROOT
    if not base.exists() or not base.is_dir():
        raise HTTPException(status_code=404, detail="Pasta nao encontrada.")

    files = sorted(base.rglob("*.html"), key=lambda item: item.stat().st_mtime, reverse=True)
    items = []
    for path in files[:limit]:
        stat = path.stat()
        items.append(
            {
                "path": _relative(path),
                "name": path.name,
                "folder": _relative(path.parent),
                "size": stat.st_size,
                "modified": stat.st_mtime,
            }
        )
    return {"items": items, "total_found": len(files)}


@app.get("/artifacts/html/content")
async def get_html_content(path: str) -> dict[str, Any]:
    html_path = _safe_path(path)
    if not html_path.exists() or html_path.suffix.lower() not in {".html", ".htm"}:
        raise HTTPException(status_code=404, detail="HTML nao encontrado.")
    try:
        content = html_path.read_text(encoding="utf-8")
        encoding = "utf-8"
    except UnicodeDecodeError:
        content = html_path.read_text(encoding="latin-1")
        encoding = "latin-1"
    return {
        "path": _relative(html_path),
        "name": html_path.name,
        "folder": _relative(html_path.parent),
        "encoding": encoding,
        "content": content,
    }
