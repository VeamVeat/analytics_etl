import os
from dataclasses import dataclass, field



@dataclass
class Config:
    host: str
    port: int
    token: str = field(repr=False)
    log_level: str

    @classmethod
    def from_env(cls) -> "Config":
        token = os.getenv("MOCK_API_TOKEN")
        if not token:
            raise ValueError("MOCK_API_TOKEN is required")

        return cls(
            host=os.getenv("MOCK_API_HOST", "0.0.0.0"),
            port=int(os.getenv("MOCK_API_PORT", "8000")),
            token=token,
            log_level=os.getenv("LOG_LEVEL", "INFO"),
        )
