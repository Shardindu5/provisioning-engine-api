from fastapi import APIRouter
from app.models.schemas import ProvisionRequestCreate, ProvisionRequestRead
from app.services.request_store import read_requests, create_request_record, write_requests
from app.services.validation import validate_request
from app.services.github_actions import dispatch_workflow

router = APIRouter(prefix="/api/v1/requests", tags=["requests"])


@router.get("", response_model=list[ProvisionRequestRead])
def list_requests():
    return read_requests()


@router.post("", response_model=ProvisionRequestRead, status_code=201)
def create_request(payload: ProvisionRequestCreate):
    validate_request(payload)

    status = "PENDING_APPROVAL" if payload.environment == "prod" else "RUNNING"
    workflow_name = "apply-manual.yml"

    record = create_request_record({
        **payload.model_dump(),
        "status": status,
        "workflow_name": workflow_name
    })

    dispatch_workflow(record)
    return record