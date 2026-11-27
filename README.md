# Ingestão e busca semântica com LangChain e PostgreSQL

Desafio do módulo **Introdução ao LangChain**: carregar o PDF fornecido,
armazenar embeddings no PostgreSQL com pgvector e responder perguntas pelo
terminal usando somente os trechos recuperados.

Base acadêmica: [repositório original Full Cycle](https://github.com/devfullcycle/mba-ia-desafio-ingestao-busca).
O histórico e o `document.pdf` originais foram preservados.

> Estado em 27/11/2026: implementação e validação local concluídas. A rodada
> real com OpenAI está autorizada, mas a primeira ingestão foi interrompida
> por limite/quota da API. A publicação do fork ainda depende de autorização separada.
> A entrega acadêmica ainda não está concluída. Consulte [VALIDACAO](docs/VALIDACAO.md).

## Arquitetura

```text
document.pdf -> PyPDFLoader -> chunks 1000/150 -> OpenAIEmbeddings -> PGVector
                                                                          |
pergunta CLI -> embedding da pergunta -> até 10 trechos <-------------------+
             -> prompt obrigatório + mensagem de sistema -> ChatOpenAI -> resposta
```

`src/ingest.py` lê e divide o PDF, preserva origem/página e grava IDs
determinísticos. `src/search.py` chama
`similarity_search_with_score(query, k=10)`: essa API já vetoriza a pergunta.
`src/chat.py` mantém o loop do terminal, sem memória de conversa, ferramentas
ou busca web. Configuração, vector store e prompts ficam em módulos auxiliares.

## Pré-requisitos e modelos

- Python **3.14**; validado no Windows com 3.14.2. Comandos Linux/macOS
  documentados abaixo, ainda não executados nesses sistemas.
- Docker Desktop/Engine com containers Linux e Docker Compose.
- Porta local 5432 livre. A imagem PostgreSQL 17 está fixada por digest no Compose.
- Chave **da API OpenAI**, com acesso aos modelos e saldo, para testes reais.
  A assinatura ChatGPT não é crédito de API.

Modelos: `text-embedding-3-small`, dimensão **1536**, e
`gpt-4.1-mini-2025-04-14`. São opções econômicas suficientes para o tamanho
do desafio; a disponibilidade na conta ainda precisa ser confirmada.
Preços consultados em 26/11/2026: embeddings USD 0,02/milhão de tokens;
chat USD 0,40/milhão de entrada e USD 1,60/milhão de saída.
[Modelos](https://developers.openai.com/api/docs/models/gpt-4.1-mini),
[embeddings](https://developers.openai.com/api/docs/guides/embeddings) e
[preços oficiais](https://developers.openai.com/api/docs/pricing).

`PGVector` é mantido conforme a escolha acadêmica, embora depreciado.
`langchain-community`, que fornece o PyPDFLoader recomendado no enunciado,
também está descontinuado. As versões estão fixadas e os riscos/alternativas
constam em [DECISOES_TECNICAS](docs/DECISOES_TECNICAS.md).

## Instalação

Entre na raiz deste repositório, onde estão `docker-compose.yml` e o PDF.

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Se a política do PowerShell impedir a ativação, use
`.\venv\Scripts\python.exe` no lugar de `python`. Não é necessário reduzir
a política global do Windows.

Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
test -e .env || cp .env.example .env
```

`requirements.in` contém dependências diretas; `requirements.txt` fixa
também as transitivas. Não substituir a instalação por um upgrade geral.

## Configuração local

Edite `.env` localmente. Nunca cole chaves em issues, commits ou conversas.

| Variável | Configuração |
| --- | --- |
| POSTGRES_PASSWORD | Senha longa e exclusiva para este banco; obrigatória |
| POSTGRES_USER / POSTGRES_DB | postgres / rag por padrão |
| POSTGRES_HOST / POSTGRES_PORT | 127.0.0.1 / 5432 |
| DATABASE_URL | Opcional; URL postgresql+psycopg. Se vazia, o aplicativo monta a URL com as variáveis acima |
| OPENAI_API_KEY | Sua chave pessoal da API; nunca versionar |
| ALLOW_PAID_API_CALLS | false por padrão; alterar para true somente depois de autorizar o custo |
| OPENAI_EMBEDDING_MODEL / EMBEDDING_DIMENSIONS | text-embedding-3-small / 1536 |
| OPENAI_CHAT_MODEL | gpt-4.1-mini-2025-04-14 |
| PG_VECTOR_COLLECTION_NAME | desafio_langchain |
| PDF_PATH | document.pdf; caminhos relativos são resolvidos a partir da raiz do projeto |

Variáveis de ambiente do processo prevalecem sobre `.env`. Não deixe modelos
ou chaves de outro projeto ativos no terminal. Tracing LangSmith é desativado
pelo aplicativo. A URL do serviço OpenAI é definida explicitamente no código.

Se usar DATABASE_URL, mantenha host, banco, usuário e senha coerentes com o
Compose. Senhas com caracteres especiais precisam de percent-encoding na
URL manual; deixar DATABASE_URL vazia evita essa construção manual.

## Banco, ingestão e chat

Com o Docker iniciado e `.env` configurado:

```bash
docker compose up -d
docker compose ps -a
docker compose exec -T postgres psql -U postgres -d rag -c "SELECT extversion FROM pg_extension WHERE extname='vector';"
```

Se alterar POSTGRES_USER/POSTGRES_DB, adapte também o comando de inspeção.
O serviço PostgreSQL deve ficar healthy; o bootstrap da extensão termina
com código 0. O banco aceita conexões somente em 127.0.0.1.

Após configurar a chave e autorizar chamadas pagas:

```bash
python src/ingest.py
python src/chat.py
```

A ingestão informa páginas e chunks. O PDF atual tem 34 páginas e gera
67 chunks (máximo observado: 999 caracteres). A reingestão do mesmo arquivo
atualiza os mesmos IDs, mas **gera embeddings novamente e pode cobrar de novo**.
Não há exclusão automática. Digite `sair`, Ctrl+C ou EOF para encerrar o chat.

### Casos de aceite, ainda sem execução real de LLM

Na página 3 do PDF consta SuperTechIABrazil, faturamento R$ 10.000.000,00 e
fundação em 2025. Assim, a pergunta sobre faturamento deve retornar esse
valor; ela ainda não foi validada com a OpenAI. Não confundir fundação com
ano de referência do faturamento.

Para capital da França, quantidade de clientes em 2024 ou opinião, o
resultado exigido é exatamente:

```text
Não tenho informações necessárias para responder sua pergunta.
```

O fallback em banco vazio foi executado no CLI. Isso não comprova a
avaliação de insuficiência de contexto por uma LLM real. Exemplos só serão
rotulados como respostas reais verificadas depois dessa execução.

## Testes sem cobrança

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m pytest -q --run-db
```

A primeira execução usa mocks/testes locais; a segunda exige o PostgreSQL
do Compose e usa embeddings determinísticos **simulados**. Ambas bloqueiam
rede externa nos testes. Não são testes de qualidade semântica nem de uma
LLM real. Os testes de banco usam collections `test_*`, mantendo a collection
oficial separada; os dados de teste ficam preservados para auditoria.

Nenhum teste limpa volumes ou collections automaticamente. Uma eventual
limpeza deve identificar explicitamente os dados de teste e ser autorizada.

A suíte local atual passou em 44 testes, incluindo nove controles do runner
de validação paga. `tests/live_validation.py` não é coletado pelo pytest:
ele exige autorização explícita, habilitação de API no processo e um ledger
compartilhado entre as fases ingest/chat/adversarial. Limita modelos, destinos,
requisições e uma reserva conservadora de até USD 1 antes de cada envio.
Não trocar o ledger para contornar uma fase interrompida. O relatório da
tentativa real está em [RESULTADOS_OPENAI.json](docs/RESULTADOS_OPENAI.json).

## Falhas e troca de modelo

| Situação | Ação |
| --- | --- |
| Docker daemon indisponível | Iniciar Docker Desktop/Engine e conferir contexto de containers Linux |
| Porta ocupada | Escolher outra POSTGRES_PORT no .env; o bind continua local |
| Extensão ausente | Conferir saída do bootstrap e credenciais; executar `docker compose up -d` |
| Chamadas pagas bloqueadas | Confirmar orçamento antes de habilitar ALLOW_PAID_API_CALLS |
| Erro de chave/limite/saldo | Conferir a conta da API; o aplicativo não apresenta isso como falta de informação |
| PDF vazio, ausente ou sem texto | Conferir arquivo/PDF_PATH; OCR não foi implementado |
| Modelo, PDF ou splitter alterado | Escolher outra collection; não misturar dados antigos com os novos |
| Dimensão alterada | Usar outro banco isolado, sem apagar dados existentes; recriar só a collection não altera a coluna compartilhada |

Para um banco novo com dimensão diferente, alterar POSTGRES_DB num volume
existente não cria o banco automaticamente. Planejar explicitamente o novo
banco/ambiente, preservar o anterior e validar o schema antes de ingerir.
Não executar `docker compose down -v` como solução automática.

## Limitações e segurança

- O splitter tem tamanho máximo de 1000 e overlap **alvo** de 150 caracteres;
  separadores e limites de página podem reduzir a sobreposição efetiva.
- Scores são distâncias de cosseno, com menor valor mais próximo. Não há
  limiar universal inventado para decidir se a resposta está no documento.
- O prompt obrigatório é preservado. Sistema confiável e JSON delimitam
  pergunta e contexto como dados; a LLM não recebe ferramentas nem segredos.
- Essas medidas reduzem risco, mas não garantem ausência de alucinação ou
  resistência absoluta a prompt injection. O teste adversarial real está pendente.
- O top-10 pode não recuperar o trecho necessário. Nomes parecidos, números
  e tabelas exigem validação real; um bom resultado isolado não prova cobertura.
- O projeto atende um PDF por collection e execução local. Ingestões
  concorrentes e carga de produção não foram validadas.

Documentação: [requisitos integrais](docs/REQUISITOS.md),
[decisões e fontes](docs/DECISOES_TECNICAS.md),
[evidências e pendências](docs/VALIDACAO.md), [fases](docs/FASES.md).
