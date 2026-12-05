import logging

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError

from app.database.connection import get_db

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/health")
async def health_check(
    db: AsyncSession = Depends(get_db)
):
    database_status = "online"

    try:
        await db.execute(text("SELECT 1"))

    except SQLAlchemyError:
        logger.exception("Database health check failed")
        database_status = "offline"

    return {
        "service": "JARVIS",
        "status": "online",
        "version": "0.0.1",
        "database": database_status
    }