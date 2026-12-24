from collections.abc import AsyncIterator
from sqlalchemy.ext.asyncio import AsyncSession
from tasks.db import Session


async def get_session()-> AsyncIterator[AsyncSession]:
    async with Session() as session:
        yield session


async def current_user_id()-> int:
    return 12736
