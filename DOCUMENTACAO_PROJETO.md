# Documentação Completa do Projeto Mailguard Switch

## 1. Visão Geral

Este projeto é uma plataforma para geração, edição e publicação de templates de email HTML da régua de CRM da FGV, com dois modos de operação:

1. Fluxo moderno no Streamlit (`ui-streamlit/app.py`) com geração orientada por fases/etapas extraídas de um `.docx`.
2. API FastAPI (`api/`) para geração por `template_slug` com base nos scripts legados `agente_html_fase4_MBA_SP_*.py`.

O sistema foi desenhado para combinar:

1. Velocidade da IA para criação inicial do conteúdo.
2. Controle humano para refinamento final de texto e HTML.
3. Padronização de layout institucional (header, bloco de conteúdo, CTA, contato, footer, barra DICOM e rastreamento SFMC).

---

## 2. Objetivo Funcional

O app resolve 4 necessidades principais do time de CRM:

1. Transformar documentos de estratégia em fases/etapas operacionais (JSON).
2. Gerar HTML pronto por etapa com base em prompts.
3. Permitir edição manual eficiente do HTML antes da exportação.
4. Reaproveitar templates já existentes via `Carregar HTML`, evitando gerar novamente via IA quando não necessário.

---

## 3. Arquitetura da Solução

### 3.1 Componentes

1. UI principal:
   Arquivo: `ui-streamlit/app.py`
2. Núcleo de UI (editor, engine e persistência):
   Pasta: `ui-streamlit/app_core/`
3. API de geração:
   Pasta: `api/`
4. Scripts legados de fase:
   Arquivos: `agente_html_fase4_MBA_SP_*.py`
5. Utilitários de HTML e assunto:
   Arquivo: `html_utils.py`

### 3.2 Modos de execução

1. UI moderna:
   Usa `generate_template_for_step` em `template_engine.py` para gerar HTML por etapa.
2. API legada:
   Recebe `template_slug`, mapeia para `template_id`, invoca script correspondente e retorna HTML.

---

## 4. Estrutura de Pastas

```text
mailguard-switch/
├── api/
│   ├── main.py
│   ├── routers/
│   │   ├── fase4_aprovacao.py
│   │   ├── fase4_documentacao.py
│   │   ├── fase4_entrevista.py
│   │   ├── fase4_final_processo.py
│   │   ├── fase4_plano_financeiro.py
│   │   └── fase4_reagendamento.py
│   ├── schemas/
│   │   ├── requests.py
│   │   └── responses.py
│   └── services/
│       ├── html_generator.py
│       ├── openai_client.py
│       └── script_loader.py
├── ui-streamlit/
│   ├── app.py
│   ├── orquestrador.md
│   ├── legado_app.py
│   └── app_core/
│       ├── html_editor.py
│       ├── phase_storage.py
│       ├── phase_utils.py
│       └── template_engine.py
├── agente_html_fase4_MBA_SP_*.py
├── html_utils.py
├── docker-compose.yml
├── Dockerfile.api
└── Dockerfile.ui
```

---

## 5. Fluxo Completo do App (ponta a ponta)

## 5.1 Fluxo principal (UI moderna)

1. Usuário envia um arquivo `.docx` no app.
2. O app extrai texto de parágrafos e tabelas (`extract_docx_text`).
3. O texto é enviado ao modelo com o orquestrador (`orquestrador.md`).
4. O modelo retorna JSON de fases/etapas.
5. O JSON é salvo em `fases_geradas.md`.
6. O app exibe cartões de fases e botões das etapas.
7. Usuário escolhe uma etapa.
8. Usuário decide entre:
   1. `Gerar template HTML desta etapa` (usa IA).
   2. `Carregar HTML` (reaproveita template pronto).
9. O resultado entra no mesmo pipeline de edição:
   1. Editor de texto detectado no HTML.
   2. Editor de HTML livre.
10. Usuário ajusta manualmente.
11. Usuário faz download do HTML editado.
12. Usuário visualiza preview final antes de publicação.

## 5.2 Fluxo alternativo (API legada)

