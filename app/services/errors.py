class Problem(Exception):
    """Ожидаемая ошибка сценария, переводимая контроллером в HTTP-ответ."""

    def __init__(self, message: str, status: int = 422):
        self.status = status
        super().__init__(message)
