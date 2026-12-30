import asyncio
import time

from moodle_sync.lock import acquire, release
from celery import Celery
from celery.utils.log import get_task_logger
from common.settings import Settings
from moodle_sync.client import MoodleClient

app = Celery("moodle_sync", broker="amqp://study:study@localhost:5672/")
logger = get_task_logger(__name__)
settings = Settings()

app.conf.beat_schedule = {
    "sync-deadlines": {
        "task": "moodle_sync.worker.sync_deadlines",
        "schedule": 60*2*2,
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
            for event in events:
                logger.info("%s | %s | %s", event.timesort, event.course.shortname, event.name)
            return len(events)
        finally:
            await release(client.redis, "sync:deadlines")
            
    finally:
        await client.close()







# import asyncio
# import time

# from celery import Celery

# from common.settings import Settings
# from moodle_sync.client import MoodleClient
# from moodle_sync.lock import acquire, release


# settings=Settings()
# app=Celery("moodle_sync",broker=settings.rabbit_url)
# app.conf.beat_schedule={
#     "sync-deadlines": {
#         "task": "moodle_sync.worker.sync_deadlines",
#         "schedule": 2 * 60 * 60,
#     },
# }
# @app.tasks
# def sync_deadlines()->int:
#     return asyncio.run(_sync_deadlines())

# async def _sync_deadlines()->int:
#     client= MoodleClient(settings)