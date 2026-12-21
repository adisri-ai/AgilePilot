from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from core.config import Settings
from core.container import Container
from api.v1.routes import router as v1_router
from api.v1.auth_routes import router as auth_router

def create_app(container: Container | None = None) -> FastAPI:
    settings = Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.container = container or Container(settings)
        yield

    app = FastAPI(title="Spec-to-Sprint Multi-Agent API", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(v1_router)
    app.include_router(auth_router)
    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()