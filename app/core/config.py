from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Provisioning Engine API"
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    cors_origins: str = "http://localhost:5173"

    # Runtime auth/bootstrap config
    entra_spa_client_id: str = ""
    entra_authority: str = "https://login.microsoftonline.com/common"
    entra_api_scope: str = ""
    entra_api_audience: str = ""

    # Optional tenant restrictions for multitenant API validation
    allowed_tenant_ids: str = ""

    # Personal Microsoft accounts allowed or not
    allow_personal_accounts: bool = True

    # GitHub / workflow config
    github_owner: str = ""
    github_repo: str = ""
    github_workflow_file: str = "apply-manual.yml"
    github_ref: str = "main"
    github_token: str = ""
    github_webhook_secret: str = ""

    
    # New OBO settings
    entra_tenant_id: str = ""
    entra_backend_client_id: str = ""
    entra_backend_client_secret: str = ""
    arm_scope: str = "https://management.azure.com/.default"


    # Governance config
    azure_allowed_locations: str = "centralindia,eastus,westeurope"
    azure_allowed_environments: str = "dev,test,stage,prod"
    azure_allowed_template_keys: str = "resource-group,vm-linux,storage-account,aks"
    approval_required_environments: str = "stage,prod"
    approver_role_name: str = "Provisioning.Approver"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origin_list(self) -> List[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

    @property
    def allowed_locations(self) -> List[str]:
        return [x.strip() for x in self.azure_allowed_locations.split(",") if x.strip()]

    @property
    def allowed_environments(self) -> List[str]:
        return [x.strip() for x in self.azure_allowed_environments.split(",") if x.strip()]

    @property
    def allowed_template_keys(self) -> List[str]:
        return [x.strip() for x in self.azure_allowed_template_keys.split(",") if x.strip()]

    @property
    def approval_envs(self) -> List[str]:
        return [x.strip() for x in self.approval_required_environments.split(",") if x.strip()]

    @property
    def allowed_tenants(self) -> List[str]:
        return [x.strip() for x in self.allowed_tenant_ids.split(",") if x.strip()]

    @property
    def is_github_configured(self) -> bool:
        return all([
            self.github_owner,
            self.github_repo,
            self.github_workflow_file,
            self.github_ref,
            self.github_token
        ])


settings = Settings()

