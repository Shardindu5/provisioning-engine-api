from typing import List
import requests
from fastapi import HTTPException

from app.models.schemas import SubscriptionItem

SUBSCRIPTIONS_URL = "https://management.azure.com/subscriptions?api-version=2022-12-01"


def list_user_subscriptions(arm_access_token: str) -> List[SubscriptionItem]:
    response = requests.get(
        SUBSCRIPTIONS_URL,
        headers={
            "Authorization": f"Bearer {arm_access_token}",
            "Content-Type": "application/json"
        },
        timeout=30
    )

    if response.status_code != 200:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to load subscriptions from Azure ARM: {response.status_code} {response.text}"
        )

    payload = response.json()
    items = payload.get("value", [])

    enabled = [
        SubscriptionItem(
            subscriptionId=item["subscriptionId"],
            displayName=item.get("displayName", item["subscriptionId"]),
            state=item.get("state"),
            tenantId=item.get("tenantId")
        )
        for item in items
        if item.get("state") == "Enabled"
    ]

    return enabled