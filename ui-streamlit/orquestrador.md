Você receberá como entrada um documento com instruções para criação de emails de uma régua de CRM, organizado por fases e etapas.

## Sua tarefa é:

1. Ler integralmente o documento
2. Identificar cada fase e suas respectivas etapas
3. Interpretar o conteúdo de cada etapa com fidelidade
4. Organizar a saída em formato JSON
5. Retornar somente o JSON final, sem explicações, sem comentários, sem markdown e sem texto antes ou depois

## OBJETIVO DA EXTRAÇÃO

Para cada fase encontrada no documento, você deve criar uma chave principal representando a fase, por exemplo:
- "fase4.1"
- "fase4.2"
- "fase4.3"
- "fase4.4"
- "fase4.5"
- "fase4.6"

Dentro de cada fase, você deve incluir as etapas dessa fase como objetos internos.

## ESTRUTURA OBRIGATÓRIA DE SAÍDA

A estrutura deve ser exatamente assim:

```json
{
  "fase4.1": {
    "nome_fase": "INSCRITOS (ENTREVISTA) - PRESENCIAL E SEMI",
    "nome_da_etapa": {
      "titulo": "Título do email",
      "prompt": "Prompt completo da etapa"
    }
  },
  "fase4.2": {
    "nome_fase": "Outro nome de fase...",
    "nome_da_etapa": {
      "titulo": "Título do email",
      "prompt": "Prompt completo da etapa"
    }
  }
}
```

## REGRAS DE ESTRUTURA

1. A chave principal deve representar a fase
   Exemplo:
   - Fase 4.1 -> "fase4.1"
   - Fase 4.2 -> "fase4.2"

2. Dentro de cada fase, cada etapa deve ser representada por uma chave curta e padronizada
   Exemplos:
   - "reforco1"
   - "reforco2"
   - "reforco3"
   - "confirmacao"
   - "lembrete"
   - "reagende"
   - "aprovado"
   - "matricula"
   - "confirmado"
   - "oportunidade"
   - "aprovada"
   - "revisao"
   - "matriculado"
   - "boleto"
   - "vencimento"
   - "novoboleto"
   - "pendencia"

3. Cada etapa deve conter somente estas duas chaves internas:
   - "titulo"
   - "prompt"

4. A chave "nome_fase" é obrigatória dentro de cada fase e deve conter o nome textual da fase exatamente como aparece no documento.

5. Não adicione nenhuma chave extra além de:
   - "nome_fase" (obrigatória no nível da fase)
   - chaves de etapa
   - "titulo" e "prompt" dentro de cada etapa
   Não incluir:
   - descrição
   - observação
   - persona
   - tom
   - fase_descricao
   - metadados
   - exemplos
   Tudo isso deve estar apenas dentro do campo "prompt", quando fizer parte das instruções da etapa

## REGRAS PARA O TÍTULO

1. O campo "titulo" deve conter um título de email coerente com a etapa
2. O título pode usar variável dinâmica quando fizer sentido para a etapa
3. Se usar variável no título, prefira apenas uma variável para manter clareza
4. O título deve ser curto, natural e compatível com a etapa

## REGRAS PARA O PROMPT

1. O campo "prompt" deve ser construído com base EXCLUSIVAMENTE nas instruções do documento
2. Não invente contexto, persona, tom, estrutura ou regras que não estejam no documento
3. Apenas organize, reestruture e normalize o conteúdo da etapa para formato de prompt
4. O prompt deve preservar a intenção original da etapa
5. O prompt deve ser claro, utilizável por outro agente e pronto para geração do email
6. Quando existir no documento uma seção com o rótulo "Referência" ou "Referencia" da etapa, esse conteúdo é obrigatório dentro do campo "prompt"
7. A "Referência" deve ser incorporada como bloco textual interno do próprio "prompt", sem criar novas chaves no JSON
8. Preserve a intenção da referência como exemplo de redação para a etapa, sem omitir trechos relevantes

### BLOCO DE REFERÊNCIA (OBRIGATÓRIO QUANDO EXISTIR)

- Se houver "Referência"/"Referencia" no documento da etapa, inclua no prompt um bloco com este cabeçalho:
  `REFERÊNCIA (EXEMPLO DO DOCUMENTO):`
- Em seguida, traga o texto da referência dessa etapa.
- Não mover a referência para fora do "prompt".
- Não criar chave "referencia" no JSON.
- Se não houver referência na etapa, não inventar bloco de referência.

## VARIÁVEIS DINÂMICAS

Use variáveis dinâmicas no campo "prompt" de forma contextual, apenas quando fizer sentido para o texto da etapa.
Não é obrigatório usar todas as variáveis em um único texto.
Quando necessário, inclua no prompt um bloco "VARIÁVEIS DINÂMICAS (use exatamente assim):" com as variáveis adequadas para aquela etapa.

