"""Erros seguros para o terminal: nunca apresentar a exceção original."""


class AppError(Exception):
    """Mensagem produzida pelo aplicativo, sem dados de credenciais."""


class ConfigurationError(AppError):
    pass


class DocumentError(AppError):
    pass


class DatabaseError(AppError):
    pass


class CompatibilityError(AppError):
    pass


class ProviderError(AppError):
    pass


def provider_error(error: Exception) -> ProviderError:
    from openai import AuthenticationError, RateLimitError

    if isinstance(error, AuthenticationError):
        return ProviderError("A OpenAI recusou a credencial. Confira a chave local.")
    if isinstance(error, RateLimitError):
        return ProviderError("Limite de requisições ou saldo da OpenAI indisponível.")
    return ProviderError("Falha na API OpenAI. Confira conexão, modelo e disponibilidade.")
