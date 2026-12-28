from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Databricks Apps also sets PORT (the web server port); bind PG port to PGPORT explicitly.
    pghost: str = ""
    pgport: int = Field(default=5432, validation_alias="PGPORT")
    pgdatabase: str = "databricks_postgres"
    pguser: str = ""
    pgpassword: str = ""  # local dev only; deployed apps mint an OAuth token instead
    database_url: str = ""  # optional override, e.g. sqlite+aiosqlite:///:memory: in tests


settings = Settings()
