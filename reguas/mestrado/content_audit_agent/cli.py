import argparse
import asyncio
from pathlib import Path

from .config import AppConfig
from .logging_config import setup_logging
from .pipeline import ContentAuditPipeline
from .schemas import AuditOptions, AuditRequest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="content-audit-agent",
        description="Auditoria de consistencia de conteudo (URL + documentos).",
    )
    parser.add_argument(
        "--url",
        action="append",
        default=[],
        help="URL para scraping (pode repetir).",
    )
    parser.add_argument(
        "--file",
        action="append",
        default=[],
        help="Caminho de arquivo local (PDF, DOCX, TXT, HTML). Pode repetir.",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Habilita modo debug no relatorio.",
    )
    parser.add_argument(
        "--no-dynamic",
        action="store_true",
        help="Desabilita fallback Playwright para paginas dinamicas.",
    )
    parser.add_argument(
        "--out",
        default="relatorio_auditoria.json",
        help="Arquivo de saida JSON.",
    )
    return parser.parse_args()


async def run_cli(args: argparse.Namespace) -> int:
    config = AppConfig.from_env()
    setup_logging(level=config.log_level, debug=args.debug or config.debug_default)
    pipeline = ContentAuditPipeline(config)

    options = AuditOptions(
        debug=args.debug,
        dynamic_scraping=not args.no_dynamic,
    )
    request = AuditRequest(
        urls=args.url or [],
        file_paths=args.file or [],
        inline_texts=[],
        options=options,
    )
    report = await pipeline.run(request)

    output_path = Path(args.out)
    output_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    print(f"Relatorio gerado em: {output_path.resolve()}")
    print(f"Divergencias: {len(report.divergencias_encontradas)}")
    print(f"Inconsistencias internas: {len(report.inconsistencias_internas)}")
    print(f"Lacunas: {len(report.lacunas_identificadas)}")
    return 0


def main() -> int:
    args = parse_args()
    return asyncio.run(run_cli(args))


if __name__ == "__main__":
    raise SystemExit(main())
