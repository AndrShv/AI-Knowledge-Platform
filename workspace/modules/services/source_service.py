from modules.entity.models import DBSource
from modules.enums.enums import SourceType
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, session


async def get_active_tg_channels(session: AsyncSession) -> list[str]:
    """
    Достает список tg_channel_id / tg_channel_url для активных источников
    """
    stmt = select(DBSource).where(
        DBSource.is_active == True,
        DBSource.source_type == SourceType.TG
    )
    result = await session.execute(stmt)
    sources = result.scalars().all()

    channels = []
    for source in sources:
        identifier = source.tg_channel_url or source.tg_channel_id
        if identifier:
            channels.append(identifier)

    return channels