from fastapi import APIRouter, Depends, Header, HTTPException

from app.core.config import settings
from app.deps.auth import get_current_user, extract_roles
from app.models.schemas import CurrentUser, SubscriptionItem
from app.services.azure_arm import list_user_subscriptions

router = APIRouter(prefix="/api/v1/me", tags=["me"])


@router.get("", response_model=CurrentUser)
def get_me(user=Depends(get_current_user)):
    roles = extract_roles(user)
    name = user.get("name") or user.get("preferred_username") or "Unknown User"
    username = user.get("preferred_username") or user.get("upn") or "unknown"
    return CurrentUser(
        name=name,
        username=username,
        roles=roles,
        is_approver=settings.approver_role_name in roles
    )


@router.get("/subscriptions", response_model=list[SubscriptionItem])
def get_my_subscriptions(
    x_arm_access_token: str | None = Header(default=None),
    user=Depends(get_current_user)
):
    if not x_arm_access_token:
        raise HTTPException(status_code=400, detail="Missing X-ARM-ACCESS-TOKEN header")

    return list_user_subscriptions(x_arm_access_token)