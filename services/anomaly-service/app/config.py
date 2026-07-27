from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://meridian:meridian@localhost:5433/meridian"
    kafka_bootstrap_servers: str = "localhost:19092"
    consumer_group_id: str = "anomaly-service"
    metrics_port: int = 9101
    otel_exporter_otlp_endpoint: str = ""


settings = Settings()
