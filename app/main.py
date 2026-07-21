from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routes.bootstrap import router as bootstrap_router
from app.routes.me import router as me_router
from app.routes.catalog import router as catalog_router
from app.routes.requests import router as requests_router
from app.routes.webhooks import router as webhooks_router
from app.services.github_status_poller import start_poller_in_background

from app.routes.access import router as access_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    start_poller_in_background()
    yield
    # Shutdown (nothing to clean up — poller is a daemon thread and dies with process)


app = FastAPI(
    title=settings.app_name,
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(bootstrap_router)
app.include_router(me_router)
app.include_router(catalog_router)
app.include_router(requests_router)
app.include_router(webhooks_router)
app.include_router(access_router)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}