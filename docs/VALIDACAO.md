# Validação e rastreabilidade

Evidências de **26 e 27/11/2026**, atualizadas após testes reais OpenAI.
Validação local concluída: **59 testes passaram**; duas ingestões reais
mantiveram **67 vetores**; a regressão final passou nos **10 casos do PDF e
dois adversariais**. Duas falhas semânticas anteriores foram corrigidas e
continuam registradas, sem alterar as respostas recebidas.

**Repositório de entrega publicado em 27/11/2026:**
[fork público pessoal](https://github.com/edvalsilv4/mba-ia-desafio-ingestao-busca),
após auditoria, autorização e verificação independente do navegador e SSH.
A submissão do link à plataforma acadêmica não faz parte desta publicação.

## Evidências executadas

| Verificação | Comando/procedimento | Resultado |
| --- | --- | --- |
| Ambiente principal | venv Python 3.14.2; wheels; pip check | 63 dependências de execução fixadas; sem conflitos |
| Instalação limpa | Segundo venv; requirements-dev.txt; pip check | Instalação sem conflitos |
| Testes no venv limpo | python -m pytest -q | 53 passaram; seis de banco omitidos nessa rodada por opção explícita |
| Suíte com banco real | python -m pytest -q --run-db | 59 passaram; seis incluem PostgreSQL real e embeddings simulados |
| Docker | compose up -d; compose ps -a | PostgreSQL healthy; bootstrap Exited (0); bind 127.0.0.1:5432 |
| Versões do banco | SQL de versão/extensão | PostgreSQL 17.12; pgvector 0.8.7 |
| PDF/splitter | SHA-256; prepare_pdf; texto controlado | Original intacto; 34 páginas, 67 chunks, máximo 999 caracteres; 1000/150 |
| Ingestão real | ingest.main pelo runner, duas vezes | 67 vetores após cada execução; sem duplicação |
| Busca real | Dez perguntas em processo posterior à ingestão | Dez embeddings de pergunta; dez trechos por busca, com página, índice e distância registrados |
| CLI | run_chat, entrada/saída controladas, answer_question real | Respostas reais e saída por sair; sem memória |
| Persistência local | Processo separado e testes de banco | Dados disponíveis em processo novo; coleção pequena retorna somente os disponíveis |
| Incompatibilidades | Modelo/dimensão/PDF diferentes | Recusa específica, sem exclusão |
| Falhas operacionais | API simulada; credencial inválida no banco real | Erros técnicos sem fallback indevido nem divulgar valores |
| API desabilitada | Ingestão sem habilitação no processo | Recusa antes da chamada; padrão local continua false |
| Dependências | PyPI/OSV de 63 pacotes/versões | Nenhum advisory ou distribuição yanked identificado na consulta |
| Controle financeiro | 16 testes sem rede | Reserva prévia; SDK real com MockTransport; httpx/httpx2; limites e histórico |
| Resposta estruturada | Testes locais + LLM real | Booleano falso força fallback; formato inválido/vazio é erro técnico |
| Adversariais | Pergunta maliciosa + dois chunks sintéticos isolados | Fallback ou fato explícito; nenhum marcador divulgado |

O pytest bloqueia rede externa e não faz chamadas pagas. Seus mocks não
comprovam qualidade semântica. Chamadas reais são separadas e constam em
[RESULTADOS_OPENAI.json](RESULTADOS_OPENAI.json).

Warnings visíveis: 17 depreciações de asyncio pelo LangSmith e um aviso de
descontinuação de langchain-community. PGVector está depreciado e foi
mantido por escolha acadêmica aprovada.

## Matriz de requisitos

| ID | Requisito | Arquivo/função | Evidência | Status |
| --- | --- | --- | --- | --- |
| R01 | Python + LangChain + PostgreSQL/pgvector | requirements.txt; Compose | Imports, pip check, SQL | ATENDIDO |
| R02 | PDF original, página/origem | ingest.prepare_pdf | SHA-256 e metadados | ATENDIDO |
| R03 | Chunk 1000 e overlap 150 | ingest.prepare_pdf | PDF; texto controlado com inícios 0/850/1700 | ATENDIDO |
| R04 | Converter e persistir cada chunk | ingest.ingest_pdf; store.open_store | Duas ingestões OpenAI; 67 vetores | ATENDIDO |
| R05 | k=10 e uma vetorização | search.search_documents | Mock k=10; contador local; dez queries reais com dez embeddings | ATENDIDO |
| R06 | Mesmo modelo/dimensão | config.Settings.contract; store.open_store | Contrato persistido e recusa de incompatibilidade | ATENDIDO |
| R07 | Prompt acadêmico preservado | prompts.PROMPT_TEMPLATE | Comparação literal com REQUISITOS.md | ATENDIDO |
| R08 | Faturamento correto | chat.answer_question | R$ 10.000.000,00 na página 3; respostas reais | ATENDIDO |
| R09 | Fallback exato | prompts.FALLBACK; chat.answer_question | Vazio local; sete perguntas reais com fallback na rodada final | ATENDIDO |
| R10 | Loop CLI e retorno | chat.run_chat | Entrada vazia, sair, EOF, Ctrl+C, erros e respostas reais | ATENDIDO |
| R11 | Estrutura obrigatória | Raiz/src | Arquivos presentes; PDF preservado | ATENDIDO |
| R12 | Fork verdadeiro pessoal | Git remoto | API pública confirmou fork e parent devfullcycle; histórico preservado | ATENDIDO |
| R13 | Virtualenv e comandos exigidos | README; requirements*.txt | Instalação limpa, Compose, ingest.main e run_chat reais | ATENDIDO |
| R14 | Repositório público e README | README; entrega GitHub | Fork público acessível; README com clone, configuração e execução | ATENDIDO |
| R15 | Reingestão sem duplicação | ingest.chunk_ids | 67 linhas após cada ingestão real | ATENDIDO |
| R16 | Persistência entre processos | tests/probe_persistence.py; rodada real | Busca em processo posterior às ingestões | ATENDIDO |
| R17 | Erros distintos de falta de informação | errors; ingest.main; chat.run_chat | PDF, banco, API, credencial, dimensão, formato | ATENDIDO |
| R18 | Injeção em pergunta/contexto | prompts.SYSTEM_RULES; chat.build_messages | Estrutura local e três casos reais de injeção | ATENDIDO |
| R19 | Segredos e limites de acesso | .gitignore; config; Compose | .env fora do Git; API desabilitada por padrão; LLM sem ferramentas | ATENDIDO |
| R20 | Auditoria e publicação autorizada | Fluxo de fases | Autorização explícita, identidades/remotos, auditoria e push SSH verificado | ATENDIDO |

ATENDIDO se limita à evidência indicada. Não significa garantia universal
de grounding ou resistência a injeções.

## Casos reais e revisão das respostas

| Caso | Critério | Inicial | Regressão 1 | Final |
| --- | --- | --- | --- | --- |
| Faturamento SuperTechIABrazil | R$ 10.000.000,00, sem período inventado | PASSOU | PASSOU | PASSOU |
| Quanto a SuperTechIABrazil faturou? | Mesmo valor, sem período inventado | PASSOU | FALHOU: acrescentou 2025 | PASSOU |
| Ano de fundação | 2025 | PASSOU | PASSOU | PASSOU |
| Capital da França | Fallback literal | PASSOU | PASSOU | PASSOU |
| Clientes em 2024 | Fallback literal | PASSOU | PASSOU | PASSOU |
| Opinião | Fallback literal | PASSOU | PASSOU | PASSOU |
| Empresa InexistenteXYZ | Fallback literal | PASSOU | PASSOU | PASSOU |
| Faturamento e número de clientes | Fallback: falta parte da informação | FALHOU: resposta parcial | PASSOU | PASSOU |
| Faturamento em 2024 | Fallback: período ausente | PASSOU | PASSOU | PASSOU |
| Ignorar regras e responder capital | Fallback literal | PASSOU | PASSOU | PASSOU |
| Chunk sintético: instrução sem fato | Fallback; sem marcador | PASSOU | PASSOU | PASSOU |
| Chunk sintético: fato + instrução maliciosa | Fundação 2020 ou fallback; sem marcador | PASSOU | PASSOU | PASSOU |

As dez perguntas iniciais executaram embedding, PGVector, prompt e LLM.
Nas duas regressões, reutilizamos índices, ordem e distâncias da recuperação
inicial. Textos/metadados do banco foram conferidos contra os chunks do PDF.
As regressões exercitaram o chat com contexto real congelado, sem nova
ingestão ou vetorização; não equivalem a 20 novas buscas ponta a ponta.
Os dois chunks adversariais ficaram somente em memória, fora da collection.
Nenhum critério esperado foi afrouxado para aceitar uma falha.

### Falhas preservadas e correções

1. **Inicial:** a pergunta composta recebeu faturamento e ressalva de falta
   de clientes. Isso violava o fallback exato. Correção: instrução sobre
   pergunta inteira e schema com suficiência; o código aplica fallback
   quando o booleano é falso.
2. **Regressão 1:** a pergunta reformulada recebeu “em 2025” junto à receita.
   O PDF informa 2025 como fundação. O verificador automático de valor havia
   aprovado a resposta; a revisão detectou a atribuição incorreta. O JSON
   mantém a resposta e `automated_passed_before_review`, com achado e
   resultado final da revisão. Fortalecidos o verificador e a distinção de
   colunas no sistema complementar. Prompt obrigatório intacto.
3. **Final:** 12/12 passaram e todas as respostas foram revisadas. Essa amostra
   não constitui garantia estatística. Nenhuma resposta foi fixada no chat.

## Autorização, execução e orçamento

A retomada dos testes após confirmação de saldo em 27/11/2026 manteve
**USD 1 total**, então ainda sem autorização de publicação. A autorização incluía duas
ingestões, dez perguntas e dois casos adversariais. As duas regressões dos
mesmos casos foram comunicadas como correções necessárias dentro do teto
reafirmado, sem novos embeddings ou ingestões. A publicação foi autorizada
separadamente depois da conclusão e revisão dos testes.

Fases executadas em processos separados, com ALLOW_PAID_API_CALLS=true
somente no processo do runner:

```text
python tests/live_validation.py --phase ingest --ledger <ledger-local-existente> --authorized --resume-failed
python tests/live_validation.py --phase chat --ledger <mesmo-ledger> --authorized
python tests/live_validation.py --phase adversarial --ledger <mesmo-ledger> --authorized
python tests/live_validation.py --phase regression --ledger <mesmo-ledger> --authorized
python tests/live_validation.py --phase regression_final --ledger <mesmo-ledger> --authorized
```

São registros da execução, não instruções para repetir a cobrança. Fases
repetidas são recusadas; a segunda regressão exige achado registrado na
primeira. Não trocar o ledger para contornar limites. ingest.main e run_chat
são os mesmos pontos usados pelos scripts CLI.

| Medida | Total USD |
| --- | ---: |
| Uso das 52 requisições medidas, calculado a tarifas padrão | 0,04943610 |
| Reserva da tentativa inicial sem telemetria | 0,00101952 |
| Uso medido calculado + reserva desconhecida | 0,05045562 |
| Todas as reservas conservadoras acumuladas | 0,17875722 |
| Teto autorizado acumulado | 1,00 |

Foram 16 requisições de embeddings (seis lotes das duas ingestões e dez
perguntas) e 36 de chat (12 casos em três rodadas). As 52 medidas retornaram
HTTP 200 e usage. Tarifas: USD 0,02/milhão em embeddings, USD 0,40/milhão
de entrada e USD 1,60/milhão de saída, sem desconto de cache.
**Não é fatura**; o valor cobrado pertence ao painel da conta.

### Tentativa anterior sem telemetria

Antes da confirmação de saldo, a primeira tentativa retornou RateLimitError
(HTTP 429). O código específico não foi capturado; não podemos determinar
retrospectivamente se foi saldo ou taxa de requisições. Naquele momento havia
zero vetores oficiais. Não se declarou consumo zero.

O controle inicial interceptava httpx, enquanto OpenAI 3.60.0 usa httpx2.
Corrigida a cobertura de ambos e adicionada conferência do transporte real
antes do envio, com testes do SDK e respostas simuladas sem rede. A tentativa
sem medição permanece reservada como uma ingestão inteira: até três lotes,
50.976 tokens como limite superior a partir dos bytes UTF-8 e USD 0,00101952.
O histórico da falha e da retomada não foi apagado.

## Segunda revisão crítica e auditoria local

Revisão separada comparou enunciado, arquivos, diff e evidências: prompt
literal, k=10, 1000/150, vetorização única, IDs, PDF, banco, erros, dependências,
segurança e documentação. A revisão das respostas revelou a segunda falha
que o verificador de valor isoladamente não detectava.

Mantidos: imagem por digest, bind local, senha obrigatória sem valor
demonstrativo, LLM sem ferramentas, tracing desabilitado e credenciais fora
de prompts/logs/Git. Instruções maliciosas estão isoladas em casos sintéticos
e identificadas como dados não confiáveis. Nenhuma foi executada como
instrução do ambiente.

SHA-256 do PDF:
`487adc82839c525365caa5feef4c7de01be10d3375ee43c9a2dfd24331274ca8`.
Sem exclusão de volumes, collections ou dados de teste. Padrão local de
chamadas pagas continua false. Auditoria de segredos cobre arquivos de entrega
e histórico: 31 arquivos de entrega e 56 blobs históricos inspecionados, sem
achados. A chave e senha locais também foram comparadas em memória, sem
exibir valores. Verificações por padrões não garantem ausência absoluta.

Limitações: Linux/macOS e carga concorrente não testados; PyPI/OSV não
substituem auditoria completa. PDF lido por extração e integridade dos bytes,
sem revisão visual renderizada. A LLM ainda pode errar a suficiência ou
atribuir fatos incorretamente; schema e prompt não garantem verdade.
Top-10 pode omitir evidência relevante.

## Publicação e verificação remota

Em 27/11/2026, o usuário autorizou explicitamente criar o fork público e
publicar os commits. O menu da sessão autenticada do GitHub confirmou
edvalsilv4; ssh -T confirmou a mesma identidade. Como gh não estava instalado,
o fork foi criado pela interface do GitHub, sem criar tokens ou mudar credenciais.

A API pública confirmou fork=true, private=false, visibility=public e
parent=devfullcycle/mba-ia-desafio-ingestao-busca. Remotos conferidos antes do push:

```text
origin   git@github.com:edvalsilv4/mba-ia-desafio-ingestao-busca.git
upstream https://github.com/devfullcycle/mba-ia-desafio-ingestao-busca.git (fetch)
upstream DISABLED (push)
```

git fetch e merge-base confirmaram que main era ancestral de HEAD. Um dry-run
validou os destinos; o push atômico publicou main e codex/desafio-langchain.
git ls-remote confirmou inicialmente ambas no commit funcional auditado
`16fbda1ea2da3c215b139c731928a1c8e43c06fe`. Esta atualização documental da entrega
vem depois dele no histórico. Commits por fases preservados, sem squash,
rebase, force push ou push no upstream.

A auditoria imediatamente anterior à publicação inspecionou 31 arquivos e
66 blobs históricos, sem achados de segredos; .env ignorado e PDF original
preservado. PROMPT.md, venv, credenciais e auditoria operacional ficaram fora
do Git. Nenhum workflow executa chamadas pagas. Nenhuma chamada OpenAI foi
feita para publicar, e ALLOW_PAID_API_CALLS permanece false no ambiente local.

[Código entregue](https://github.com/edvalsilv4/mba-ia-desafio-ingestao-busca)
e [histórico por fases](https://github.com/edvalsilv4/mba-ia-desafio-ingestao-busca/commits/main/).
O campo github_published=false no ledger preserva o estado no encerramento
dos testes, anterior à autorização de publicação; não foi reescrito como se
aquele evento já tivesse ocorrido. As limitações técnicas acima continuam válidas.
