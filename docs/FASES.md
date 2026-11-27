# Fases do desafio

O histórico original será preservado. O desenvolvimento usa commits locais
por responsabilidade; a publicação do fork pessoal depende de auditoria e
autorização específica. Nenhuma chamada paga faz parte da preparação local.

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

| Fase | Estado | Commits locais |
| --- | --- | --- |
| 1 | Concluída | ea6e893 |
| 2 | Concluída; duas ingestões reais mantiveram 67 vetores | 35285f9 e evidências da fase 6 |
| 3 | Concluída; correções semânticas validadas na fase 6 | fcf7df5, 9b99afa |
| 4 | Concluída: 59 testes passaram; 53 no venv limpo sem banco | b33bd74, 3e676d4, 3796311 |
| 5 | Documentação e revisão local concluídas | Commit de documentação que contém esta atualização |
| 6 | Concluída: ingestão, reingestão, dez buscas reais, dois casos adversariais; duas correções e regressão final 12/12 | 31ccc56, 9b99afa, 3796311 e commit destas evidências |
| 7 | Auditoria local atualizada; aguardando autorização de publicação | Não executada; nenhum fork criado |

A tentativa inicial HTTP 429 e as duas falhas semânticas foram preservadas.
Uso calculado nas 52 requisições medidas: USD 0,04943610. Com reserva da
tentativa sem telemetria: USD 0,05045562, dentro de USD 1 acumulado.
Não houve nova ingestão nem embeddings nas regressões. Nenhum commit
local desta fase foi publicado no GitHub.
