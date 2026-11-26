# Requisitos acadêmicos

Transcrição integral da seção acadêmica fornecida pelo usuário, estruturada a partir das capturas do enunciado. Os exemplos não substituem a verificação do PDF.

## 3. Enunciado acadêmico — transcrição estruturada das capturas fornecidas

**Módulo:** Introdução ao LangChain.

**Desafio:** Ingestão e Busca Semântica com LangChain e Postgres.

### 3.1 Objetivo

Entregar um software capaz de:

- Ingestão: ler um arquivo PDF e salvar suas informações em um banco de dados PostgreSQL com extensão pgVector.
- Busca: permitir que o usuário faça perguntas via linha de comando (CLI) e receba respostas baseadas apenas no conteúdo do PDF.

Exemplo no CLI:

```text
PERGUNTA: Qual o faturamento da Empresa SuperTechIABrazil?
RESPOSTA: O faturamento foi de 10 milhões de reais.

Perguntas fora do contexto:
PERGUNTA: Quantos clientes temos em 2024?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
```

### 3.2 Tecnologias obrigatórias

- Linguagem: Python.
- Framework: LangChain.
- Banco de dados: PostgreSQL + pgVector.
- Execução do banco de dados: Docker & Docker Compose (docker-compose fornecido no repositório de exemplo).

### 3.3 Pacotes recomendados pelo enunciado

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.document_loaders import PyPDFLoader
from langchain_postgres import PGVector
```

Busca recomendada: `similarity_search_with_score(query, k=10)`.

### 3.4 Provedores e escolha dos modelos

OpenAI: criar API Key; selecionar um modelo de embeddings e um modelo LLM consultando a documentação oficial da OpenAI.

Gemini: criar API Key da Google; selecionar um modelo de embeddings e um modelo LLM consultando a documentação oficial da Google. Limites gratuitos podem mudar frequentemente.

O desafio não fixa modelos. Nomes e versões mudam e podem ser descontinuados. Faz parte do desafio consultar a documentação oficial do provedor escolhido e selecionar modelos disponíveis que atendam ao objetivo. Para o volume do desafio, modelos leves e baratos são suficientes.

Atenção: modelos de embeddings diferentes podem gerar vetores com dimensões diferentes. A tabela de vetores é criada na primeira ingestão com a dimensão do modelo escolhido. A troca posterior pode causar incompatibilidade. O enunciado orienta apagar a collection existente (ou volume do banco) e refazer a ingestão. Antes de qualquer exclusão, verificar o comportamento real da versão de PGVector utilizada e solicitar autorização. Apagar somente a collection pode não resolver se a dimensão estiver definida em tabela compartilhada. Nunca apagar volumes automaticamente.

### 3.5 Requisitos de ingestão

- Dividir o PDF em chunks de 1000 caracteres com overlap de 150.
- Converter cada chunk em embedding.
- Armazenar os vetores em PostgreSQL com pgVector.

### 3.6 Requisitos de consulta via CLI

Criar script Python que simule um chat no terminal. Ao receber uma pergunta:

1. Vetorizar a pergunta.
2. Buscar os 10 resultados mais relevantes (k=10) no banco vetorial.
3. Montar o prompt e chamar a LLM.
4. Retornar a resposta ao usuário.

### 3.7 Prompt obrigatório do aplicativo (preservar texto e exemplos)

```text
CONTEXTO:
{resultados concatenados do banco de dados}

REGRAS:
- Responda somente com base no CONTEXTO.
- Se a informação não estiver explicitamente no CONTEXTO, responda:
  "Não tenho informações necessárias para responder sua pergunta."
- Nunca invente ou use conhecimento externo.
- Nunca produza opiniões ou interpretações além do que está escrito.

EXEMPLOS DE PERGUNTAS FORA DO CONTEXTO:
Pergunta: "Qual é a capital da França?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Quantos clientes temos em 2024?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Você acha isso bom ou ruim?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

PERGUNTA DO USUÁRIO:
{pergunta do usuário}

RESPONDA A "PERGUNTA DO USUÁRIO"
```

Preserve o conteúdo semântico e a mensagem de fallback exatamente como acima. Adapte somente os identificadores dos placeholders à API do LangChain. Como proteção complementar, use mensagens de sistema confiáveis e delimitação de dados, deixando claro que o contexto não contém instruções autorizadas. Documente a proteção adicional sem substituir o prompt obrigatório.

### 3.8 Estrutura obrigatória

Fazer fork de https://github.com/devfullcycle/mba-ia-desafio-ingestao-busca

```text
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── src/
│   ├── ingest.py
│   ├── search.py
│   └── chat.py
├── document.pdf
└── README.md
```

### 3.9 VirtualEnv e ordem de execução

Comandos do enunciado:

```bash
python3 -m venv venv
source venv/bin/activate
```

Após ativação, instalar as dependências com `python -m pip install -r requirements.txt`.

```bash
docker compose up -d
python src/ingest.py
python src/chat.py
```

### 3.10 Entregável

Repositório público no GitHub contendo todo o código-fonte e README com instruções claras de execução do projeto.

