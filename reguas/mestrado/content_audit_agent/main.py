import json
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel, ConfigDict

from .config import AppConfig
from .exceptions import AuditAgentError
from .logging_config import setup_logging
from .pipeline import ContentAuditPipeline
from .report_exporter import ReportExporter
from .schemas import AuditOptions, AuditRequest, RelatorioAuditoria
from .ui import render_basic_ui


app_config = AppConfig.from_env()
setup_logging(level=app_config.log_level, debug=app_config.debug_default)
pipeline = ContentAuditPipeline(app_config)
report_exporter = ReportExporter(app_config.cache_dir / "reports")


class AuditArtifacts(BaseModel):
    model_config = ConfigDict(extra="forbid")
    report_id: str
    json_url: str
    html_url: str
    docx_url: str


class SimpleAuditResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    report: RelatorioAuditoria
    artifacts: AuditArtifacts

app = FastAPI(
    title=app_config.app_name,
    version=app_config.app_version,
    description=(
        "Agente de Auditoria e Análise de Consistência de Conteúdo "
        "com scraping, parsing documental e comparação semântica."
    ),
)


@app.exception_handler(AuditAgentError)
async def audit_error_handler(_, exc: AuditAgentError):
    return JSONResponse(
        status_code=400,
        content={"error": exc.__class__.__name__, "message": str(exc)},
    )


@app.get("/", response_class=HTMLResponse)
async def index() -> HTMLResponse:
    return HTMLResponse(
        render_basic_ui(
            default_url=(
                "https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/"
                "brasilia/economia?utm_source=salesforce&utm_medium=email&"
                "utm_campaign=br_mestrado-unificado_CDEB&utm_content=flexibilidade"
            ),
            default_file_path="N2_MOMENTO2/EMAIL/CDEB/edital_cdeb-2026.2.pdf",
        )
    )


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "service": app_config.app_name,
        "version": app_config.app_version,
    }


@app.post("/audit", response_model=RelatorioAuditoria)
async def audit(request: AuditRequest) -> RelatorioAuditoria:
    request_with_defaults = _apply_runtime_defaults(request, app_config)
    return await pipeline.run(request_with_defaults)


@app.post("/audit/upload", response_model=RelatorioAuditoria)
async def audit_upload(
    urls_json: str = Form(default="[]"),
    options_json: str = Form(default="{}"),
    files: list[UploadFile] | None = File(default=None),
) -> RelatorioAuditoria:
    try:
        parsed_urls = json.loads(urls_json) if urls_json else []
        parsed_options = AuditOptions.model_validate(json.loads(options_json) if options_json else {})
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON payload in form fields: {exc}") from exc

    with tempfile.TemporaryDirectory(prefix="audit_upload_") as temp_dir:
        file_paths: list[str] = []
        for upload in files or []:
            destination = Path(temp_dir) / upload.filename
            destination.write_bytes(await upload.read())
            file_paths.append(str(destination))

        request = AuditRequest(
            urls=parsed_urls,
            file_paths=file_paths,
            inline_texts=[],
            options=parsed_options,
        )
        request_with_defaults = _apply_runtime_defaults(request, app_config)
        return await pipeline.run(request_with_defaults)


@app.post("/audit/simple", response_model=RelatorioAuditoria)
async def audit_simple(
    url: str = Form(default=""),
    file_path: str = Form(default=""),
    debug: str | None = Form(default=None),
    dynamic_scraping: str | None = Form(default=None),
    file: UploadFile | None = File(default=None),
) -> RelatorioAuditoria:
    parsed_options = AuditOptions(
        debug=_form_to_bool(debug),
        dynamic_scraping=_form_to_bool(dynamic_scraping, default=True),
    )
    parsed_url = url.strip()
    parsed_file_path = file_path.strip()

    if file is not None:
        with tempfile.TemporaryDirectory(prefix="audit_simple_upload_") as temp_dir:
            destination = Path(temp_dir) / file.filename
            destination.write_bytes(await file.read())
            request = AuditRequest(
                urls=[parsed_url] if parsed_url else [],
                file_paths=[str(destination)],
                inline_texts=[],
                options=parsed_options,
            )
            request_with_defaults = _apply_runtime_defaults(request, app_config)
            return await pipeline.run(request_with_defaults)

    request = AuditRequest(
        urls=[parsed_url] if parsed_url else [],
        file_paths=[parsed_file_path] if parsed_file_path else [],
        inline_texts=[],
        options=parsed_options,
    )
    request_with_defaults = _apply_runtime_defaults(request, app_config)
    return await pipeline.run(request_with_defaults)


@app.post("/audit/simple/run", response_model=SimpleAuditResponse)
async def audit_simple_with_artifacts(
    url: str = Form(default=""),
    file_path: str = Form(default=""),
    debug: str | None = Form(default=None),
    dynamic_scraping: str | None = Form(default=None),
    file: UploadFile | None = File(default=None),
) -> SimpleAuditResponse:
    parsed_options = AuditOptions(
        debug=_form_to_bool(debug),
        dynamic_scraping=_form_to_bool(dynamic_scraping, default=True),
    )
    parsed_url = url.strip()
    parsed_file_path = file_path.strip()

    if file is not None:
        with tempfile.TemporaryDirectory(prefix="audit_simple_upload_") as temp_dir:
            destination = Path(temp_dir) / file.filename
            destination.write_bytes(await file.read())
            request = AuditRequest(
                urls=[parsed_url] if parsed_url else [],
                file_paths=[str(destination)],
                inline_texts=[],
                options=parsed_options,
            )
            request_with_defaults = _apply_runtime_defaults(request, app_config)
            report = await pipeline.run(request_with_defaults)
    else:
        request = AuditRequest(
            urls=[parsed_url] if parsed_url else [],
            file_paths=[parsed_file_path] if parsed_file_path else [],
            inline_texts=[],
            options=parsed_options,
        )
        request_with_defaults = _apply_runtime_defaults(request, app_config)
        report = await pipeline.run(request_with_defaults)

    files = report_exporter.save_all(report)
    artifacts = AuditArtifacts(
        report_id=files["report_id"],
        json_url=f"/audit/artifacts/{files['json_filename']}",
        html_url=f"/audit/artifacts/{files['html_filename']}",
        docx_url=f"/audit/artifacts/{files['docx_filename']}",
    )
    return SimpleAuditResponse(report=report, artifacts=artifacts)


@app.get("/audit/artifacts/{filename}")
async def download_artifact(filename: str):
    safe_name = Path(filename).name
    if safe_name != filename:
        raise HTTPException(status_code=400, detail="Invalid artifact filename.")
    path = (report_exporter.root_dir / safe_name).resolve()
    root = report_exporter.root_dir.resolve()
    if not str(path).startswith(str(root)):
        raise HTTPException(status_code=400, detail="Invalid artifact path.")
    if not path.exists() or path.suffix.lower() not in {".json", ".html", ".docx"}:
        raise HTTPException(status_code=404, detail="Artifact not found.")
    media_type = {
        ".json": "application/json",
        ".html": "text/html; charset=utf-8",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }.get(path.suffix.lower(), "application/octet-stream")
    return FileResponse(path, media_type=media_type, filename=path.name)


def _apply_runtime_defaults(request: AuditRequest, config: AppConfig) -> AuditRequest:
    options = request.options.model_copy(
        update={
            "request_timeout_seconds": request.options.request_timeout_seconds
            or config.default_timeout_seconds,
            "cache_ttl_seconds": request.options.cache_ttl_seconds
            or config.default_cache_ttl_seconds,
        }
    )
    return request.model_copy(update={"options": options})


def _form_to_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}
