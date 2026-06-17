import hashlib
import hmac
import json

from fastapi import APIRouter, Header, HTTPException, Request

from app.core.config import settings
from app.services.request_store import update_request

router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])


def verify_signature(body: bytes, signature: str | None) -> None:
    if not signature:
        raise HTTPException(status_code=401, detail="Missing X-Hub-Signature-256 header")

    expected = "sha256=" + hmac.new(
        settings.github_webhook_secret.encode("utf-8"),
        body,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected, signature):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")


def derive_request_id_from_title(title: str) -> str | None:
    if not title:
        return None
    if title.startswith("REQ-"):
        return title.split("•")[0].strip()
    return None


@router.post("/github")
async def github_webhook(
    request: Request,
    x_github_event: str | None = Header(default=None),
    x_hub_signature_256: str | None = Header(default=None),
):
    body = await request.body()
    verify_signature(body, x_hub_signature_256)

    payload = json.loads(body.decode("utf-8"))

    if x_github_event == "workflow_run":
        workflow_run = payload.get("workflow_run", {})
        title = workflow_run.get("display_title") or workflow_run.get("name") or ""
        request_id = derive_request_id_from_title(title)

        if request_id:
            status = workflow_run.get("status")
            conclusion = workflow_run.get("conclusion")
            html_url = workflow_run.get("html_url")

            if status == "completed":
                if conclusion == "success":
                    mapped = "SUCCEEDED"
                elif conclusion in ("failure", "cancelled", "timed_out"):
                    mapped = "FAILED"
                else:
                    mapped = "UNKNOWN"
            else:
                mapped = "RUNNING"

            update_request(request_id, {
                "status": mapped,
                "run_url": html_url
            })

    return {"status": "ok"}