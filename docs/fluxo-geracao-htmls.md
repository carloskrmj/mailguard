# Fluxo de Geração de HTMLs — Régua IDE

Este documento descreve o fluxo de trabalho para criação dos templates de email e SMS que compõem as réguas de comunicação do CRM, desde o documento de briefing até os arquivos HTML prontos para upload na plataforma.

---

## Visão geral

O processo parte de um documento Word (.docx) contendo o briefing das fases da régua. A ferramenta interpreta esse documento, organiza o conteúdo por fase e etapa, e a partir daí o time consegue gerar, revisar e exportar os HTMLs de email e SMS para cada comunicação da jornada.

---

## Etapa 1 — Preparação do documento de briefing

O briefing deve ser entregue em formato `.docx`, organizado por fases e etapas da régua.

**Estrutura esperada no documento:**

- Cada **fase** deve ter um nome claro (ex.: `FASE 3 - INTERESSADOS`)
- Cada fase contém uma ou mais **etapas** (ex.: Conclua, Reforço 1, Diferenciais)
- Cada etapa deve trazer:
  - **Título sugerido** para o email (pode conter variáveis como `%%Nome%%` e `%%NomeCurso%%`)
  - **Instruções de conteúdo**: tom, objetivo, elementos obrigatórios, regras de CTA
  - **Referência** *(opcional)*: um exemplo de texto já redigido que serve de modelo para a geração

**Variáveis dinâmicas disponíveis** (devem ser usadas exatamente neste formato):

| Variável | Descrição |
|---|---|
| `%%Nome%%` | Nome do lead |
| `%%NomeCurso%%` | Nome do curso |
| `%%DataEntrevistaTexto%%` | Data da entrevista por extenso |
| `%%HoraEntrevista%%` | Horário da entrevista |
| `%%LocalEntrevista%%` | Local da entrevista |
| `%%InicioTurmaTexto%%` | Data de início da turma por extenso |
| `%%DataFimOfertaTexto%%` | Data de encerramento da oferta por extenso |
| `%%HashEntrevista%%` | Hash para link de agendamento da entrevista |
| `%%LinkProcesso%%` | Link do processo seletivo |
| `%%UrlPrograma%%` | URL do programa (download) |

---

## Etapa 2 — Carregamento do documento e geração das fases

O documento `.docx` é carregado na ferramenta pelo campo **"Gerar novas fases"**.

A ferramenta envia o conteúdo para o modelo de IA, que lê o briefing e organiza todas as fases e etapas em uma estrutura interna.

O resultado é salvo automaticamente e fica disponível para a sessão de trabalho. Ao reabrir a ferramenta, as fases geradas anteriormente são recuperadas, sem necessidade de carregar o documento novamente.

---

## Etapa 3 — Navegação pelas fases e etapas

Após o carregamento, a ferramenta exibe um painel com cartões organizados por fase. Cada cartão lista os botões das etapas daquela fase.

Ao clicar em uma etapa, a ferramenta abre o fluxo de trabalho para aquela comunicação específica.

---

## Etapa 4 — Geração ou carregamento do template HTML

Para cada etapa, há dois caminhos possíveis:

### Caminho A — Geração por IA

O usuário clica em **"Gerar template HTML desta etapa"**. A IA recebe o prompt da etapa (construído a partir do briefing) e produz:

- O HTML completo do email
- A linha de assunto
- Uma versão adaptada para SMS

### Caminho B — Carregamento de HTML existente

O usuário faz upload de um arquivo `.html` já pronto. O sistema carrega o template no editor e extrai a linha de assunto automaticamente, caso esteja definida no arquivo.

---

## Etapa 5 — Avaliação do template

Após a geração ou carregamento, a ferramenta avalia o template com base em cinco critérios:

| Critério | Descrição |
|---|---|
| **Clareza** | O email comunica sua proposta de valor de forma direta |
| **Estrutura** | O layout segue boas práticas de email marketing |
| **Copy** | O texto é adequado ao tom e ao objetivo da etapa |
| **CTA** | O botão de ação é coerente com a narrativa e respeitosa |
| **Conversão** | O email está orientado ao resultado esperado da etapa |

Cada critério recebe uma nota de 0 a 5. A avaliação pode ser refeita a qualquer momento após edições no HTML.

---

## Etapa 6 — Edição do HTML

O template é carregado em um editor dentro da própria ferramenta. O usuário pode ajustar textos, estrutura e elementos diretamente no código HTML.

Qualquer alteração feita no editor é refletida no preview de email em tempo real.

---

## Etapa 7 — Exportação dos arquivos

### Email

O HTML editado pode ser baixado pelo botão **"Baixar HTML editado"**.

O nome do arquivo segue o padrão:
```
IDESP_ESPECIALIZAÇÃO_2026_[Conteúdo]_[FASE]_V0_REGULAR.html
```

Quando o HTML foi carregado via upload (Caminho B), o arquivo é salvo com o mesmo nome do arquivo original.

### SMS

O texto do SMS pode ser editado diretamente no painel lateral. A ferramenta valida em tempo real:

- Se começa com o prefixo obrigatório (`FGV: `)
- Se termina com o opt-out obrigatório (`(p/ sair envie ENCERRAR)`)
- Se não contém acentos ou cedilha
- Se inclui a variável `%%LinkSMS%%`
- Se está dentro do limite de caracteres

O SMS pode ser reprocessado pela IA a partir do conteúdo do email atualizado. O arquivo HTML do SMS é baixado pelo botão **"Baixar SMS"**, com o nome:
```
SMS_[Conteúdo]_[FASE].html
```

---

## Etapa 8 — Variações criativas (opcional)

Para cada etapa, é possível solicitar à IA a geração de **3 layouts alternativos** do corpo do email.

O usuário pode fornecer uma direção criativa (ex.: "destaque os benefícios com blocos coloridos e linguagem motivacional") ou deixar a IA trabalhar livremente.

Header, rodapé, bloco de contato e logo da FGV são mantidos fixos em todas as variações.

Cada variação tem seu próprio score de avaliação e pode ser baixada individualmente. O nome do arquivo segue o padrão:
```
IDESP_ESPECIALIZAÇÃO_2026_[Conteúdo]_[FASE]_CRIATIVO_V[1|2|3].html
```

---

## Resumo do fluxo

```
Documento .docx (briefing)
        ↓
Carregamento na ferramenta → Extração das fases por IA → Salvo em fases_geradas.md
        ↓
Seleção de fase e etapa
        ↓
Geração por IA  OU  Upload de HTML existente
        ↓
Avaliação automática do template (score 0–25)
        ↓
Edição no editor HTML
        ↓
Exportação
   ├── HTML do email   → IDESP_ESPECIALIZAÇÃO_2026_[...]_REGULAR.html
   └── HTML do SMS     → SMS_[...].html
        ↓
(Opcional) Variações criativas → IDESP_ESPECIALIZAÇÃO_2026_[...]_CRIATIVO_V[n].html
```
