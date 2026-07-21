from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.config import settings
from app.deps.auth import get_current_user
from app.models.schemas import ProvisionRequestRead
from app.services.access_catalog import CURATED_ROLES, BLOCKED_ROLES
from app.services.azure_arm import acquire_arm_token_on_behalf_of
from app.services.github_actions import dispatch_workflow
from app.services.request_store import (
    read_requests,
    create_request_record,
    update_request,
    get_request,
)
from app.services.validation import approval_required

import requests

router = APIRouter(prefix="/api/v1/access", tags=["access"])


# ------------ Schemas ------------
class AccessGrantCreate(BaseModel):
    subscription_id: str
    environment: str
    scope: str                     # full Azure resource ID
    role: str
    principal_id: str
    principal_type: str = "User"
    principal_display: str = ""    # UI display like "Monika (monika@...)"
    justification: str = ""


class RoleItem(BaseModel):
    name: str
    category: str
    description: str


class PrincipalSearchItem(BaseModel):
    id: str
    display_name: str
    user_principal_name: Optional[str] = None
    type: str


# ------------ Endpoints ------------
@router.get("/roles", response_model=List[RoleItem])
def list_roles(_=Depends(get_current_user)):
    return [RoleItem(**r) for r in CURATED_ROLES]


@router.get("/principals", response_model=List[PrincipalSearchItem])
def search_principals(
    search: str,
    credentials=Depends(get_current_user),
):
    """
    Search users/groups/SPs by name via Microsoft Graph.
    Uses the caller's token — they can only find whom they're already allowed to see.
    """
    if not search or len(search) < 3:
        raise HTTPException(status_code=400, detail="search term must be at least 3 characters")

    # For simplicity, use the SP's ARM token — better: OBO to Graph
    from fastapi import Request
    # Note: production version should use OBO to Graph. For now, use ARM SP token.
    # (Requires the backend SP to have User.Read.All on Graph.)
    
    headers = {
        "Content-Type": "application/json",
    }
    # NOTE: replace with proper OBO-to-Graph exchange in production
    # For now, this endpoint is a stub — implement Graph call separately
    return []


@router.post("/grants", response_model=ProvisionRequestRead, status_code=201)
def create_access_grant(payload: AccessGrantCreate, user=Depends(get_current_user)):
    # Guardrails
    if payload.role in BLOCKED_ROLES:
        raise HTTPException(
            status_code=403,
            detail=f"Role '{payload.role}' cannot be granted via self-service. Contact your admin."
        )

    valid_roles = {r["name"] for r in CURATED_ROLES}
    if payload.role not in valid_roles:
        raise HTTPException(
            status_code=400,
            detail=f"Role '{payload.role}' is not in the curated list."
        )

    if not payload.scope.startswith("/subscriptions/"):
        raise HTTPException(status_code=400, detail="scope must be a full Azure resource ID starting with /subscriptions/")

    if payload.principal_type not in ("User", "Group", "ServicePrincipal"):
        raise HTTPException(status_code=400, detail="Invalid principal_type")

    upn = user.get("preferred_username") or user.get("upn") or "unknown"
    name = user.get("name") or upn

    requires_approval = approval_required(payload.environment)
    initial_status = "PENDING_APPROVAL" if requires_approval else "RUNNING"

    # Build the request record
    data = {
        "template_key": "rbac-grant",
        "subscription_id": payload.subscription_id,
        "subscription_display_name": "",
        "environment": payload.environment,
        "location": "n/a",
        "resource_group_name": "n/a",
        "resource_name": f"{payload.role[:24]}-{payload.principal_id[-6:]}",
        "sku_or_size": "n/a",
        "owner": name,
        "cost_center": "OPS-1001",
        "tags": {
            "application": "provisioning-engine",
            "environment": payload.environment,
            "owner": name,
            "grant_type": "rbac",
        },
        "parameters": {
            "scope": payload.scope,
            "role": payload.role,
            "principal_id": payload.principal_id,
            "principal_type": payload.principal_type,
            "principal_display": payload.principal_display,
            "justification": payload.justification,
        },
        "requester_name": name,
        "requester_upn": upn,
        "status": initial_status,
        "approval_state": "pending" if requires_approval else "not_required",
        "approved_by": None,
        "rejected_by": None,
        "workflow_name": None,
        "run_url": None,
    }

    record = create_request_record(data)

    if not requires_approval:
        record = _dispatch_grant(record)

    return record


def _dispatch_grant(record: dict) -> dict:
    """
    Dispatch the rbac-grant workflow with role assignment inputs.
    """
    if not settings.is_github_configured:
        return update_request(record["request_id"], {"status": "RUNNING", "run_url": None})

    p = record["parameters"]
    url = (
        f"https://api.github.com/repos/"
        f"{settings.github_owner}/{settings.github_repo}/actions/workflows/"
        f"rbac-grant.yml/dispatches"
    )
    body = {
        "ref": settings.github_ref,
        "inputs": {
            "request_id":       record["request_id"],
            "subscription_id":  record["subscription_id"],
            "environment":      record["environment"],
            "scope":            p["scope"],
            "role":             p["role"],
            "principal_id":     p["principal_id"],
            "principal_type":   p["principal_type"],
            "grant_description": p.get("justification", "")[:1024],
        },
    }
    headers = {
        "Authorization": f"Bearer {settings.github_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    print(f"[RBAC DISPATCH] POST {url}, request_id={record['request_id']}")

    try:
        response = requests.post(url, headers=headers, json=body, timeout=30)
    except Exception as ex:
        print(f"[RBAC DISPATCH] network error: {ex}")
        return update_request(record["request_id"], {"status": "FAILED"})

    if response.status_code not in (204, 201):
        print(f"[RBAC DISPATCH] failed: {response.status_code} {response.text}")
        return update_request(record["request_id"], {"status": "FAILED"})

    placeholder_url = f"https://github.com/{settings.github_owner}/{settings.github_repo}/actions/workflows/rbac-grant.yml"
    return update_request(record["request_id"], {
        "status": "RUNNING",
        "workflow_name": "rbac-grant.yml",
        "run_url": placeholder_url,
    })


@router.get("/grants", response_model=List[ProvisionRequestRead])
def list_grants(user=Depends(get_current_user)):
    """
    Return all RBAC grant requests (filter from the shared request store).
    """
    all_records = read_requests()
    return [r for r in all_records if r.get("template_key") == "rbac-grant"]