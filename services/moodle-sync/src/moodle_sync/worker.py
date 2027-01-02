import asyncio
import time

from faststream.rabbit import RabbitBroker, RabbitQueue
from common.events import ASSIGNMENT_UPSERTED
from moodle_sync.convert import to_message
from moodle_sync.schemas import ActionEvent

from moodle_sync.lock import acquire, release
from celery import Celery
from celery.utils.log import get_task_logger
from common.settings import Settings
from moodle_sync.client import MoodleClient


logger = get_task_logger(__name__)
settings = Settings()
app = Celery("moodle_sync", broker=settings.rabbit_url)

app.conf.beat_schedule = {
    "sync-deadlines": {
        "task": "moodle_sync.worker.sync_deadlines",
        "schedule": 60*2*60,
    },
}
@app.task
def sync_deadlines() -> int:
    
    return asyncio.run(_sync_deadlines())

async def _sync_deadlines()-> int:
    client=MoodleClient(settings)
    try:
        if not await acquire(client.redis, "sync:deadlines"):
            logger.info("синхронизация уже идёт, пропускаю")  # НОВОЕ
            return 0
        try: 
            # await asyncio.sleep(10)
            now=int(time.time())//3600*3600
            month=30*24*3600
            events= await client.action_events(now-4*month, now+3*month)
            info = await client.site_info()
            await publish_assignment(info.userid, events)
            logger.info("отправлено сообщений: %s", len(events))
                
            return len(events)
        finally:
            await release(client.redis, "sync:deadlines")
            
    finally:
        await client.close()


async def publish_assignment(user_id:int, events: list[ActionEvent])-> None:
    async with RabbitBroker(settings.rabbit_url) as broker:
        await broker.declare_queue(RabbitQueue(ASSIGNMENT_UPSERTED,durable=True))
        for event in events:
            await broker.publish(to_message(user_id,event), queue=ASSIGNMENT_UPSERTED,persist=True)



