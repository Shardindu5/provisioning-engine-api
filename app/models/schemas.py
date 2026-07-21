from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field


class CatalogItem(BaseModel):
    key: str
    label: str
    category: str
    description: str
    parameters: List[str]


class CurrentUser(BaseModel):
    name: str
    username: str
    roles: List[str]
    is_approver: bool


class SubscriptionItem(BaseModel):
    subscriptionId: str
    displayName: str
    state: Optional[str] = None
    tenantId: Optional[str] = None


class ProvisionRequestCreate(BaseModel):
    template_key: str
    subscription_id: str = ""
    subscription_display_name: str = ""
    environment: str
    location: str
    resource_group_name: str
    resource_name: str
    sku_or_size: str
    owner: str
    cost_center: str
    tags: Dict[str, str]
    parameters: Dict[str, Any] = {}
    requester_name: str = Field(..., min_length=2)


class ProvisionRequestRead(BaseModel):
    request_id: str
    template_key: str
    subscription_id: str = ""
    subscription_display_name: str = ""
    environment: str
    location: str
    resource_group_name: str
    resource_name: str
    sku_or_size: str
    owner: str
    cost_center: str
    tags: Dict[str, str]
    parameters: Dict[str, Any]
    requester_name: str
    requester_upn: str
    status: str
    approval_state: Optional[str] = None
    approved_by: Optional[str] = None
    rejected_by: Optional[str] = None
    workflow_name: Optional[str] = None
    run_url: Optional[str] = None
    created_at: str