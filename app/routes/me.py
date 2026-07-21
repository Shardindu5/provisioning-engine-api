from typing import List
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.deps.auth import get_current_user, extract_roles
from app.models.schemas import CurrentUser, SubscriptionItem
from app.services.azure_arm import list_user_subscriptions_via_obo

router = APIRouter(prefix="/api/v1/me", tags=["me"])
security = HTTPBearer()


@router.get("", response_model=CurrentUser)
def get_me(user=Depends(get_current_user)):
    """
    Return profile info about the signed-in user, including whether
    they hold the approver role.
    """
    roles = extract_roles(user)
    name = user.get("name") or user.get("preferred_username") or "Unknown User"
    username = user.get("preferred_username") or user.get("upn") or "unknown"
    return CurrentUser(
        name=name,
        username=username,
        roles=roles,
        is_approver=(settings.approver_role_name in roles),
    )


@router.get("/subscriptions", response_model=List[SubscriptionItem])
def get_my_subscriptions(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    user=Depends(get_current_user),
):
    """
    Real Azure subscriptions for the signed-in user, resolved through
    backend OBO flow to ARM.
    """
    user_access_token = credentials.credentials
    if not user_access_token:
        raise HTTPException(status_code=401, detail="Missing bearer token")

    return list_user_subscriptions_via_obo(user_access_token)