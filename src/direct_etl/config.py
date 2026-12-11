import os
from dataclasses import dataclass, field



@dataclass
class DatabaseSettings:
    url: str = field(repr=False)


@dataclass
class HTTPSettings:
    url: str
    token: str = field(repr=False)
    timeout: float
    report_timeout: int


@dataclass
class AppSettings:
    name: str
    timezone: str
    log_level: str


@dataclass
class ETLSettings:
    batch_size: int


@dataclass
class Config:
    app: AppSettings
    database: DatabaseSettings
    direct_api: HTTPSettings
    etl: ETLSettings

    @classmethod
    def from_env(cls) -> "Config":
        database_url = os.getenv("DATABASE_URL")
        api_url = os.getenv("DIRECT_API_URL")
        api_token = os.getenv("DIRECT_API_TOKEN")
        if not database_url or not api_url or not api_token:
            raise ValueError("DATABASE_URL, DIRECT_API_URL and DIRECT_API_TOKEN are required")

        return cls(
            app=AppSettings(
                name=os.getenv("APP_NAME", "analytics_etl"),
                timezone=os.getenv("APP_TIMEZONE", "Europe/Moscow"),
                log_level=os.getenv("LOG_LEVEL", "INFO"),
            ),
            database=DatabaseSettings(
                url=database_url,
            ),
            direct_api=HTTPSettings(
                url=api_url,
                token=api_token,
                timeout=float(os.getenv("DIRECT_API_TIMEOUT", "30")),
                report_timeout=int(os.getenv("DIRECT_API_REPORT_TIMEOUT", "120")),
            ),
            etl=ETLSettings(
                batch_size=int(os.getenv("ETL_BATCH_SIZE", "1000")),
            ),
        )
