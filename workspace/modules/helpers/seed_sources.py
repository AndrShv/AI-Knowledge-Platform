import asyncio
import logging
from sqlalchemy import select

from modules.config.database import AsyncSessionLocal
from modules.entity.models import DBSource
from modules.enums.enums import SourceType

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seed_sources")

INITIAL_SOURCES = [
    {
        "title": "Habr",
        "tg_channel_url": "habr_com",
        "source_type": SourceType.TG,
        "is_active": True,
    },
    {
        "title": "Python News",
        "tg_channel_url": "python_scripts",
        "source_type": SourceType.TG,
        "is_active": True,
    },
    {
        "title": "Tproger / IT",
        "tg_channel_url": "tproger1",
        "source_type": SourceType.TG,
        "is_active": True,
    },
]

async def seed_sources():
    async with AsyncSessionLocal() as session:
        for src_data in INITIAL_SOURCES:
            db_sources= select(DBSource).where(DBSource.tg_channel_url == src_data["tg_channel_url"])
            result = await session.execute(db_sources)
            existing = result.scalar_one_or_none()

            if not existing:
                source = DBSource(**src_data)
                session.add(source)
                logger.info(f"Adding source: {src_data['title']}")
            else:
                logger.info(f"Source already exists: {src_data['title']}")

        await session.commit()
    logger.info("Seeding completed successfully!")

if __name__ == "__main__":
    asyncio.run(seed_sources())