from types import TracebackType

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


class DBConnection:
    def __init__(self, database_url: str) -> None:
        self.engine: Engine = create_engine(
            database_url,
            pool_pre_ping=True,
        )

    def __enter__(self) -> Engine:
        return self.engine

    def __exit__(
            self,
            exc_type: type[BaseException] | None,
            exc_value: BaseException | None,
            traceback: TracebackType | None
    ) -> None:
        self.engine.dispose()
