import re
from fastapi import HTTPException

from app.core.config import settings
from app.models.schemas import ProvisionRequestCreate


def validate_request(payload: ProvisionRequestCreate) -> None:
    if payload.template_key not in settings.allowed_template_keys:
        raise HTTPException(status_code=400, detail=f"Unsupported template_key: {payload.template_key}")

    if payload.environment not in settings.allowed_environments:
        raise HTTPException(status_code=400, detail=f"Unsupported environment: {payload.environment}")

    if payload.location not in settings.allowed_locations:
        raise HTTPException(status_code=400, detail=f"Unsupported location: {payload.location}")

    if not re.match(r"^[a-zA-Z0-9-_]{3,80}$", payload.resource_group_name):
        raise HTTPException(status_code=400, detail="Invalid resource_group_name format")

    if not re.match(r"^[a-zA-Z0-9-_]{3,80}$", payload.resource_name):
        raise HTTPException(status_code=400, detail="Invalid resource_name format")

    required_tags = ["application", "owner", "environment"]
    for tag in required_tags:
        if tag not in payload.tags or not payload.tags[tag]:
            raise HTTPException(status_code=400, detail=f"Missing required tag: {tag}")


def approval_required(environment: str) -> bool:
    return environment in settings.approval_envs