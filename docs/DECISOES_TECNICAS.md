# Decisões técnicas

Consulta das fontes: **26 e 27/11/2026**. Provedor e plano aprovados; rodada
paga autorizada com teto acumulado de USD 1. Publicação autorizada e
realizada em 27/11/2026, após auditoria e verificação das identidades.

## Escopo e divisão

Implementação CLI, sem servidor web, agentes ou ferramentas de execução.
Separação entre configuração, acesso ao vector store, ingestão, busca,
prompt e interação. `load_settings` resolve caminhos a partir do projeto,
oculta credenciais no repr e evita tracing externo. Mensagens técnicas
são produzidas pelo aplicativo e não reproduzem exceções brutas.

O PDF e o histórico do repositório original são preservados. Não foi
atribuída uma licença nova ao material original, que não fornece LICENSE.
O fork verdadeiro foi criado na conta pessoal e verificado na etapa de publicação.

## OpenAI e alternativa avaliada

Escolhidos `text-embedding-3-small` (1536 dimensões) e snapshot
`gpt-4.1-mini-2025-04-14`, por simplicidade e custo suficiente para o volume.
Temperatura 0, limite de 400 tokens de saída, timeout de 45 segundos e sem
retries automáticos para limitar repetições de requisições cobradas.

Preços padrão por milhão de tokens: embeddings USD 0,02; chat entrada
USD 0,40 e saída USD 1,60. Exemplo estimado: 100 perguntas com 3000 tokens
de entrada e 150 de saída, mais 15 mil tokens de ingestão e 3 mil de
embeddings de perguntas, aproximadamente USD 0,145, sem impostos.
Essa conta é uma hipótese, não uma medição ou garantia de custo.

Gemini foi avaliado como alternativa: `gemini-embedding-001` (3072 por
padrão, possível redução para 1536 com normalização) e
`gemini-3.5-flash-lite`. Tabela consultada: USD 0,15 para embeddings,
USD 0,30 de entrada e USD 2,50 de saída do chat; há camada gratuita sujeita
à conta e quotas, com uso do conteúdo para melhoria de produtos informado
nessa camada. Não foram implementados dois provedores.

`ALLOW_PAID_API_CALLS=false` evita uso acidental. A chave é local e nunca
integra o prompt, os metadados do PDF ou os logs. A permissão de uso real
não será inferida da presença de uma chave. A assinatura ChatGPT não foi
considerada saldo de API. Ambos os modelos responderam na conta em 27/11/2026.

