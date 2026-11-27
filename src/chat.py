"""Chat CLI sem ferramentas e sem memória conversacional."""

from collections.abc import Callable
import json
import sys

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from openai import OpenAIError

from config import Settings, load_settings
from errors import AppError, ConfigurationError, ProviderError, provider_error
from prompts import ANSWER_FORMAT, FALLBACK, PROMPT_TEMPLATE, SYSTEM_RULES
from search import search_documents

MAX_QUESTION_CHARACTERS = 4000


def build_messages(question: str, documents: list[Document]):
    # JSON impede que delimitadores presentes nos dados fechem a estrutura.
    context = "\n".join(json.dumps({
        "trecho": index + 1,
        "pagina": document.metadata.get("page", 0) + 1,
        "texto": document.page_content,
    }, ensure_ascii=False) for index, document in enumerate(documents))
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_RULES), ("human", PROMPT_TEMPLATE),
    ])
    return prompt.format_messages(contexto=context, pergunta=json.dumps(question, ensure_ascii=False))


def make_llm(settings: Settings) -> ChatOpenAI:
    settings.require_paid_access()
    return ChatOpenAI(
        api_key=settings.api_key, model=settings.chat_model,
        base_url="https://api.openai.com/v1", temperature=0,
        max_tokens=400, timeout=45, max_retries=0,
        model_kwargs={"response_format": ANSWER_FORMAT},
    )


def answer_question(
    question: str, settings: Settings, *, search_fn: Callable = search_documents,
    llm_factory: Callable = make_llm,
) -> str:
    question = question.strip()
    if not question:
        return FALLBACK
    if len(question) > MAX_QUESTION_CHARACTERS:
        raise ConfigurationError("Pergunta muito longa. Use até 4.000 caracteres.")
    results = search_fn(question, settings)
    documents = [doc for doc, _ in results if doc.page_content.strip()]
    if not documents:
        return FALLBACK
    try:
        response = llm_factory(settings).invoke(build_messages(question, documents))
    except OpenAIError as error:
        raise provider_error(error) from error
    if not isinstance(response.content, str) or not response.content.strip():
        raise ProviderError("A OpenAI retornou uma resposta vazia ou incompatível.")
    try:
        result = json.loads(response.content)
    except json.JSONDecodeError as error:
        raise ProviderError("A OpenAI retornou uma resposta com formato inválido.") from error
    if (not isinstance(result, dict)
            or set(result) != {"context_sufficient", "answer"}
            or type(result["context_sufficient"]) is not bool
            or not isinstance(result["answer"], str)):
        raise ProviderError("A OpenAI retornou uma resposta com formato inválido.")
    # A decisão semântica continua sendo da LLM; o fallback é aplicado pelo código.
    if not result["context_sufficient"]:
        return FALLBACK
    if not result["answer"].strip():
        raise ProviderError("A OpenAI retornou uma resposta vazia ou incompatível.")
    return result["answer"].strip()


def run_chat(
    settings: Settings, *, input_fn: Callable = input, output_fn: Callable = print,
    answer_fn: Callable = answer_question,
) -> int:
    output_fn("Chat do PDF. Digite sair para encerrar.")
    while True:
        try:
            question = input_fn("PERGUNTA: ").strip()
            if question.casefold() == "sair":
                output_fn("Chat encerrado.")
                return 0
            if not question:
                output_fn("Digite uma pergunta ou sair.")
                continue
            output_fn("RESPOSTA: " + answer_fn(question, settings))
        except (EOFError, KeyboardInterrupt):
            output_fn("\nChat encerrado.")
            return 0
        except AppError as error:
            output_fn(f"ERRO: {error}")
        except Exception:
            output_fn("ERRO: Falha inesperada na consulta. Confira configuração e versões.")


def main() -> int:
    try:
        return run_chat(load_settings())
    except AppError as error:
        print(f"ERRO: {error}", file=sys.stderr)
        return 1
    except Exception:
        print("ERRO: Não foi possível iniciar o chat.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
