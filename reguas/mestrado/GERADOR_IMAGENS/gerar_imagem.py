#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gerador local de imagens com OpenAI Images API.

Le a chave de OPENAI_API_KEY ou de Chave_openAI.txt, chama gpt-image-2
e salva o arquivo gerado em GERADOR_IMAGENS/outputs por padrao.
"""

from __future__ import annotations

import argparse
import base64
import mimetypes
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


GENERATIONS_URL = "https://api.openai.com/v1/images/generations"
EDITS_URL = "https://api.openai.com/v1/images/edits"
DEFAULT_MODEL = "gpt-image-2"
DEFAULT_SIZE = "1024x1024"
DEFAULT_QUALITY = "auto"
DEFAULT_FORMAT = "png"

VALID_SIZES = {"auto", "1024x1024", "1536x1024", "1024x1536"}
VALID_QUALITIES = {"auto", "low", "medium", "high"}
VALID_FORMATS = {"png", "jpeg", "webp"}
VALID_BACKGROUNDS = {"auto", "opaque", "transparent"}


def find_key_file(start: Path) -> Path | None:
    """Procura Chave_openAI.txt da pasta atual para cima."""
    for folder in [start, *start.parents]:
        candidate = folder / "Chave_openAI.txt"
        if candidate.is_file():
            return candidate
    return None


def load_api_key(key_file: str | None) -> str:
    env_key = os.getenv("OPENAI_API_KEY", "").strip()
    if env_key:
        return env_key

    path = Path(key_file).expanduser().resolve() if key_file else find_key_file(Path.cwd())
    if path and path.is_file():
        key = path.read_text(encoding="utf-8").strip()
        if key:
            return key

    raise RuntimeError(
        "OPENAI_API_KEY nao encontrada. Configure a variavel de ambiente "
        "ou crie Chave_openAI.txt com a chave."
    )


def slugify(text: str, max_len: int = 44) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    text = re.sub(r"-+", "-", text).strip("-")
    return (text[:max_len].strip("-") or "imagem")


def read_prompt(args: argparse.Namespace) -> str:
    parts: list[str] = []

    if args.prompt:
        parts.append(args.prompt.strip())

    if args.prompt_file:
        prompt_path = Path(args.prompt_file).expanduser()
        parts.append(prompt_path.read_text(encoding="utf-8").strip())

    prompt = "\n\n".join(part for part in parts if part)
    if not prompt:
        raise RuntimeError("Informe --prompt ou --prompt-file.")
    return prompt


def default_output_path(prompt: str, output_format: str) -> Path:
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    name = f"{timestamp}-{slugify(prompt)}.{output_format}"
    return Path(__file__).resolve().parent / "outputs" / name


def build_payload(args: argparse.Namespace, prompt: str) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": args.model,
        "prompt": prompt,
        "size": args.size,
        "quality": args.quality,
        "output_format": args.output_format,
        "n": args.n,
    }

    if args.background != "auto":
        payload["background"] = args.background

    if args.output_compression is not None:
        payload["output_compression"] = args.output_compression

    return payload


def call_openai_generation(api_key: str, payload: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        GENERATIONS_URL,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Erro HTTP {exc.code} da OpenAI: {error_body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Falha de conexao com a OpenAI: {exc}") from exc


def _multipart_bytes(fields: dict[str, Any], files: list[Path]) -> tuple[bytes, str]:
    boundary = f"----codex-image-{secrets.token_hex(16)}"
    chunks: list[bytes] = []

    def add_line(value: str = "") -> None:
        chunks.append(value.encode("utf-8") + b"\r\n")

    for name, value in fields.items():
        if value is None:
            continue
        add_line(f"--{boundary}")
        add_line(f'Content-Disposition: form-data; name="{name}"')
        add_line()
        add_line(str(value))

    for path in files:
        if not path.is_file():
            raise FileNotFoundError(f"Imagem de referencia nao encontrada: {path}")
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        add_line(f"--{boundary}")
        add_line(
            f'Content-Disposition: form-data; name="image[]"; filename="{path.name}"'
        )
        add_line(f"Content-Type: {content_type}")
        add_line()
        chunks.append(path.read_bytes())
        chunks.append(b"\r\n")

    add_line(f"--{boundary}--")
    return b"".join(chunks), boundary


def call_openai_edit(api_key: str, args: argparse.Namespace, prompt: str) -> dict[str, Any]:
    fields: dict[str, Any] = {
        "model": args.model,
        "prompt": prompt,
        "size": args.size,
        "quality": args.quality,
        "output_format": args.output_format,
        "n": args.n,
    }

    if args.background != "auto":
        fields["background"] = args.background

    if args.output_compression is not None:
        fields["output_compression"] = args.output_compression

    reference_paths = [Path(p).expanduser().resolve() for p in args.reference]
    body, boundary = _multipart_bytes(fields, reference_paths)
    request = urllib.request.Request(
        EDITS_URL,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Erro HTTP {exc.code} da OpenAI: {error_body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Falha de conexao com a OpenAI: {exc}") from exc


def write_images(response: dict[str, Any], output: Path, output_format: str) -> list[Path]:
    data = response.get("data") or []
    if not data:
        raise RuntimeError("Resposta da API nao trouxe imagens em data[].")

    output.parent.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    for index, item in enumerate(data, 1):
        b64 = item.get("b64_json")
        if not b64:
            raise RuntimeError("Resposta sem b64_json. GPT image models devem retornar base64.")

        if len(data) == 1:
            target = output
        else:
            target = output.with_name(f"{output.stem}-{index:02d}.{output_format}")

        target.write_bytes(base64.b64decode(b64))
        written.append(target)

    return written


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera imagens com OpenAI gpt-image-2 e salva em arquivo local."
    )
    parser.add_argument("--prompt", help="Prompt da imagem.")
    parser.add_argument("--prompt-file", help="Arquivo .txt com o prompt.")
    parser.add_argument("--output", help="Caminho do arquivo de saida.")
    parser.add_argument("--key-file", help="Caminho alternativo para arquivo com API key.")
    parser.add_argument(
        "--reference",
        action="append",
        default=[],
        help="Imagem de referencia. Pode repetir para enviar mais de uma.",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Modelo. Padrao: {DEFAULT_MODEL}.")
    parser.add_argument("--size", default=DEFAULT_SIZE, choices=sorted(VALID_SIZES))
    parser.add_argument("--quality", default=DEFAULT_QUALITY, choices=sorted(VALID_QUALITIES))
    parser.add_argument("--output-format", default=DEFAULT_FORMAT, choices=sorted(VALID_FORMATS))
    parser.add_argument("--background", default="auto", choices=sorted(VALID_BACKGROUNDS))
    parser.add_argument("--output-compression", type=int, choices=range(0, 101), metavar="0-100")
    parser.add_argument("--n", type=int, default=1, help="Quantidade de imagens/variacoes.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.n < 1:
        print("[ERRO] --n deve ser 1 ou maior.", file=sys.stderr)
        return 2

    try:
        prompt = read_prompt(args)
        api_key = load_api_key(args.key_file)
        output = Path(args.output).expanduser() if args.output else default_output_path(prompt, args.output_format)
        if output.suffix.lower() != f".{args.output_format}":
            output = output.with_suffix(f".{args.output_format}")

        if args.reference:
            print(f"[INFO] Criando imagem com {args.model} usando {len(args.reference)} referencia(s)...")
            response = call_openai_edit(api_key, args, prompt)
        else:
            payload = build_payload(args, prompt)
            print(f"[INFO] Gerando imagem com {args.model}...")
            response = call_openai_generation(api_key, payload)

        print(f"[INFO] size={args.size} quality={args.quality} format={args.output_format} n={args.n}")
        paths = write_images(response, output.resolve(), args.output_format)

        for path in paths:
            print(f"[OK] Imagem salva em: {path}")
        return 0
    except Exception as exc:
        print(f"[ERRO] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
