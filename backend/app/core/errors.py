from fastapi import Request
from fastapi.responses import JSONResponse


class ApiError(Exception):
    """Recusa com código estável para a interface e texto para a pessoa."""

    def __init__(self, code: str, message: str, status: int, headers: dict | None = None):
        super().__init__(message)
        self.code, self.message, self.status, self.headers = code, message, status, headers


async def api_error(_: Request, exc: ApiError) -> JSONResponse:
    return JSONResponse({"detail": exc.message, "code": exc.code}, exc.status, exc.headers)
