from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://zakk@/server_store"
    invoice_output_dir: Path = Path("./invoices")

    store_name: str = "Your Server Store"
    store_email: str = ""
    store_phone: str = ""
    store_address: str = ""


settings = Settings()