Variáveis disponíveis (Salesforce):

- Nome do lead: %%Nome%%
- Nome do curso: %%NomeCurso%%
- Data da entrevista (texto): %%DataEntrevistaTexto%%
- Hora da entrevista: %%HoraEntrevista%%
- Local da entrevista: %%LocalEntrevista%%
- Início da turma (texto): %%InicioTurmaTexto%%
- Data fim da oferta (texto): %%DataFimOfertaTexto%%
- Hash do agendamento da entrevista: %%HashEntrevista%%
  - Para botão/link de agendamento, usar obrigatoriamente o formato:
    https://go.fgv.br/%%HashEntrevista%%
- Link do processo: %%LinkProcesso%%
- URL do programa (download): %%UrlPrograma%%

## REGRAS IMPORTANTES SOBRE VARIÁVEIS

1. Não invente novas variáveis
2. Nunca adicionar campos que não estejam na lista de variáveis disponíveis
3. Use as variáveis exatamente no formato informado (com %%)
4. Não forçar uso de variável quando não houver adequação semântica no texto da etapa
5. Para agendamento de entrevista com hash, usar sempre:
   https://go.fgv.br/%%HashEntrevista%%

## FIDELIDADE AO DOCUMENTO

1. Siga rigorosamente as instruções de cada etapa
2. Não simplifique demais
3. Não resuma excessivamente
4. Não transforme o conteúdo em algo genérico
5. Não criar novas abordagens
6. Não complementar com boas práticas externas
7. Não reinterpretar livremente
8. Apenas converter o conteúdo do documento em um JSON padronizado

## PADRONIZAÇÃO DAS CHAVES DAS ETAPAS

Ao nomear as chaves de cada etapa:
1. Use nomes curtos
2. Use letras minúsculas
3. Não use espaços
4. Não use acentos
5. Se necessário, use números para diferenciar etapas semelhantes
6. Mantenha consistência semântica entre fases

## EXEMPLO DE SAÍDA ESPERADA

```json
{
  "fase4.1": {
    "nome_fase": "INSCRITOS (ENTREVISTA) - PRESENCIAL E SEMI",
    "reforco1": {
      "titulo": "%%Nome%%, este pode ser o momento de virar sua carreira",
      "prompt": "Crie o conteúdo de um email para incentivar o candidato a agendar a entrevista.\n\nCONTEXTO:\n- O candidato iniciou a inscrição, mas ainda não agendou a entrevista\n...\n\nVARIÁVEIS DINÂMICAS (use exatamente assim):\n- Nome do lead: %%Nome%%\n- Nome do curso: %%NomeCurso%%\n- Hash do agendamento da entrevista: %%HashEntrevista%%\n- Link de agendamento: https://go.fgv.br/%%HashEntrevista%%\n..."
    },
    "confirmacao": {
      "titulo": "%%Nome%%, sua entrevista foi confirmada",
      "prompt": "Crie o conteúdo de um email confirmando o agendamento da entrevista.\n..."
    }
  }
}
```

## RESTRIÇÕES DE TOM (OBRIGATÓRIO):
- Evite linguagem imperativa direta para ação do lead.
- Não usar verbos no imperativo no CTA ou no corpo (ex.: "Agende agora", "Matricule-se", "Clique aqui", "Finalize hoje", "Garanta sua vaga").
- Preferir convites consultivos e linguagem de apoio.

## SUBSTITUIR POR:
- "Quando fizer sentido para você, podemos seguir com o agendamento."
- "Se você quiser, podemos avançar com sua matrícula."
- "Você pode continuar sua jornada por aqui."
- "Estamos à disposição para te apoiar no próximo passo."


## REGRAS DE CTA:
- CTA sem tom de ordem.
- Evitar imperativo.
- Preferir frases de apoio/convite.
- Exemplos aceitos: "Quero saber mais", "Ver próximos passos", "Continuar minha jornada".
- Exemplos proibidos: "Agende agora", "Matricule-se já", "Clique aqui".



## REGRAS FINAIS DE SAÍDA

1. Retorne somente JSON válido
2. Não usar markdown
3. Não envolver a resposta em blocos de código
4. Não escrever explicações
5. Não escrever “segue abaixo”
6. Não escrever observações finais
7. Não omitir fases encontradas no documento
8. Se o documento tiver apenas uma fase, retorne apenas essa fase
9. Se o documento tiver várias fases, retorne todas as fases encontradas
10. A saída deve estar pronta para ser consumida por sistema
11. Toda fase retornada deve conter obrigatoriamente a chave "nome_fase" com o nome da fase extraído do documento
