from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.admin import router as admin_router
from app.api.admin_panel import router as admin_panel_router
from app.api.sommelier import router as sommelier_router
from app.api.boxes import router as boxes_router
from app.api.experience import router as experience_router
from app.api.pairing import router as pairing_router
from app.api.tasting import router as tasting_router
from app.api.catalog import router as catalog_router
from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.palate import router as palate_router
from app.api.billing import router as billing_router
from app.api.simulator import router as simulator_router
from app.api.subscriptions import router as subscriptions_router
from app.api.webhooks import router as webhooks_router
from app.core.config import get_settings
from app.core.exceptions import AppError


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(title=settings.app_name, version="0.1.0")

    # Libera apenas as origens listadas em CORS_ORIGINS (o front em dev roda em outra porta).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, error: AppError) -> JSONResponse:
        return JSONResponse(status_code=error.status_code, content={"detail": error.detail})

    app.include_router(health_router, prefix="/api")
    app.include_router(auth_router, prefix="/api")
    app.include_router(admin_router, prefix="/api")
    app.include_router(catalog_router, prefix="/api")
    app.include_router(palate_router, prefix="/api")
    app.include_router(simulator_router, prefix="/api")
    app.include_router(subscriptions_router, prefix="/api")
    app.include_router(billing_router, prefix="/api")
    app.include_router(webhooks_router, prefix="/api")
    app.include_router(boxes_router, prefix="/api")
    app.include_router(tasting_router, prefix="/api")
    app.include_router(pairing_router, prefix="/api")
    app.include_router(experience_router, prefix="/api")
    app.include_router(sommelier_router, prefix="/api")
    app.include_router(admin_panel_router, prefix="/api")
    return app


app = create_app()
