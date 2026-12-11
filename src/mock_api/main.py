import uvicorn
from fastapi import FastAPI

from mock_api.config import Config
from mock_api.routers import ads, campaigns, reports

app = FastAPI(title="Yandex Direct Mock API", version="1.0.0")
app.include_router(campaigns.router)
app.include_router(ads.router)
app.include_router(reports.router)


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


if __name__ == "__main__":
    config = Config.from_env()
    uvicorn.run(app, host=config.host, port=config.port, log_level=config.log_level.lower())
