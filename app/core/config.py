from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Provisioning Engine API"
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    cors_origins: str = "http://localhost:5173"

    github_owner: str
    github_repo: str
    github_workflow_file: str = "apply-manual.yml"
    github_ref: str = "main"
    github_token: str

    azure_allowed_locations: str = "centralindia,eastus,westeurope"
    azure_allowed_environments: str = "dev,test,stage,prod"
    azure_allowed_template_keys: str = "resource-group,vm-linux,storage-account,aks"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origin_list(self):
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

    @property
    def allowed_locations(self):
        return [x.strip() for x in self.azure_allowed_locations.split(",") if x.strip()]

    @property
    def allowed_environments(self):
        return [x.strip() for x in self.azure_allowed_environments.split(",") if x.strip()]

    @property
    def allowed_template_keys(self):
        return [x.strip() for x in self.azure_allowed_template_keys.split(",") if x.strip()]


settings = Settings()