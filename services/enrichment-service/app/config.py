from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://meridian:meridian@localhost:5433/meridian"
    kafka_bootstrap_servers: str = "localhost:19092"
    redis_url: str = "redis://localhost:6380/0"
    openai_api_key: str = ""
    consumer_group_id: str = "enrichment-service"
    metrics_port: int = 9100
    otel_exporter_otlp_endpoint: str = ""


settings = Settings()
