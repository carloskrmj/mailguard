from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SourceType(str, Enum):
    URL = "url"
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    HTML = "html"
    INLINE = "inline"


class DivergenceType(str, Enum):
    CONTRADICAO_DIRETA = "Contradição direta"
    INCONSISTENCIA_NUMERICA = "Inconsistência numérica"
    DIFERENCA_SEMANTICA = "Diferença semântica"
    INFORMACAO_INCOMPLETA = "Informação incompleta"


class ImpactLevel(str, Enum):
    BAIXO = "Baixo"
    MEDIO = "Médio"
    ALTO = "Alto"


class AnalysisCategory(str, Enum):
    TECNICA = "Técnica"
    COMERCIAL = "Comercial"
    INSTITUCIONAL = "Institucional"
    ACADEMICA = "Acadêmica"
    JURIDICA = "Jurídica"


class DocumentSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    heading: str
    level: int = Field(ge=0, le=6)
    content: str
    position: int = Field(ge=0)


class SourceDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str
    source_name: str
    source_type: SourceType
    raw_text: str
    cleaned_text: str = ""
    sections: list[DocumentSection] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class InlineTextInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    content: str = Field(min_length=1)


class AuditOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    debug: bool = False
    dynamic_scraping: bool = True
    use_playwright_fallback: bool = True
    max_retries: int = Field(default=3, ge=1, le=8)
    request_timeout_seconds: int = Field(default=30, ge=5, le=120)
    rate_limit_per_second: float = Field(default=1.5, gt=0.0, le=20.0)
    chunk_size_chars: int = Field(default=1800, ge=400, le=6000)
    chunk_overlap_chars: int = Field(default=220, ge=0, le=1000)
    max_chunks_per_source: int = Field(default=80, ge=5, le=500)
    llm_max_chunks_per_source: int = Field(default=6, ge=1, le=40)
    max_comparisons_per_source_pair: int = Field(default=25, ge=1, le=200)
    embedding_similarity_threshold: float = Field(default=0.64, ge=0.0, le=1.0)
    divergence_similarity_floor: float = Field(default=0.45, ge=0.0, le=1.0)
    divergence_confidence_threshold: float = Field(default=0.55, ge=0.0, le=1.0)
    cache_ttl_seconds: int = Field(default=86400, ge=0)
    llm_model: str | None = None
    embedding_model: str | None = None

    @model_validator(mode="after")
    def validate_chunk_overlap(self) -> "AuditOptions":
        if self.chunk_overlap_chars >= self.chunk_size_chars:
            raise ValueError("chunk_overlap_chars must be smaller than chunk_size_chars")
        if self.divergence_similarity_floor > self.embedding_similarity_threshold:
            raise ValueError(
                "divergence_similarity_floor must be <= embedding_similarity_threshold"
            )
        return self


class AuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    urls: list[str] = Field(default_factory=list)
    file_paths: list[str] = Field(default_factory=list)
    inline_texts: list[InlineTextInput] = Field(default_factory=list)
    options: AuditOptions = Field(default_factory=AuditOptions)

    @model_validator(mode="after")
    def validate_sources(self) -> "AuditRequest":
        if not self.urls and not self.file_paths and not self.inline_texts:
            raise ValueError("Provide at least one source in urls, file_paths, or inline_texts.")
        return self


class SourceDescriptor(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str
    source_name: str
    source_type: SourceType
    location: str


class MapaTitulo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titulo: str
    nivel: int = Field(ge=0, le=6)
    resumo: str


class MapaConteudoFonte(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str
    fonte: str
    tipo_fonte: SourceType
    titulos: list[MapaTitulo] = Field(default_factory=list)


class EvidenciaFonte(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str
    trecho: str


class DivergenciaEncontrada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assunto: str
    fonte_a: EvidenciaFonte
    fonte_b: EvidenciaFonte
    tipo: DivergenceType
    categoria: AnalysisCategory
    explicacao: str
    impacto: ImpactLevel
    confianca: float = Field(ge=0.0, le=1.0)


class InconsistenciaInterna(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str
    assunto: str
    trecho: str
    trecho_1: str | None = None
    trecho_2: str | None = None
    fonte_1: str | None = None
    fonte_2: str | None = None
    escopo: str = "mesmo_documento"
    tipo: str
    categoria: AnalysisCategory
    explicacao: str
    impacto: ImpactLevel
    confianca: float = Field(ge=0.0, le=1.0)


class LacunaIdentificada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assunto: str
    fontes_afetadas: list[str] = Field(default_factory=list)
    fontes_referencia: list[str] = Field(default_factory=list)
    explicacao: str
    impacto: ImpactLevel


class Recomendacao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prioridade: ImpactLevel
    titulo: str
    acao: str


class ResumoExecutivo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    visao_geral: str
    total_fontes: int = Field(ge=0)
    total_divergencias: int = Field(ge=0)
    total_inconsistencias_internas: int = Field(ge=0)
    total_lacunas: int = Field(ge=0)
    principais_riscos: list[str] = Field(default_factory=list)


class MetricasQualidade(BaseModel):
    model_config = ConfigDict(extra="forbid")

    score_0_100: int = Field(ge=0, le=100)
    conteudo_duplicado_ratio: float = Field(ge=0.0, le=1.0)
    consistencia_linguagem_score: float = Field(ge=0.0, le=1.0)
    alinhamento_publico_alvo: str


class MetadadosRelatorio(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gerado_em: datetime
    versao_pipeline: str
    modelo_llm: str
    modelo_embedding: str
    debug: bool
    debug_info: dict[str, Any] | None = None


class RelatorioAuditoria(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resumo_executivo: ResumoExecutivo
    mapa_conteudo: list[MapaConteudoFonte] = Field(default_factory=list)
    divergencias_encontradas: list[DivergenciaEncontrada] = Field(default_factory=list)
    inconsistencias_internas: list[InconsistenciaInterna] = Field(default_factory=list)
    lacunas_identificadas: list[LacunaIdentificada] = Field(default_factory=list)
    recomendacoes: list[Recomendacao] = Field(default_factory=list)
    metricas_qualidade: MetricasQualidade
    metadados: MetadadosRelatorio
