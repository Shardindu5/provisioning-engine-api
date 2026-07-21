from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.core.config import settings

router = APIRouter(prefix="/api/v1/bootstrap", tags=["bootstrap"])


class BootstrapResponse(BaseModel):
    api_base_url: str
    entra_client_id: str
    authority: str
    api_scope: str
    login_mode: str


@router.get("", response_model=BootstrapResponse)
def get_bootstrap(request: Request):
    base_url = str(request.base_url).rstrip("/")

    return BootstrapResponse(
        api_base_url=f"{base_url}/api/v1",
        entra_client_id=settings.entra_spa_client_id,
        authority=settings.entra_authority,
        api_scope=settings.entra_api_scope,
        login_mode="popup"
    )

from app.core.config import settings

@router.get("/debug/github")
def debug_github():
    return {
        "owner": settings.github_owner or "(empty)",
        "repo": settings.github_repo or "(empty)",
        "workflow_file": settings.github_workflow_file or "(empty)",
        "ref": settings.github_ref or "(empty)",
        "token_present": bool(settings.github_token),
        "token_len": len(settings.github_token) if settings.github_token else 0,
        "webhook_secret_present": bool(settings.github_webhook_secret),
        "is_github_configured": settings.is_github_configured,
    }