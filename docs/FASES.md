# Fases do desafio

O histórico original foi preservado. O desenvolvimento foi organizado em
commits por responsabilidade e publicado no fork pessoal após auditoria e
autorização específica. A publicação não realizou chamadas pagas adicionais.

| Fase | Entrega | Verificação | Commit planejado |
| --- | --- | --- | --- |
| 1 | Ambiente isolado, dependências, Compose e proteção de segredos | pip check; PostgreSQL saudável; extensão vector | chore: prepara ambiente isolado e banco pgvector |
| 2 | Configuração, ingestão, metadados e reingestão idempotente | PDF original; splitter 1000/150; banco real com embeddings simulados | feat: implementa ingestão segura e idempotente do PDF |
| 3 | Busca k=10, prompt obrigatório e chat CLI | Uma vetorização; fallback; erros; saída do CLI | feat: implementa busca semântica e chat restrito ao PDF |
| 4 | Testes de falhas, persistência e segurança | Testes unitários e integração local; nenhuma API paga | test: valida contratos RAG e integração local |
| 5 | README, requisitos, decisões e rastreabilidade | Instalação limpa; auditoria de código, dependências e Git | docs: registra execução e evidências do desafio |
| 6 | Integração real OpenAI | Somente após chave local e autorização de custo | test: registra validação real com OpenAI |
| 7 | Fork público e publicação | Auditoria final; autorização; conta, remotos e commit remoto conferidos | Publicar os commits anteriores sem force push |

Os commits das fases 1 a 5 não significam entrega acadêmica concluída.
Resultados com embeddings simulados não comprovam a qualidade da busca real
nem o grounding da LLM. Consulte VALIDACAO.md para o estado efetivo dos testes.

## Estado em 27/11/2026

| Fase | Estado | Commits publicados |
| --- | --- | --- |
| 1 | Concluída | ea6e893 |
| 2 | Concluída; duas ingestões reais mantiveram 67 vetores | 35285f9 e evidências da fase 6 |
| 3 | Concluída; correções semânticas validadas na fase 6 | fcf7df5, 9b99afa |
| 4 | Concluída: 59 testes passaram; 53 no venv limpo sem banco | b33bd74, 3e676d4, 3796311 |
| 5 | Documentação e revisão local concluídas | ebb567c, 16fbda1 |
| 6 | Concluída: ingestão, reingestão, dez buscas reais, dois casos adversariais; duas correções e regressão final 12/12 | f566c0a, 31ccc56, 9b99afa, 3796311, 16fbda1 |
| 7 | Concluída: fork público, identidades verificadas, push SSH e refs remotas conferidas | Histórico anterior preservado e commit desta atualização de entrega |

A tentativa inicial HTTP 429 e as duas falhas semânticas foram preservadas.
Uso calculado nas 52 requisições medidas: USD 0,04943610. Com reserva da
tentativa sem telemetria: USD 0,05045562, dentro de USD 1 acumulado.
Não houve nova ingestão nem embeddings nas regressões. O histórico foi
publicado em main e codex/desafio-langchain, sem reescrita ou force push.

Entrega: [fork público](https://github.com/edvalsilv4/mba-ia-desafio-ingestao-busca).
O commit funcional auditado e inicialmente publicado é
[16fbda1](https://github.com/edvalsilv4/mba-ia-desafio-ingestao-busca/commit/16fbda1ea2da3c215b139c731928a1c8e43c06fe).
A atualização documental da fase 7 vem em seguida no histórico.
