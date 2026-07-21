import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import router as api_router
from app.auth.session import install_session_middleware
from app.config import get_settings
from app.pipeline.scheduler import start_scheduler, stop_scheduler
from app.redis_client import close_redis
from app.web.routes import router as web_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.basicConfig(level=logging.INFO)
    start_scheduler()
    yield
    stop_scheduler()
    await close_redis()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="RA News", lifespan=lifespan)
    install_session_middleware(app, settings.session_secret)
    app.mount("/static", StaticFiles(directory="app/static"), name="static")
    app.include_router(api_router)
    app.include_router(web_router)
    return app


app = create_app()