Fontes: [OpenAI modelo](https://developers.openai.com/api/docs/models/gpt-4.1-mini),
[embeddings](https://developers.openai.com/api/docs/guides/embeddings),
[preços](https://developers.openai.com/api/docs/pricing),
[Gemini preços](https://aistudio.google.com/docs/pricing) e
[Gemini embeddings](https://aistudio.google.com/docs/embeddings).

## Dependências, depreciações e reprodutibilidade

Python 3.14.2 existente e ambiente virtual separado. As versões antigas
asyncpg 0.30.0 e psycopg-binary 3.2.9 não forneciam wheel Windows cp314
nos metadados consultados. O conjunto atualizado foi resolvido, instalado
somente de wheels, fixado em requirements.txt e reinstalado em outro venv.
requirements-dev.txt adiciona somente os componentes de teste ausentes.
Nenhum pacote foi instalado globalmente.

`PGVector` em langchain-postgres 0.0.19 é uma escolha acadêmica aprovada,
apesar da depreciação desde 0.0.14. A alternativa do mantenedor é
`PGVectorStore` + `PGEngine`; não foi feita migração silenciosa.
[Fonte oficial](https://github.com/langchain-ai/langchain-postgres).

Durante os imports, foi identificada também a descontinuação de
langchain-community. Mantido o PyPDFLoader recomendado, fixando 0.4.2 e
registrando a limitação. Para evolução além do desafio, avaliar um loader
mantido ou uma integração pequena com pypdf, mediante revisão dos requisitos.
[Anúncio do mantenedor](https://github.com/langchain-ai/langchain-community/issues/674).
Os warnings de LangSmith sobre asyncio no Python 3.14 foram registrados;
não foram ocultados nem confundidos com falhas de testes.

## Banco e Compose

Preservados PostgreSQL 17, imagem pgvector/pgvector, serviço de bootstrap
e volume persistente. Correções justificadas em relação ao upstream:

1. `entrypoint: [psql]` com argumentos separados e PGPASSWORD em environment;
   a forma anterior `/bin/sh -c` recebia somente a atribuição de senha como
   script, deixando o comando SQL em argumentos posicionais.
2. Porta publicada em 127.0.0.1; senha obrigatória fornecida pelo .env.
3. Nome do projeto Compose explícito e sem container_name global, para
   reduzir colisões com outros projetos.
4. Imagem fixada pelo digest observado, preservando a variante pg17:
   `sha256:b513c48566e4777cd3370451400000c78eda6a08131d68f4c31d4a76f27bd8fd`.

Versões verificadas: PostgreSQL 17.12 e pgvector 0.8.7. Banco healthy e
bootstrap com código 0. Nenhum volume preexistente foi apagado.

## Dimensão, idempotência e scores

A distribuição de PGVector 0.0.19 foi inspecionada antes de instalar:

- Vetores ficam numa tabela compartilhada; `embedding_length` define a
  dimensão da coluna. Apagar uma collection não recria essa coluna.
- IDs têm unicidade global. O upsert atualiza texto, embedding e metadata,
  mas não muda collection_id. Por isso o UUID determinístico inclui collection,
  modelo, dimensão, hash do PDF, página, índice e hash do chunk.
- O contrato de modelo/dimensão/splitter/hash do documento é persistido
  na collection e conferido antes da operação. Mudanças incompatíveis são
  recusadas, preservando dados. Vetores retornados são validados por dimensão
  e finitude antes da escrita.
- `similarity_search_with_score` já chama embed_query; não há vetorização
  adicional no aplicativo. A distância escolhida é cosseno, menor é melhor.
- Busca exata atende 67 chunks; não há necessidade de índice aproximado.
  O limite de 2000 dimensões de certos índices vector não é limite geral
  de armazenamento do tipo vector.

Fontes: [código PGVector](https://github.com/langchain-ai/langchain-postgres/blob/main/langchain_postgres/vectorstores.py),
[distribuição fixada](https://pypi.org/project/langchain-postgres/0.0.19/),
[pgvector](https://github.com/pgvector/pgvector).

## PDF, prompt e proteção de contexto

O hash original é
`487adc82839c525365caa5feef4c7de01be10d3375ee43c9a2dfd24331274ca8`.
São 34 páginas, todas com texto extraível. Metadados armazenados incluem
nome do arquivo, página zero-based, hash, índice do chunk e início do texto;
caminhos absolutos pessoais e metadados arbitrários do PDF não são enviados.

RecursiveCharacterTextSplitter usa len, tamanho 1000 e overlap 150. O
overlap é um alvo, não promessa de 150 em todos os pares/páginas.
[Documentação do splitter](https://docs.langchain.com/oss/python/integrations/splitters/recursive_text_splitter).

O prompt acadêmico é preservado literalmente, alterando apenas placeholders.
Uma mensagem de sistema confiável orienta a tratar contexto/pergunta como
dados. Cada trecho e a pergunta são serializados em JSON para manter limites
estruturais. JSON e system prompt não garantem imunidade a injeções; a LLM
não recebe ferramentas, acesso a arquivos, segredos, web ou histórico.

Contexto vazio produz fallback local sem LLM. Contexto semanticamente
insuficiente continua dependendo da classificação feita pela LLM.
Erros operacionais são erros, nunca fallback. Não há respostas acadêmicas
fixadas no código do aplicativo; valores esperados aparecem apenas nos testes
e documentação após confirmação no PDF.

### Correções motivadas pelos testes reais

A primeira rodada respondeu parcialmente a uma pergunta que também pedia
informação ausente. Adotado Structured Outputs com JSON Schema estrito:
`context_sufficient` booleano e `answer` textual. O aplicativo valida o
formato e aplica o fallback exato sempre que a suficiência for falsa,
descartando eventual resposta parcial. Conteúdo vazio ou formato inválido
gera erro técnico. O prompt acadêmico permanece literalmente igual;
instruções de formato estão somente no sistema complementar.

Na primeira regressão, a resposta reformulada acrescentou o ano de fundação
ao faturamento. A revisão detectou o erro que o verificador de valor sozinho
não detectava. Preservada a resposta e o resultado automático anterior;
fortalecidos o verificador e a instrução sobre cabeçalhos, atributos pedidos
e ausência de período de receita. Não foram fixados valores ou empresas no
código do chat. A regressão final passou nos 12 casos após essas correções.

As duas regressões reutilizaram os índices e a ordem dos dez chunks de cada
busca inicial. Antes do envio, texto e metadados persistidos foram comparados
com o PDF original. Assim, mediram a mudança no chat sem novos embeddings.
Não equivalem a 20 novas buscas ponta a ponta: a busca real foi exercitada
nas dez perguntas iniciais, em processo posterior às ingestões.

Structured Outputs garante estrutura de saídas completas não recusadas,
não veracidade ou classificação correta. O booleano ainda pode estar errado;
as evidências são limitadas aos casos documentados. Sem ferramentas, agentes,
dependências adicionais ou mudança de modelo.
[Documentação oficial, consultada em 27/11/2026](https://developers.openai.com/api/docs/guides/structured-outputs).

O runner intercepta httpx e httpx2, verifica o transporte do SDK e reserva
orçamento antes do envio. Para chat, inclui o corpo JSON completo (schema
incluído), margem de protocolo e até 400 tokens de saída. Histórico,
tentativas sem telemetria e regressões compartilham o teto de USD 1.
Repetição automática de fase é recusada; o runner não deve ser usado em
processos concorrentes. O CLI normal não implementa esse teto financeiro.

## Fluxo Git e fases

Commits separados por ambiente, ingestão, busca/chat, testes e documentação;
histórico original mantido. O navegador autenticado e o SSH foram conferidos
separadamente e ambos identificaram a conta pessoal de destino. O fork público
foi criado pela interface do GitHub; a API pública confirmou o vínculo com
devfullcycle/mba-ia-desafio-ingestao-busca.

Origin usa SSH para o fork pessoal; upstream permanece com push bloqueado.
O push atômico publicou main e codex/desafio-langchain preservando os commits,
sem squash, rebase ou force push. Como main era ancestral da implementação,
a atualização foi fast-forward. O conteúdo funcional não mudou nesta etapa;
nenhuma chamada OpenAI adicional foi necessária.