1. Cliente chama endpoint `/fase4/<dominio>/<slug>/html`.
2. Router mapeia `slug -> template_id`.
3. Serviço carrega script legado correspondente.
4. Script gera conteúdo e aplica template base da fase.
5. `html_utils` gera assunto/meta/rodapé de tracking.
6. API retorna HTML pronto para uso.

---

## 6. Layout e Experiência de Uso no Streamlit

## 6.1 Barra lateral

1. Campo de modelo OpenAI.
2. Slider de altura do preview.
3. Checkbox para gerar assunto.
4. Uploader de novo `.docx` quando já existe resultado carregado.

## 6.2 Área principal

1. Upload inicial de `.docx` (quando não há fases carregadas).
2. Grade de cards de fases (3 colunas).
3. Seleção de etapa por botão.
4. Bloco da etapa selecionada com:
   1. Título da etapa.
   2. Prompt da etapa (expansível).
   3. Botão `Gerar template HTML desta etapa`.
   4. Botão `Carregar HTML`.
   5. Uploader de HTML (após acionar carregamento).
5. Bloco de edição com dois modos:
   1. `Texto detectado no HTML`.
   2. `HTML livre`.
6. Download do HTML editado.
7. Preview renderizado.

---

## 7. Documentação de Módulos e Funções

## 7.1 UI principal (`ui-streamlit/app.py`)

### `load_orchestrator_prompt(path: Path) -> str`

Responsabilidade:
1. Carregar o prompt orquestrador do arquivo.
2. Garantir que não está vazio.

### `extract_docx_text(file_bytes: bytes) -> str`

Responsabilidade:
1. Extrair texto de parágrafos.
2. Extrair conteúdo de tabelas.
3. Retornar texto consolidado para o LLM.

### `generate_prompt_json(document_text, instructions, api_key, model) -> dict`

Responsabilidade:
1. Enviar instruções + conteúdo para OpenAI.
2. Exigir retorno em `json_object`.
3. Retornar dicionário parseado.

### `render_phase_cards(phases: dict) -> None`

Responsabilidade:
1. Montar cards de fases ordenados.
2. Listar etapas por fase.
3. Registrar fase/etapa selecionadas no `session_state`.

### `process_uploaded_docx(uploaded_docx, api_key, model) -> None`

Responsabilidade:
1. Orquestrar o pipeline de extração -> geração JSON -> persistência.
2. Atualizar estado de sessão.

### `render_selected_step(phases, api_key, model, render_height, generate_subject) -> None`

Responsabilidade:
1. Mostrar dados da etapa.
2. Gerar template por IA ou carregar HTML pronto.
3. Enviar resultado para o mesmo editor.
4. Disponibilizar preview e download.

---

## 7.2 Engine de template (`ui-streamlit/app_core/template_engine.py`)

### `TemplateProfile`

Define metadados por fase:
1. `cta_text`
2. `cta_url_field`
3. `whatsapp_url`

### `PROFILES_BY_PHASE_KEY`

Mapa de configuração padrão por fase `fase4.1` a `fase4.6`.

### `PHASE_STEP_CTA_OVERRIDES`

Regras de exceção por `fase + etapa`, por exemplo:
1. Etapa sem botão.
2. Texto de botão especial (`SAIBA MAIS`).

### `_normalize_text(text)`

Limpa retorno do modelo:
1. Remove markdown fences.
2. Normaliza travessões.

### `_replace_dynamic_fields(text)`

Converte variações de placeholders para o padrão esperado.

### `_bold_dynamic_fields(text)`

Aplica negrito nas variáveis dinâmicas sem destruir espaçamento.

### `_enforce_spacing_around_dynamic_fields(text)`

Pós-processamento com regex para impedir variável “colada” em palavras.

### `_remove_unwanted_links_from_content(text)`

Remove links HTML/Markdown/URL do corpo.

### `_mandatory_sections()`

Instruções obrigatórias adicionadas ao prompt do modelo.

### `_ensure_paragraphs(text)`

Garante separação em 2 parágrafos com `<br><br>`.

