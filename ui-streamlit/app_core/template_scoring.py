import hashlib
import html
import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader


LOCAL_KNOWLEDGE_DEFAULTS = (
    Path(__file__).resolve().parents[1] / "knowledge" / "crm_email_pdfs",
    Path(__file__).resolve().parents[2] / "knowledge" / "crm_email_pdfs",
)

CATEGORY_SPECS = [
    {
        "key": "clareza",
        "label": "Clareza",
        "max_score": 5,
        "description": "Existe proposta clara? Da para entender em 3 segundos?",
        "keywords": [
            "clarity",
            "clear value proposition",
            "message clarity",
            "comprehension",
            "scan in seconds",
            "attention",
        ],
    },
    {
        "key": "estrutura",
        "label": "Estrutura",
        "max_score": 5,
        "description": "Baseado em NNGroup. Paragrafos curtos? Escaneavel? Hierarquia?",
        "keywords": [
            "nielsen norman",
            "nngroup",
            "scannability",
            "hierarchy",
            "chunking",
            "short paragraphs",
            "readability",
        ],
    },
    {
        "key": "copy",
        "label": "Copy",
        "max_score": 5,
        "description": "Baseado em CMI e praticas reais. Tem gancho? Beneficio claro? Evita fluff?",
        "keywords": [
            "content marketing institute",
            "hook",
            "benefit",
            "value proposition",
            "copywriting",
            "concise writing",
        ],
    },
    {
        "key": "cta",
        "label": "CTA",
        "max_score": 5,
        "description": "Baseado em Baymard. CTA claro? Unico ou multiplos confusos? Acao explicita?",
        "keywords": [
            "baymard",
            "call to action",
            "cta clarity",
            "single primary action",
            "button label",
            "explicit action",
        ],
    },
    {
        "key": "conversao",
        "label": "Conversao",
        "max_score": 5,
        "description": "Baseado em Litmus e benchmarks. Tem urgencia? Incentivo? Remove objecoes?",
        "keywords": [
            "litmus",
            "email benchmark",
            "conversion",
            "urgency",
            "incentive",
            "friction",
            "objection handling",
        ],
    },
]


@dataclass(frozen=True)
class EvidenceChunk:
    source_type: str
    source: str
    page: int | None
    text: str
    score: int
    url: str = ""
    doi: str = ""
    title: str = ""
    publisher: str = ""


def _strip_tags_and_spaces(text: str) -> str:
    if not text:
        return ""
    text = BeautifulSoup(text, "html.parser").get_text(" ", strip=True)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _resolve_knowledge_dir() -> Path | None:
    explicit = os.getenv("SCORING_KNOWLEDGE_DIR", "").strip()
    if explicit:
        path = Path(explicit).expanduser()
        if not path.is_absolute():
            path = (Path(__file__).resolve().parents[2] / path).resolve()
        return path
    for candidate in LOCAL_KNOWLEDGE_DEFAULTS:
        if candidate.exists():
            return candidate
    return None


def _list_pdf_paths() -> list[Path]:
    knowledge_dir = _resolve_knowledge_dir()
    if not knowledge_dir or not knowledge_dir.exists():
        return []
    return sorted([p for p in knowledge_dir.glob("*.pdf") if p.is_file()])


def _files_signature(paths: list[Path]) -> str:
    parts = []
    for p in paths:
        stat = p.stat()
        parts.append(f"{p.resolve()}::{stat.st_size}::{int(stat.st_mtime)}")
    joined = "|".join(parts)
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()


def _extract_pdf_pages(path: Path, max_chars_per_page: int = 2000) -> list[dict]:
    pages: list[dict] = []
    try:
        reader = PdfReader(str(path))
    except Exception:
        return pages

    for index, page in enumerate(reader.pages, start=1):
        try:
            text = _strip_tags_and_spaces(page.extract_text() or "")
        except Exception:
            text = ""
        if not text:
            continue
        pages.append(
            {
                "source_type": "local_pdf",
                "source": path.name,
                "page": index,
                "text": text[:max_chars_per_page],
            }
        )
    return pages


