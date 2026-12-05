from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.api.router import api_router
from app.database.connection import engine

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(
    title = "JARVIS API",
    description = "Personal Intelligence System",
    version = "0.0.1",
    lifespan = lifespan
)

app.include_router(api_router, prefix = "/api/v1")