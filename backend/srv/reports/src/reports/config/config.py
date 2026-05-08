from functools import lru_cache

from pydantic_settings import BaseSettings


class AppSettings(BaseSettings):
    DB_HOST: str = "localhost"
    DB_PORT: str = "5432"
    DB_NAME: str = "postgres"
    DB_USER: str = "user"
    DB_PASSWORD: str = "user"

    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    CELERY_BROKER_DB: int = 1
    CELERY_BACKEND_DB: int = 2

    SEC_USER_AGENT: str = "finance-observer 56lesha@gmail.com"
    SEC_TICKERS_URL: str = "https://www.sec.gov/files/company_tickers.json"
    SEC_COMPANY_FACTS_URL: str = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"

    PLACEHOLDER_DELAY_SECONDS: int = 3
    REPORT_HISTORY_YEARS: int = 10

    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_PUBLIC_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "reports"
    MINIO_SECURE: bool = False
    MINIO_REGION: str = "us-east-1"
    MINIO_PRESIGNED_TTL_SECONDS: int = 60 * 60 * 24 * 7

    RABBITMQ_URL: str = "amqp://guest:guest@localhost:5672/"
    RABBITMQ_EXCHANGE: str = "report.events"
    RABBITMQ_ROUTING_KEY_COMPLETED: str = "report.completed"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    GEMINI_TEMPERATURE: float = 0.2

    OUTBOX_POLL_INTERVAL_SECONDS: float = 20.0
    OUTBOX_BATCH_SIZE: int = 50

    @property
    def celery_broker_url(self) -> str:
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.CELERY_BROKER_DB}"

    @property
    def celery_backend_url(self) -> str:
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.CELERY_BACKEND_DB}"

    @property
    def redis_url(self) -> str:
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"


@lru_cache()
def get_settings() -> AppSettings:
    return AppSettings()
