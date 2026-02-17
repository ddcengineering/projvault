from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://projvault:projvault@db:5432/projvault"
    project_dir: str = "/data/projects"
    client_dir: str = "/data/clients"
    watch_poll_interval: int = 60
    log_level: str = "info"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
