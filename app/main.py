from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routes.catalog import router as catalog_router
from app.routes.me import router as me_router
from app.routes.requests import router as requests_router
from app.routes.webhooks import router as webhooks_router

app = FastAPI(
    title=settings.app_name,
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(me_router)
app.include_router(catalog_router)
app.include_router(requests_router)
app.include_router(webhooks_router)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}