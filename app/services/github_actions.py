import json
import requests
from fastapi import HTTPException

from app.core.config import settings


def dispatch_workflow(request_payload: dict) -> None:
    url = (
        f"https://api.github.com/repos/"
        f"{settings.github_owner}/{settings.github_repo}/actions/workflows/"
        f"{settings.github_workflow_file}/dispatches"
    )

    body = {
        "ref": settings.github_ref,
        "inputs": {
            "request_id": request_payload["request_id"],
            "template_key": request_payload["template_key"],
            "subscription_id": request_payload["subscription_id"],
            "environment": request_payload["environment"],
            "location": request_payload["location"],
            "resource_group_name": request_payload["resource_group_name"],
            "resource_name": request_payload["resource_name"],
            "sku_or_size": request_payload["sku_or_size"],
            "owner": request_payload["owner"],
            "cost_center": request_payload["cost_center"],
            "payload_json": json.dumps(request_payload)
        }
    }

    headers = {
        "Authorization": f"Bearer {settings.github_token}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json"
    }

    response = requests.post(url, headers=headers, json=body, timeout=30)

    if response.status_code not in (204, 201):
        raise HTTPException(
            status_code=500,
            detail=f"Failed to dispatch GitHub workflow: {response.status_code} {response.text}"
        )