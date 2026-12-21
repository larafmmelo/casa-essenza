class AppError(Exception):
    """Erro de regra de negócio com status HTTP definido.

    Um único handler (registrado em app.main) transforma essas exceções em respostas JSON.
    """

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class EmailAlreadyRegisteredError(AppError):
    def __init__(self) -> None:
        super().__init__(409, "Já existe uma conta com este e-mail.")


class InvalidCredentialsError(AppError):
    # A mesma mensagem para e-mail inexistente e senha errada, para não revelar contas cadastradas.
    def __init__(self) -> None:
        super().__init__(401, "E-mail ou senha incorretos.")


class NotFoundError(AppError):
    def __init__(self, detail: str) -> None:
        super().__init__(404, detail)


class ConflictError(AppError):
    """Operação incompatível com o estado atual do recurso (HTTP 409)."""

    def __init__(self, detail: str) -> None:
        super().__init__(409, detail)
