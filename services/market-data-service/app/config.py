from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://meridian:meridian@localhost:5433/meridian"
    kafka_bootstrap_servers: str = "localhost:19092"
    market_data_api_key: str = ""
    market_data_base_url: str = "https://api.twelvedata.com"
    poll_interval_seconds: int = 300
    metrics_port: int = 9103


settings = Settings()
