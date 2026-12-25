import asyncio

from common.settings import Settings
from moodle_sync.client import MoodleClient


async def main():
    client = MoodleClient(Settings())
    try:
        info = await client.call("core_webservice_get_site_info")
        print(info["sitename"], info["userid"])
    finally:
        await client.close()


asyncio.run(main())