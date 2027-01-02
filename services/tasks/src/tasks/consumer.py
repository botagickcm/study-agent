

from faststream.rabbit import RabbitQueue
from faststream.rabbit.fastapi import RabbitRouter
from sqlalchemy.dialects.postgresql import insert

from common.events import ASSIGNMENT_UPSERTED, AssigmentUpserted
from common.settings import Settings
from tasks.db import Session, Task

settings=Settings()
router=RabbitRouter(settings.rabbit_url)
@router.subscriber(RabbitQueue(ASSIGNMENT_UPSERTED, durable=True))
async def on_assigment(message: AssigmentUpserted):
    stmt= insert(Task).values(
        user_id=message.user_id,
        title=message.title,
        due_at=message.due_at,
        source="moodle",
        moodle_module_id=message.moodle_module_id,
        course=message.course,
        url=message.url
    )
    stmt=stmt.on_conflict_do_update(
        index_elements=[Task.moodle_module_id],
        set_={"title": stmt.excluded.title, "due_at": stmt.excluded.due_at, "course":stmt.excluded.course,"url":stmt.excluded.url,},
    )
    async with Session() as session:
        await session.execute(stmt)
        await session.commit()
    print("сохранено:", message.moodle_module_id, message.title, message.due_at, flush=True)
