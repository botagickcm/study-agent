from faststream.rabbit import RabbitQueue
from faststream.rabbit.fastapi import RabbitRouter

from common.events import ASSIGNMENT_UPSERTED, AssigmentUpserted
from common.settings import Settings

settings=Settings()
router=RabbitRouter(settings.rabbit_url)
@router.subscriber(RabbitQueue(ASSIGNMENT_UPSERTED, durable=True))
async def on_assigment(message: AssigmentUpserted):
    print("получено:", message.moodle_module_id, message.title, message.due_at, flush=True)
