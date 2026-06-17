from fastapi import APIRouter, Depends, HTTPException

from app.core.config import settings
from app.deps.auth import get_current_user, extract_roles
from app.models.schemas import ProvisionRequestCreate, ProvisionRequestRead
from app.services.github_actions import dispatch_workflow
from app.services.request_store import read_requests, create_request_record, update_request, get_request
from app.services.validation import validate_request, approval_required

router = APIRouter(prefix="/api/v1/requests", tags=["requests"])


@router.get("", response_model=list[ProvisionRequestRead])
def list_requests(user=Depends(get_current_user)):
    return read_requests()


@router.post("", response_model=ProvisionRequestRead, status_code=201)
def create_request(payload: ProvisionRequestCreate, user=Depends(get_current_user)):
    validate_request(payload)

    requester_upn = user.get("preferred_username") or user.get("upn") or "unknown"

    status = "PENDING_APPROVAL" if approval_required(payload.environment) else "RUNNING"
    approval_state = "WAITING" if status == "PENDING_APPROVAL" else "NOT_REQUIRED"

    record = create_request_record({
        **payload.model_dump(),
        "requester_upn": requester_upn,
        "status": status,
        "approval_state": approval_state,
        "workflow_name": settings.github_workflow_file,
        "run_url": None,
    })

    if status == "RUNNING":
        dispatch_workflow(record)

    return record


@router.post("/{request_id}/approve", response_model=ProvisionRequestRead)
def approve_existing_request(request_id: str, user=Depends(get_current_user)):
    roles = extract_roles(user)
    if settings.approver_role_name not in roles:
        raise HTTPException(status_code=403, detail="Approver role required")

    record = get_request(request_id)
    if not record:
        raise HTTPException(status_code=404, detail="Request not found")

    if record["status"] != "PENDING_APPROVAL":
        raise HTTPException(status_code=400, detail="Request is not pending approval")

    updated = update_request(request_id, {
        "status": "RUNNING",
        "approval_state": "APPROVED",
        "approved_by": user.get("preferred_username") or user.get("name") or "approver"
    })

    dispatch_workflow(updated)
    return updated


@router.post("/{request_id}/reject", response_model=ProvisionRequestRead)
def reject_existing_request(request_id: str, user=Depends(get_current_user)):
    roles = extract_roles(user)
    if settings.approver_role_name not in roles:
        raise HTTPException(status_code=403, detail="Approver role required")

    record = get_request(request_id)
    if not record:
        raise HTTPException(status_code=404, detail="Request not found")

    if record["status"] != "PENDING_APPROVAL":
        raise HTTPException(status_code=400, detail="Request is not pending approval")

    updated = update_request(request_id, {
        "status": "REJECTED",
        "approval_state": "REJECTED",
        "rejected_by": user.get("preferred_username") or user.get("name") or "approver"
    })

    return updated