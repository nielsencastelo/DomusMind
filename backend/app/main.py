from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.errors import ApiError, api_error
from app.core.redis import close_redis, get_redis
from app.core.settings import settings
from app.core.version import APP_VERSION


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: warm up Redis connection
    await get_redis()
    yield
    # Shutdown: close Redis gracefully
    await close_redis()


def create_app() -> FastAPI:
    app = FastAPI(
        title="DomusMind API",
        version=APP_VERSION,
        description="Backend do assistente doméstico inteligente DomusMind",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        # "*" with credentials lets any site read answers; only the old open mode keeps it
        allow_origins=settings.origins if settings.auth_required else ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(ApiError, api_error)
    app.include_router(api_router)

    return app


app = create_app()