### `_resolve_profile(phase_key, phase_name)`

Seleciona perfil de CTA da fase.

### `_resolve_cta_mode(step_key, step_title)`

Define modo de CTA (`primary`, `contact`, `none`) por etapa.

### `_resolve_phase_step_cta_override(phase_key, step_key, step_title)`

Aplica sobrescritas específicas por fase/etapa.

### `_build_button_section(url_botao, texto_botao)`

Renderiza bloco HTML do botão.

### `_resolve_cta_section(profile, phase_key, step_key, step_title)`

Resolve seção final de CTA com validações:
1. Botão principal.
2. Botão de contato.
3. Sem botão.

### `_build_html_template(phase_key, titulo, conteudo, profile, step_key)`

Monta o template completo institucional.

### `_generate_step_content(client, step_title, step_prompt, model)`

Chama o LLM para gerar apenas conteúdo do corpo.

### `generate_template_for_step(...) -> dict`

Pipeline principal:
1. Geração do texto.
2. Limpeza/normalização.
3. Regras de placeholders.
4. Montagem do HTML.
5. Geração opcional de assunto via `processar_html_completo`.

---

## 7.3 Editor (`ui-streamlit/app_core/html_editor.py`)

## Modo 1: Texto detectado no HTML

1. Parse com BeautifulSoup.
2. Extrai apenas nós editáveis.
3. Exibe tabela com `original` e `editado`.
4. Reaplica alterações por `id`.

Benefício:
1. Edição rápida sem quebrar tags/estrutura.

## Modo 2: HTML livre

1. Exibe HTML completo em `text_area`.
2. Permite ajustes estruturais avançados.

Benefício:
1. Controle total quando necessário.

## Resetar edição

Reinicializa estado para o HTML base da etapa.

---

## 7.4 Persistência de fases (`ui-streamlit/app_core/phase_storage.py`)

### `save_result_as_markdown(result, output_path)`

Salva JSON de fases em markdown com timestamp.

### `load_result_from_markdown(path)`

Recupera estado persistido para continuar trabalho em sessões futuras.

---

## 7.5 Utilitários de fase (`ui-streamlit/app_core/phase_utils.py`)

### `phase_sort_key(phase_name)`

Ordena fases no formato `faseX.Y`.

### `get_phases_from_result(result)`

Extrai somente entradas de fase válidas.

### `get_step_payload(phases, phase_key, step_key)`

Valida e retorna payload de etapa (`titulo`, `prompt`).

---

## 7.6 API FastAPI (`api/`)

### `api/main.py`

1. Inicializa aplicação.
2. Expõe `/health`.
3. Inclui rotas de todas as fases.

### Routers (`api/routers/fase4_*.py`)

Cada router:
1. Define `SCRIPT_PATH` da fase.
2. Define `TEMPLATE_MAP`.
3. Exponibiliza `POST /{template_slug}/html`.

### Serviço `html_generator.py`

Funções:
1. `_get_tema`: obtém tema/título para assunto.
2. `_post_process_html`: ajustes de header e limpeza.
3. `_sanitize_html`: normalização final da string HTML.
4. `gerar_html`: orquestra geração no script legado.

### Serviço `script_loader.py`

Carrega dinamicamente script Python por caminho.

### Serviço `openai_client.py`

Carrega chave OpenAI via `.env` ou `Chave_openAI.txt`.

---

## 7.7 Utilitários compartilhados (`html_utils.py`)

### `gerar_linha_assunto`

Gera subject line com regras de marketing.

### `injetar_meta_assunto`

Adiciona `<meta name="subject" ...>` no HTML.

### `anexar_rodape`

Anexa rodapé de rastreamento SFMC sem duplicar.

### `processar_html_completo`

Pipeline de assunto + meta + tracking.

---

## 8. Funcionalidade “Carregar HTML” e impacto operacional

A funcionalidade `Carregar HTML` foi criada para permitir reaproveitamento de templates prontos, com o mesmo fluxo de edição/preview/download dos templates gerados por IA.

## 8.1 Como funciona