_LOCAL_EVIDENCE_CACHE: dict[str, list[dict]] = {}


def _load_local_evidence_pages() -> list[dict]:
    paths = _list_pdf_paths()
    if not paths:
        return []
    signature = _files_signature(paths)
    cached = _LOCAL_EVIDENCE_CACHE.get(signature)
    if cached is not None:
        return cached

    pages: list[dict] = []
    for p in paths:
        pages.extend(_extract_pdf_pages(p))
    _LOCAL_EVIDENCE_CACHE.clear()
    _LOCAL_EVIDENCE_CACHE[signature] = pages
    return pages


def _keyword_hits(text: str, keywords: list[str]) -> int:
    text_l = text.lower()
    hits = 0
    for kw in keywords:
        if kw.lower() in text_l:
            hits += 1
    return hits


def _find_local_evidence_for_category(category: dict, top_k: int = 3) -> list[EvidenceChunk]:
    pages = _load_local_evidence_pages()
    ranked: list[EvidenceChunk] = []
    for item in pages:
        hits = _keyword_hits(item.get("text", ""), category["keywords"])
        if hits <= 0:
            continue
        ranked.append(
            EvidenceChunk(
                source_type="local_pdf",
                source=item.get("source", ""),
                page=item.get("page"),
                text=item.get("text", ""),
                score=hits,
            )
        )
    ranked.sort(key=lambda x: x.score, reverse=True)
    return ranked[:top_k]


def _clean_crossref_abstract(value: str) -> str:
    if not value:
        return ""
    text = re.sub(r"</?jats:[^>]+>", " ", value)
    text = re.sub(r"<[^>]+>", " ", text)
    return _strip_tags_and_spaces(text)


def _fetch_journal_articles(category: dict, limit: int = 3) -> list[EvidenceChunk]:
    query = " ".join(category["keywords"][:4]) + " email marketing"
    url = "https://api.crossref.org/works"
    params = {
        "query": query,
        "filter": "type:journal-article,has-abstract:true",
        "rows": max(6, limit * 2),
        "sort": "relevance",
        "select": "DOI,title,abstract,container-title,publisher,URL",
    }
    headers = {"User-Agent": "mailguard-switch/1.0 (template scoring)"}
    try:
        response = requests.get(url, params=params, timeout=12, headers=headers)
        response.raise_for_status()
    except Exception:
        return []

    payload = response.json()
    items = payload.get("message", {}).get("items", [])
    out: list[EvidenceChunk] = []
    for item in items:
        abstract = _clean_crossref_abstract(str(item.get("abstract", "")).strip())
        if not abstract:
            continue
        title = " ".join(item.get("title", [])).strip()
        journal = " ".join(item.get("container-title", [])).strip()
        publisher = str(item.get("publisher", "")).strip()
        doi = str(item.get("DOI", "")).strip()
        article_url = str(item.get("URL", "")).strip()
        source_label = journal or title or doi or "journal-article"
        score = _keyword_hits(f"{title} {abstract}", category["keywords"])
        if score <= 0:
            continue
        out.append(
            EvidenceChunk(
                source_type="journal_article",
                source=source_label,
                page=None,
                text=abstract[:1200],
                score=score,
                url=article_url,
                doi=doi,
                title=title,
                publisher=publisher,
            )
        )
        if len(out) >= limit:
            break
    return out


