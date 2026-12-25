from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str
    redis_url: str = "redis://localhost:6379/0"
    rabbit_url: str = "amqp://study:study@localhost:5672/"
    moodle_url: str = "https://moodle.nu.edu.kz"
    moodle_token: SecretStr = SecretStr("")
