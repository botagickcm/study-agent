import asyncio

from common.settings import Settings
from moodle_sync.client import MoodleClient
from moodle_sync.lock import acquire, release


async def main():
    client = MoodleClient(Settings())
    try:
        print("первый захват:", await acquire(client.redis, "course:1002"))
        print("второй захват:", await acquire(client.redis, "course:1002"))
        await release(client.redis, "course:1002")
        print("после снятия:", await acquire(client.redis, "course:1002"))
    finally:
        await client.close()


asyncio.run(main())