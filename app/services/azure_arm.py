from typing import List
import jwt  # PyJWT
import requests
import msal
from fastapi import HTTPException

from app.core.config import settings
from app.models.schemas import SubscriptionItem

SUBSCRIPTIONS_URL = "https://management.azure.com/subscriptions?api-version=2022-12-01"


def _tenant_from_assertion(user_access_token):
    """
    Extract tid claim from the incoming user access token.
    Signature is NOT verified here because the auth dependency already validated it.
    """
    try:
        claims = jwt.decode(user_access_token, options={"verify_signature": False})
    except Exception as ex:
        raise HTTPException(status_code=401, detail="Invalid user assertion: " + str(ex))

    tid = claims.get("tid")
    if not tid:
        raise HTTPException(status_code=401, detail="Assertion missing 'tid' claim")
    return tid


def _build_msal_app(tenant_id):
    if not settings.entra_backend_client_id:
        raise HTTPException(status_code=500, detail="ENTRA_BACKEND_CLIENT_ID is not configured")
    if not settings.entra_backend_client_secret:
        raise HTTPException(status_code=500, detail="ENTRA_BACKEND_CLIENT_SECRET is not configured")

    authority = "https://login.microsoftonline.com/" + tenant_id

    return msal.ConfidentialClientApplication(
        client_id=settings.entra_backend_client_id,
        client_credential=settings.entra_backend_client_secret,
        authority=authority,
    )


def acquire_arm_token_on_behalf_of(user_access_token):
    """
    Exchange the incoming SPA user access token for an ARM access token
    via OAuth 2.0 On-Behalf-Of flow. Tenant-scoped authority is required.
    """
    try:
        tenant_id = _tenant_from_assertion(user_access_token)
        app = _build_msal_app(tenant_id)

        raw_scope = (settings.arm_scope or "https://management.azure.com/.default").strip()
        cleaned_scopes = [
            s for s in raw_scope.split()
            if s.lower() not in {"openid", "profile", "offline_access"}
        ] or ["https://management.azure.com/.default"]

        result = app.acquire_token_on_behalf_of(
            user_assertion=user_access_token,
            scopes=cleaned_scopes,
        )

        access_token = result.get("access_token")
        if not access_token:
            detail = (
                result.get("error_description")
                or result.get("error")
                or str(result)
            )
            suberror = result.get("suberror")
            if suberror:
                detail = detail + " (suberror=" + str(suberror) + ")"
            raise HTTPException(
                status_code=500,
                detail="Failed to acquire ARM token via OBO: " + str(detail),
            )

        return access_token

    except HTTPException:
        raise
    except Exception as ex:
        raise HTTPException(
            status_code=500,
            detail="OBO internal failure: " + str(ex),
        )


def list_user_subscriptions_via_obo(user_access_token):
    """
    Get real Azure subscriptions accessible to the signed-in user:
    1) OBO exchange to ARM
    2) Call ARM subscriptions list API
    """
    arm_token = acquire_arm_token_on_behalf_of(user_access_token)

    try:
        response = requests.get(
            SUBSCRIPTIONS_URL,
            headers={
                "Authorization": "Bearer " + arm_token,
                "Content-Type": "application/json",
            },
            timeout=30,
        )
    except Exception as ex:
        raise HTTPException(
            status_code=500,
            detail="Failed to call Azure ARM subscriptions API: " + str(ex),
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=500,
            detail="Failed to load subscriptions from Azure ARM: "
                   + str(response.status_code) + " " + response.text,
        )

    payload = response.json()
    items = payload.get("value", [])

    result = []
    for item in items:
        if item.get("state") == "Enabled":
            result.append(
                SubscriptionItem(
                    subscriptionId=item["subscriptionId"],
                    displayName=item.get("displayName", item["subscriptionId"]),
                    state=item.get("state"),
                    tenantId=item.get("tenantId"),
                )
            )
    return result