from typing import List

from fastapi import APIRouter, Depends, HTTPException

from app.core.config import settings
from app.deps.auth import get_current_user, extract_roles
from app.models.schemas import ProvisionRequestCreate, ProvisionRequestRead
from app.services.github_actions import dispatch_workflow
from app.services.request_store import (
    read_requests,
    create_request_record,
    update_request,
    get_request,
)
from app.services.validation import validate_request, approval_required

router = APIRouter(prefix="/api/v1/requests", tags=["requests"])

@router.post("", response_model=ProvisionRequestRead, status_code=201)
def create_request(payload: ProvisionRequestCreate, user=Depends(get_current_user)):
    """
    Create a provisioning request.
    - If environment requires approval, status = PENDING_APPROVAL
    - Otherwise, status = RUNNING and GitHub workflow is dispatched (if configured)
    """
    validate_request(payload)

    name, upn = _requester_identity(user)
    requires_approval = approval_required(payload.environment)

    initial_status = "PENDING_APPROVAL" if requires_approval else "RUNNING"

    data = payload.model_dump()
    data["requester_name"] = payload.requester_name or name
    data["requester_upn"] = upn
    data["status"] = initial_status
    data["approval_state"] = "pending" if requires_approval else "not_required"
    data["approved_by"] = None
    data["rejected_by"] = None
    data["workflow_name"] = None
    data["run_url"] = None

    record = create_request_record(data)

    if not requires_approval:
        record = _safe_dispatch(record)

    return record

def _requester_identity(user):
    upn = user.get("preferred_username") or user.get("upn") or "unknown"
    name = user.get("name") or upn
    return name, upn


def _safe_dispatch(record):
    """
    Try to dispatch the GitHub workflow. If GitHub is not configured or
    dispatch fails, mark the record accordingly instead of raising 500.
    """
    if not settings.is_github_configured:
        return update_request(record["request_id"], {
            "status": "RUNNING",
            "workflow_name": settings.github_workflow_file or None,
            "run_url": None,
        })

    try:
        dispatch_workflow(record)
        return update_request(record["request_id"], {
            "status": "RUNNING",
            "workflow_name": settings.github_workflow_file,
        })
    except HTTPException as ex:
        return update_request(record["request_id"], {
            "status": "FAILED",
            "workflow_name": settings.github_workflow_file,
            "run_url": None,
            "approval_state": "dispatch_failed: " + str(ex.detail),
        })


@router.get("", response_model=List[ProvisionRequestRead])
def list_requests(user=Depends(get_current_user)):
    return read_requests()


@router.post("", response_model=ProvisionRequestRead, status_code=201)
def create_request(payload: ProvisionRequestCreate, user=Depends(get_current_user)):
    """
    Create a provisioning request.
    - If environment requires approval, status = PENDING_APPROVAL
    - Otherwise, status = RUNNING and GitHub workflow is dispatched (if configured)
    """
    validate_request(payload)

    name, upn = _requester_identity(user)
    requires_approval = approval_required(payload.environment)

    initial_status = "PENDING_APPROVAL" if requires_approval else "RUNNING"

    data = payload.model_dump()
    data["requester_name"] = payload.requester_name or name
    data["requester_upn"] = upn
    data["status"] = initial_status
    data["approval_state"] = "pending" if requires_approval else "not_required"
    data["approved_by"] = None
    data["rejected_by"] = None
    data["workflow_name"] = None
    data["run_url"] = None

    record = create_request_record(data)

    if not requires_approval:
        record = _safe_dispatch(record)

    return record


@router.post("/{request_id}/approve", response_model=ProvisionRequestRead)
def approve_existing_request(request_id: str, user=Depends(get_current_user)):
    """
    Approve a pending provisioning request.
    """
    roles = extract_roles(user)
    if settings.approver_role_name not in roles:
        raise HTTPException(status_code=403, detail="Approver role required")

    existing = get_request(request_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Request not found: " + request_id)

    if existing.get("status") != "PENDING_APPROVAL":
        raise HTTPException(
            status_code=400,
            detail="Request " + request_id + " is not pending approval (current status: "
                   + str(existing.get("status")) + ")",
        )

    _, approver_upn = _requester_identity(user)

    updated = update_request(request_id, {
        "status": "RUNNING",
        "approval_state": "approved",
        "approved_by": approver_upn,
    })

    updated = _safe_dispatch(updated)
    return updated


@router.post("/{request_id}/reject", response_model=ProvisionRequestRead)
def reject_existing_request(request_id: str, user=Depends(get_current_user)):
    """
    Reject a pending provisioning request.
    """
    roles = extract_roles(user)
    if settings.approver_role_name not in roles:
        raise HTTPException(status_code=403, detail="Approver role required")

    existing = get_request(request_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Request not found: " + request_id)

    if existing.get("status") != "PENDING_APPROVAL":
        raise HTTPException(
            status_code=400,
            detail="Request " + request_id + " is not pending approval (current status: "
                   + str(existing.get("status")) + ")",
        )

    _, rejector_upn = _requester_identity(user)

    updated = update_request(request_id, {
        "status": "REJECTED",
        "approval_state": "rejected",
        "rejected_by": rejector_upn,
    })
    return updated

def _safe_dispatch(record):
    if not settings.is_github_configured:
        return update_request(record["request_id"], {
            "status": "RUNNING",
            "workflow_name": settings.github_workflow_file or None,
            "run_url": None,
        })

    try:
        dispatch_workflow(record)
        # Build a "runs list filtered by workflow" URL as placeholder until webhook arrives
        placeholder_url = (
            f"https://github.com/{settings.github_owner}/{settings.github_repo}"
            f"/actions/workflows/{settings.github_workflow_file}"
        )
        return update_request(record["request_id"], {
            "status": "RUNNING",
            "workflow_name": settings.github_workflow_file,
            "run_url": placeholder_url,
        })
    except HTTPException as ex:
        return update_request(record["request_id"], {
            "status": "FAILED",
            "workflow_name": settings.github_workflow_file,
            "run_url": None,
            "approval_state": "dispatch_failed: " + str(ex.detail),
        })

