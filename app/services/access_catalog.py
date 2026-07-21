CURATED_ROLES = [
    # General
    {"name": "Reader",                              "category": "General",   "description": "View all resources but no changes"},
    {"name": "Contributor",                         "category": "General",   "description": "Full manage all resources but no access grants"},
    # Compute
    {"name": "Virtual Machine Contributor",         "category": "Compute",   "description": "Manage VMs but not connected network/storage"},
    {"name": "Virtual Machine User Login",          "category": "Compute",   "description": "SSH/RDP into VMs via Entra ID"},
    {"name": "Virtual Machine Administrator Login", "category": "Compute",   "description": "Admin login to VMs via Entra ID"},
    # Storage
    {"name": "Storage Blob Data Reader",            "category": "Storage",   "description": "Read blob data"},
    {"name": "Storage Blob Data Contributor",       "category": "Storage",   "description": "Read/write/delete blob data"},
    {"name": "Storage Account Contributor",         "category": "Storage",   "description": "Manage storage accounts"},
    # Key Vault
    {"name": "Key Vault Reader",                    "category": "Security",  "description": "View KV metadata"},
    {"name": "Key Vault Secrets User",              "category": "Security",  "description": "Read secret values"},
    {"name": "Key Vault Secrets Officer",           "category": "Security",  "description": "Read/write/delete secrets"},
    {"name": "Key Vault Administrator",             "category": "Security",  "description": "Full data plane on the vault"},
    # Networking
    {"name": "Network Contributor",                 "category": "Network",   "description": "Manage networks (not access to network devices)"},
    # AKS
    {"name": "Azure Kubernetes Service Cluster User Role",  "category": "Containers", "description": "Get AKS cluster credentials"},
    {"name": "Azure Kubernetes Service RBAC Reader",        "category": "Containers", "description": "Read AKS workloads"},
    {"name": "Azure Kubernetes Service RBAC Admin",         "category": "Containers", "description": "Admin AKS workloads (excludes cluster-admin)"},
]

# Roles blocked from self-service (require ticket / admin approval)
BLOCKED_ROLES = {"Owner", "User Access Administrator", "Role Based Access Control Administrator"}