def _template_hash(template_data: dict[str, str]) -> str:
    base = json.dumps(template_data, sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(base.encode("utf-8")).hexdigest()


def _build_score_prompt(template_data: dict[str, str]) -> str:
    rubric = []
    for cat in CATEGORY_SPECS:
        rubric.append(
            f"- {cat['label']} ({cat['key']}): {cat['description']} (0 a {cat['max_score']})"
        )
    rubric_text = "\n".join(rubric)
    return (
        "Avalie o template de email abaixo e gere notas por categoria.\n\n"
        "REGRAS:\n"
        "- Retorne APENAS JSON valido.\n"
        "- Score inteiro de 0 a 5 por categoria.\n"
        "- Nao use artigos ou fontes para definir score nesta etapa.\n"
        "- Atribua score apenas pelo template recebido.\n\n"
        f"CATEGORIAS:\n{rubric_text}\n\n"
        f"TEMPLATE:\n{json.dumps(template_data, ensure_ascii=False)}\n\n"
        "FORMATO JSON:\n"
        "{"
        "\"categories\":[{\"key\":\"clareza\",\"score\":0,\"notes\":\"...\"}],"
        "\"overall_notes\":\"...\""
        "}"
    )


def _score_template_only(client: Any, model: str, template_data: dict[str, str]) -> dict:
    prompt = _build_score_prompt(template_data)
    response = client.chat.completions.create(
        model=model,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": "Voce e especialista em CRM e email marketing."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        max_tokens=900,
    )
    parsed = json.loads(response.choices[0].message.content or "{}")
    by_key = {str(item.get("key", "")).strip().lower(): item for item in parsed.get("categories", [])}
    normalized_categories = []
    for spec in CATEGORY_SPECS:
        row = by_key.get(spec["key"], {})
        raw_score = row.get("score", 0)
        try:
            score = int(raw_score)
        except Exception:
            score = 0
        score = max(0, min(spec["max_score"], score))
        normalized_categories.append(
            {
                "key": spec["key"],
                "label": spec["label"],
                "score": score,
                "max": spec["max_score"],
                "notes": str(row.get("notes", "")).strip(),
            }
        )

    total = sum(item["score"] for item in normalized_categories)
    max_total = sum(item["max"] for item in normalized_categories)
    return {
        "categories": normalized_categories,
        "total": total,
        "max_total": max_total,
        "percentage": round((total / max_total) * 100, 2) if max_total else 0.0,
        "overall_notes": str(parsed.get("overall_notes", "")).strip(),
    }


def _collect_evidence_by_category() -> dict[str, list[EvidenceChunk]]:
    evidence_by_category: dict[str, list[EvidenceChunk]] = {}
    for cat in CATEGORY_SPECS:
        local_hits = _find_local_evidence_for_category(cat, top_k=3)
        if local_hits:
            evidence_by_category[cat["key"]] = local_hits
            continue
        web_hits = _fetch_journal_articles(cat, limit=3)
        evidence_by_category[cat["key"]] = web_hits
    return evidence_by_category


def _build_justification_prompt(score_payload: dict, evidence_by_category: dict[str, list[EvidenceChunk]]) -> str:
    compact = {}
    for key, chunks in evidence_by_category.items():
        compact[key] = [
            {
                "source_type": c.source_type,
                "source": c.source,
                "page": c.page,
                "snippet": c.text[:450],
                "url": c.url,
                "doi": c.doi,
                "title": c.title,
                "publisher": c.publisher,
            }
            for c in chunks
        ]
    return (
        "Com base no score ja definido, gere somente as justificativas por categoria.\n\n"
        "REGRAS:\n"
        "- Nao altere scores.\n"
        "- Use evidencias fornecidas para justificar.\n"
        "- Se nao houver evidencia suficiente, marque evidence_missing=true.\n"
        "- Retorne APENAS JSON valido.\n\n"
        f"SCORE_FIXO:\n{json.dumps(score_payload, ensure_ascii=False)}\n\n"
        f"EVIDENCIAS:\n{json.dumps(compact, ensure_ascii=False)}\n\n"
        "FORMATO JSON:\n"
        "{"
        "\"justifications\":[{"
        "\"category_key\":\"clareza\","
        "\"reason\":\"...\","
        "\"evidence_missing\":false,"
        "\"evidence\":[{\"source\":\"...\",\"source_type\":\"local_pdf|journal_article\",\"page\":1,\"snippet\":\"...\",\"url\":\"...\",\"doi\":\"...\"}]"
        "}]"
        "}"
    )


def _generate_justifications(
    client: Any,
    model: str,
    score_payload: dict,
    evidence_by_category: dict[str, list[EvidenceChunk]],
) -> list[dict]:
    prompt = _build_justification_prompt(score_payload, evidence_by_category)
    response = client.chat.completions.create(
        model=model,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": "Voce justifica notas com base em evidencias academicas."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        max_tokens=1500,
    )
    parsed = json.loads(response.choices[0].message.content or "{}")
    raw_justifications = parsed.get("justifications", [])
    by_key = {
        str(item.get("category_key", "")).strip().lower(): item
        for item in raw_justifications
        if isinstance(item, dict)
    }

    out = []
    for cat in CATEGORY_SPECS:
        item = by_key.get(cat["key"], {})
        evidence_items = item.get("evidence", [])
        sanitized_evidence = []
        for ev in evidence_items[:3]:
            sanitized_evidence.append(
                {
                    "source": str(ev.get("source", "")).strip(),
                    "source_type": str(ev.get("source_type", "")).strip(),
                    "page": ev.get("page"),
                    "snippet": _strip_tags_and_spaces(str(ev.get("snippet", "")))[:220],
                    "url": str(ev.get("url", "")).strip(),
                    "doi": str(ev.get("doi", "")).strip(),
                }
            )
        if not sanitized_evidence:
            for fallback in evidence_by_category.get(cat["key"], [])[:2]:
                sanitized_evidence.append(
                    {
                        "source": fallback.source,
                        "source_type": fallback.source_type,
                        "page": fallback.page,
                        "snippet": _strip_tags_and_spaces(fallback.text)[:220],
                        "url": fallback.url,
                        "doi": fallback.doi,
                    }
                )

        out.append(
            {
                "category_key": cat["key"],
                "reason": str(item.get("reason", "")).strip(),
                "evidence_missing": bool(item.get("evidence_missing", False)) and not sanitized_evidence,
                "evidence": sanitized_evidence,
            }
        )
    return out


def evaluate_template_score(
    client: Any,
    model: str,
    *,
    html: str,
    title: str = "",
    content: str = "",
    cta_text: str = "",
) -> dict:
    template_data = {
        "title": str(title or "").strip(),
        "content": _strip_tags_and_spaces(content or ""),
        "cta_text": str(cta_text or "").strip(),
        "html_text": _strip_tags_and_spaces(html or "")[:7000],
    }
    template_hash = _template_hash(template_data)
    base_result = {
        "template_hash": template_hash,
        "total": 0,
        "max_total": 25,
        "percentage": 0.0,
        "categories": [
            {"key": c["key"], "label": c["label"], "score": 0, "max": c["max_score"], "notes": ""}
            for c in CATEGORY_SPECS
        ],
        "justifications": [],
        "overall_notes": "",
        "knowledge": {
            "local_pdf_dir": str(_resolve_knowledge_dir() or ""),
            "local_pdf_count": len(_list_pdf_paths()),
            "fallback_articles_used": False,
        },
        "status": "error",
        "error": "",
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "model": model,
    }
    try:
        score_payload = _score_template_only(client=client, model=model, template_data=template_data)
        evidence_by_category = _collect_evidence_by_category()
        fallback_used = any(
            chunk.source_type == "journal_article"
            for chunks in evidence_by_category.values()
            for chunk in chunks
        )
        justifications = _generate_justifications(
            client=client,
            model=model,
            score_payload=score_payload,
            evidence_by_category=evidence_by_category,
        )
        return {
            **base_result,
            **score_payload,
            "justifications": justifications,
            "knowledge": {
                **base_result["knowledge"],
                "fallback_articles_used": fallback_used,
            },
            "status": "generated",
            "error": "",
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as exc:
        return {
            **base_result,
            "status": "error",
            "error": str(exc),
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
        }


def regenerate_template_score_for_payload(client: Any, payload: dict, model: str = "gpt-4.1-mini") -> dict:
    return evaluate_template_score(
        client=client,
        model=model,
        html=str(payload.get("html", "")),
        title=str(payload.get("title", "")),
        content=str(payload.get("content", "")),
        cta_text=str(payload.get("cta_text", "")),
    )
