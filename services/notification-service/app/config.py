from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    kafka_bootstrap_servers: str = "localhost:19092"
    redis_url: str = "redis://localhost:6380/0"
    consumer_group_id: str = "notification-service"
    metrics_port: int = 9102


settings = Settings()
