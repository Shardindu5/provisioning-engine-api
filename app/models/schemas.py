from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field


class CatalogItem(BaseModel):
    key: str
    label: str
    category: str
    description: str
    parameters: List[str]


class ProvisionRequestCreate(BaseModel):
    requester: str = Field(..., min_length=2)
    template_key: str
    subscription_id: str
    environment: str
    location: str
    resource_group_name: str
    resource_name: str
    sku_or_size: str
    owner: str
    cost_center: str
    tags: Dict[str, str]
    parameters: Dict[str, Any] = {}


class ProvisionRequestRead(BaseModel):
    request_id: str
    requester: str
    template_key: str
    subscription_id: str
    environment: str
    location: str
    resource_group_name: str
    resource_name: str
    sku_or_size: str
    owner: str
    cost_center: str
    tags: Dict[str, str]
    parameters: Dict[str, Any]
    status: str
    workflow_name: Optional[str] = None
    created_at: str