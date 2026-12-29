from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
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
    database_url: str = ""  # optional override, e.g. sqlite+aiosqlite:///:memory: in tests


settings = Settings()
