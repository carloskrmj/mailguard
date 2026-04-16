Régua IDE — Apresentação Executiva
SLIDE 1 — TÍTULO
Régua IDE
Plataforma de Produção de Templates de Comunicação CRM
FGV — Campanha 2026

SLIDE 2 — O PROBLEMA QUE RESOLVE
Produzir templates de email e SMS para cada fase da jornada do candidato é lento e caro
Situação Anterior	Com a Régua IDE
Cada ajuste exigia nova geração completa por IA	Ajustes finos sem nova chamada à IA
Retrabalho manual fora do sistema	Editor integrado com preview em tempo real
Risco de inconsistência visual entre templates	Layout institucional padronizado e controlado
Custo alto de tokens por campanha	IA usada apenas onde agrega valor


SLIDE 3 — O QUE É O SISTEMA
Uma ferramenta web com 4 capacidades principais:
Ingestão de briefing — lê um documento .docx com as instruções da régua
Geração por IA — converte o briefing em templates de Email + SMS via OpenAI (GPT-4.1)
Avaliação automática — score de qualidade do template (0–25 pts) em 5 dimensões
Editor + Exportação — edição manual, preview e download do HTML final
Tudo em uma única interface, sem precisar trocar de ferramenta.

SLIDE 4 — FLUXO COMPLETO (passo a passo)

  [Briefing .docx]
        │
        ▼
  1. UPLOAD DO DOCUMENTO
     O time sobe o arquivo Word com as
     instruções da régua (fases e etapas)
        │
        ▼
  2. GERAÇÃO DAS FASES (IA)
     O sistema envia para a OpenAI e retorna
     um mapa estruturado de Fases e Etapas
     Ex: Fase 4.1 → Agendamento, Confirmação...
        │
        ▼
  3. SELEÇÃO DA ETAPA
     O time clica na etapa desejada
     (ex: "Fase 4.3 - Matrícula - Aprovado")
        │
        ▼
  4. GERAÇÃO DO TEMPLATE (IA)
     A IA gera: Email HTML + SMS adaptado +
     Score de qualidade do template
        │
        ▼
  5. AVALIAÇÃO DO TEMPLATE (IA)
     Score automático em 5 dimensões:
     Clareza / Estrutura / Copy / CTA / Conversão
        │
        ▼
  6. EDIÇÃO MANUAL
     O time edita título, texto, botões
     diretamente no editor visual com preview
        │
        ▼
  7. EXPORTAÇÃO
     Download do HTML do email + HTML do SMS
     prontos para uso operacional no CRM


SLIDE 5 — AS 5 FASES DO TEMPLATE (o que a IA avalia)
Cada template gerado recebe um score de 0 a 25 pontos, avaliado em:

Dimensão	         O que mede	                                 Máx
Clareza	         Proposta entendível em 3 segundos?	         5
Estrutura	      Parágrafos curtos, escaneável, hierarquia?	5
Copy	            Gancho, benefício claro, sem "enrolação"?	   5
CTA	            Botão de ação presente e direto?	            5
Conversão	      Conjunto persuade o candidato a agir?	      5

A avaliação usa boas práticas de Nielsen Norman Group e Content Marketing Institute como referência.


SLIDE 6 — CANAIS SUPORTADOS
Email HTML

Layout institucional FGV fixo (header/footer padronizados)
Campos dinâmicos automáticos (%%Nome%%, %%NomeCurso%%, etc.)
Botão CTA configurado por fase (Agendar / Reagendar / Matricular / etc.)
Download .html pronto para importar no CRM
SMS

Adaptado automaticamente a partir do email
Validação de regras: prefixo FGV:, opt-out, sem acentos, limite de 160 chars
Preview em mock de celular dentro da ferramenta
Download .html para uso operacional
SLIDE 7 — INTEGRAÇÕES E TECNOLOGIA

  ┌─────────────────────────────────────┐
  │         Interface (Web App)         │
  │         Streamlit (Python)          │
  └───────────────┬─────────────────────┘
                  │
        ┌─────────┴──────────┐
        │                    │
        ▼                    ▼
  OpenAI API          Arquivos Locais
  (GPT-4.1-mini)      (.docx, .html,
  Geração + Score      PDFs de referência
  de templates)        para avaliação)
Dependências principais:

streamlit — interface web
openai — geração de conteúdo e avaliação por IA
python-docx — leitura do briefing em Word
beautifulsoup4 — processamento do HTML dos templates
pypdf — leitura de PDFs de referência para o score
SLIDE 8 — ESTRUTURA DE FASES (exemplo real)
O sistema organiza a comunicação em fases da jornada do candidato:

Fase	Momento	Exemplos de Etapas
Fase 4.1	Entrevista	Agendamento, Confirmação, Lembrete
Fase 4.2	Reagendamento	Reagendamento, Confirmação
Fase 4.3	Matrícula	Aprovado, Reprovado, Prazo
Fase 4.4	Documentação	Envio, Pendência
Fase 4.5	Pagamento	Boleto, Confirmação
Fase 4.6	Pendências	Alertas, Revisão
Cada etapa tem seu próprio template email + SMS + score independente.

SLIDE 9 — BENEFÍCIOS OPERACIONAIS
Para o time de CRM/Marketing

Produz uma régua completa a partir de um único documento Word
Preview imediato, sem precisar subir no CRM para testar
Para o time de Conteúdo

Editor integrado — edita sem precisar saber HTML
Score automático orienta revisão com critérios objetivos
Para Gestão

Menos dependência de regeneração = menor custo de tokens
Processo padronizado = previsibilidade de entrega
SLIDE 10 — INDICADORES SUGERIDOS
Para acompanhar resultado após implantação:

Tempo médio entre briefing e entrega do HTML final
Número de regenerações por etapa (ideal: 1)
Score médio dos templates entregues (meta: > 80%)
% de templates aproveitados via "Carregar HTML" (reuso)
Custo de tokens por campanha (comparar antes/depois)