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

## Estado em 26/11/2026

| Fase | Estado | Commits locais |
| --- | --- | --- |
| 1 | Concluída | ea6e893 |
| 2 | Concluída com banco real e embeddings simulados | 35285f9 |
| 3 | Concluída; respostas reais pendentes da fase 6 | fcf7df5 |
| 4 | Concluída: 44 testes passaram na atualização de 27/11 | b33bd74, 3e676d4 e testes do controle de orçamento |
| 5 | Documentação e revisão local concluídas | Commit de documentação que contém esta atualização |
| 6 | Primeira ingestão interrompida por limite/quota; perguntas não executadas | Tentativa e correção do controle de orçamento registradas |
| 7 | Aguardando auditoria atualizada e autorização de publicação | Não executada |
