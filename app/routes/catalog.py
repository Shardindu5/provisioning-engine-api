from fastapi import APIRouter, Depends
from app.models.schemas import CatalogItem
from app.deps.auth import get_current_user

router = APIRouter(prefix="/api/v1/catalog", tags=["catalog"])

CATALOG = [
    CatalogItem(
        key="resource-group",
        label="Resource Group",
        category="Foundation",
        description="Create a governed resource group with tags and naming controls.",
        parameters=[
            "subscription_id",
            "location",
            "resource_group_name",
            "cost_center",
            "owner"
        ]
    ),
    CatalogItem(
        key="vm-linux",
        label="Linux VM",
        category="Compute",
        description="Provision a Linux VM using the approved Terraform module.",
        parameters=[
            "subscription_id",
            "location",
            "resource_group_name",
            "resource_name",
            "sku_or_size"
        ]
    ),
    CatalogItem(
        key="storage-account",
        label="Storage Account",
        category="Storage",
        description="Create a storage account with secure defaults and tags.",
        parameters=[
            "subscription_id",
            "location",
            "resource_group_name",
            "resource_name",
            "sku_or_size"
        ]
    ),
    CatalogItem(
        key="aks",
        label="AKS Cluster",
        category="Containers",
        description="Deploy an AKS cluster using approved module patterns.",
        parameters=[
            "subscription_id",
            "location",
            "resource_group_name",
            "resource_name",
            "sku_or_size"
        ]
    ),
    CatalogItem(
        key="vm-windows",
        label="Windows VM",
        category="Compute",
        description="Provision a Windows Server 2022 VM with hardened defaults.",
        parameters=[
            "subscription_id",
            "location",
            "resource_group_name",
            "resource_name",
            "sku_or_size"
        ]
    ),
    CatalogItem(
        key="key-vault",
        label="Key Vault",
        category="Security",
        description="Provision an Azure Key Vault with RBAC, purge protection, and soft delete.",
        parameters=[
            "subscription_id",
            "location",
            "resource_group_name",
            "resource_name",
            "sku_or_size"
        ]
    )
]


@router.get("", response_model=list[CatalogItem])
def list_catalog(_=Depends(get_current_user)):
    return CATALOG