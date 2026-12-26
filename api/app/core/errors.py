from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class ProviderConfigurationError(RuntimeError):
    """Raised when a live market data provider is configured without valid credentials."""


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProviderConfigurationError)
    async def provider_config_handler(_request: Request, exc: ProviderConfigurationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": str(exc), "code": "provider_configuration_error"},
        )
