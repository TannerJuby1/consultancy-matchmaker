from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Local dev: values come from backend/.env (gitignored; copy .env.example). Real environment
    # variables win over the file, and the deployed app has no .env at all.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    databricks_config_profile: str = ""  # local dev: CLI profile, e.g. koantek
    # Databricks Apps also sets PORT (the web server port); bind PG port to PGPORT explicitly.
    pghost: str = ""
    pgport: int = Field(default=5432, validation_alias="PGPORT")
    pgdatabase: str = "databricks_postgres"
    pguser: str = ""
    pgpassword: str = ""  # local dev only; deployed apps mint an OAuth token instead
    pgendpoint: str = ""  # projects/<p>/branches/<b>/endpoints/<e>, used to mint the OAuth token
    warehouse_id: str = ""  # from the sql_warehouse app resource
    volume_full_name: str = ""  # catalog.schema.volume, from the uc_securable app resource
    app_role: str = ""  # Postgres role of the deployed app (its client id); seed grants it SELECT
    databricks_app_name: str = ""  # set by Databricks Apps when deployed; empty locally/tests
    # Seed-time and local-dev only (backend/.env, gitignored): the signed-in developer's identity,
    # written onto one generated consultant so the personal Home has a profile. Both must be set.
    seed_me_name: str = ""
    seed_me_email: str = ""
    database_url: str = ""  # optional override, e.g. sqlite+aiosqlite:///:memory: in tests


settings = Settings()
