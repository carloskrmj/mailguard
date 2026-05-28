# Régua IDE — UI Web (Vite + React + TS + Tailwind)

Frontend que substitui a UI Streamlit (`ui-streamlit/`). Toda a lógica de IA, parsing
de DOCX e scoring continua em Python — exposta via FastAPI (`api/`).

## Pré-requisitos

- Node 20+
- Python 3.11+ com as deps do projeto principal já instaladas (`pip install -r ../requirements.txt`)
- `OPENAI_API_KEY` definido em `../.env`

## Setup

```bash
# 1. Instalar deps do frontend
cd ui-web
npm install

# 2. Instalar deps do backend (em outro terminal, na raiz do projeto)
cd ..
pip install -r api/requirements.txt
```

## Rodando em dev

Você precisa de dois processos rodando lado a lado.

```bash
# Terminal 1 — API FastAPI
cd <raiz>
uvicorn api.main:app --reload --port 8000

# Terminal 2 — Vite
cd ui-web
npm run dev
```

A UI fica em <http://localhost:5173> e proxia `/api/*` para `http://localhost:8000`.

## Build de produção

```bash
cd ui-web
npm run build
npm run preview
```

## Configuração fixa

O painel de configuração foi removido do sidebar — os valores ficam hardcoded em
`ui-web/src/App.tsx`:

- `MODEL` — modelo OpenAI usado em todas as chamadas (`gpt-4.1-mini` por padrão).
  Para trocar (ex.: `gpt-4.1`, `gpt-4o`), edite a constante no topo do arquivo.
- `RENDER_HEIGHT` — altura em pixels do preview de email (800 por padrão).

A geração de linha de assunto via IA está sempre ativa.

## Arquitetura

```
api/                      FastAPI bridge que reexpõe app_core/* via REST
ui-web/                   Vite + React + TS + Tailwind
  src/
    api.ts               Cliente HTTP (axios)
    types.ts             Tipos compartilhados
    components/
      Sidebar.tsx        Painel lateral: navegação de fases
      TopBar.tsx         Header com logo + upload de DOCX
      PhasesOverview.tsx Grid de cards de fases (quando nenhum step está selecionado)
      StepWorkspace.tsx  Workspace do step com 5 seções
      ScorePanel.tsx     Avaliação automatizada
      HtmlEditor.tsx     Editor de HTML com toolbar
      ChannelsPanel.tsx  Tabs Email/SMS com preview/download/validação
      CreativeVariants.tsx Variações criativas
      SmsPreview.tsx     Mock de tela de celular
      Spinner.tsx        Indicadores de loading
      Toast.tsx          Sistema de notificações
ui-streamlit/             UI antiga (Streamlit) — mantida durante a transição
```

## Endpoints da API

| Método | Rota                          | Descrição                                              |
| ------ | ----------------------------- | ------------------------------------------------------ |
| GET    | `/api/config`                 | Retorna status da API key e modelo default            |
| GET    | `/api/phases`                 | Carrega `fases_geradas.md` persistido                  |
| POST   | `/api/phases/generate`        | Upload `.docx` → gera fases via OpenAI e persiste     |
| POST   | `/api/steps/template`         | Gera HTML do email + SMS + score                       |
| POST   | `/api/steps/score`            | Recalcula score do payload                              |
| POST   | `/api/steps/sms`              | Reprocessa SMS a partir do conteúdo                     |
| POST   | `/api/steps/creative-variants`| Gera 3 variações criativas                              |
| POST   | `/api/sms/analyze`            | Analisa um texto SMS contra as regras                   |
| POST   | `/api/sms/preview-html`       | HTML estilizado de preview do SMS                      |
| POST   | `/api/utils/filenames`        | Calcula nomes de download (email/sms/criativo)         |
| POST   | `/api/utils/extract-subject`  | Extrai `<meta name="subject">` de um HTML              |
| POST   | `/api/payloads/save`          | Persiste o `result` atualizado em `fases_geradas.md`   |
