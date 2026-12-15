
from common.settings import Settings

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine



settings=Settings()
engine=create_async_engine(settings.database_url)

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()

app = FastAPI(lifespan=lifespan)
@app.get("/ready")
async def ready():
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ready"}




@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/hello")
async def hello(name: str = "Akbota"):
    return {"message": f"hello {name}"}
