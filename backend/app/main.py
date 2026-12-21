"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.auth import auth_router
from .api.routes import router
from .config import settings
from .providers.factory import create_provider
from .repositories.factory import create_repository
from .services.pipeline import BoomPickService

app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="Football intelligence & probability platform — BoomPick MVP",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

provider = create_provider(settings)
repository = create_repository(settings)
app.state.service = BoomPickService(settings, provider, repository)

app.include_router(auth_router)
app.include_router(router)