1. Usuário seleciona fase/etapa.
2. Clica em `Carregar HTML`.
3. Envia arquivo `.html`/`.htm`.
4. O conteúdo é inserido no mesmo payload da etapa.
5. O editor manual é habilitado normalmente.
6. O preview mostra o resultado.
7. O download exporta o template final editado.

## 8.2 Benefícios práticos

1. Reuso de ativos prontos.
2. Menor dependência de novas chamadas ao modelo.
3. Menor custo de tokens.
4. Menor tempo de ciclo para pequenas revisões.
5. Menor risco de variação de texto/estrutura entre gerações.

---

## 9. Economia de Tokens com Edição Manual

## 9.1 Onde tokens são consumidos hoje

No fluxo moderno, há potencial de consumo em:

1. Geração de conteúdo da etapa.
2. Geração opcional de assunto.
3. Geração de fases a partir de `.docx` (quando necessário).

## 9.2 Estratégia para economizar tokens

1. Gerar por IA apenas a primeira versão.
2. Ajustar copy/CTA/manual no editor em iterações seguintes.
3. Reaproveitar `Carregar HTML` para versões base já aprovadas.
4. Desligar “Gerar linha de assunto” quando não for necessário.

## 9.3 Resultado esperado

1. Menos chamadas ao modelo por etapa.
2. Menor custo total por campanha.
3. Maior previsibilidade de prazo e orçamento.

---

## 10. Variáveis Dinâmicas e Qualidade de Saída

O projeto já inclui reforços de qualidade para variáveis:

1. Normalização de placeholders.
2. Negrito automático nos campos dinâmicos.
3. Regex de pós-processamento para evitar variável colada.

Exemplo corrigido automaticamente:

1. Errado:
   `Especialização em%%CAMPO_NOME_CURSO%%na FGV`
2. Correto:
   `Especialização em %%CAMPO_NOME_CURSO%% na FGV`

---

## 11. Execução Local e Docker

## 11.1 Docker Compose

Arquivo: `docker-compose.yml`

Serviços:

1. `api` na porta `8000`.
2. `ui` na porta `8501` dependente da API.

Comando:

```bash
docker compose up -d --build --force-recreate
```

## 11.2 Execução local (sem Docker)

API:

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

UI:

```bash
streamlit run ui-streamlit/app.py
```

## 11.3 Variáveis de ambiente

Necessárias:

1. `OPENAI_API_KEY`
2. Opcional `OPENAI_MODEL`
3. Opcional `GENERATED_PHASES_MD_PATH`

Recomendação:

1. Nunca versionar chave real no `.env`.
2. Usar segredo do ambiente (CI/CD, Docker Secrets ou vault).

---

## 12. Endpoints Principais da API

Base prefix: `/fase4`

1. Aprovação:
   `POST /fase4/aprovacao/{template_slug}/html`
2. Documentação:
   `POST /fase4/documentacao/{template_slug}/html`
3. Entrevista:
   `POST /fase4/entrevista/{template_slug}/html`
4. Final Processo:
   `POST /fase4/final-processo/{template_slug}/html`
5. Plano Financeiro:
   `POST /fase4/plano-financeiro/{template_slug}/html`
6. Reagendamento:
   `POST /fase4/reagendamento/{template_slug}/html`

Payload:

```json
{
  "gerar_assunto": true,
  "header_url": "https://exemplo.com/header.png"
}
```

---

## 13. Boas Práticas de Operação do Time

1. Use geração por IA para primeira versão da etapa.
2. Faça micro-ajustes no editor para evitar regeração completa.
3. Use `Carregar HTML` para variantes de campanhas anteriores.
4. Padronize nomenclatura de etapa para acionar regras de CTA corretamente.
5. Revise visualmente no preview antes do download final.

---

## 14. Evoluções Recomendadas

1. Persistir nome do arquivo carregado para nome de download automático.
2. Criar painel de métricas de economia de tokens por etapa.
3. Adicionar validação automática de links e placeholders antes do download.
4. Adicionar testes unitários para regras de CTA por fase/etapa.
5. Criar `README.md` resumido apontando para esta documentação.

