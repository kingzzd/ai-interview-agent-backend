class AppError(Exception):
    """业务异常，用来表示可预期的业务错误。"""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)