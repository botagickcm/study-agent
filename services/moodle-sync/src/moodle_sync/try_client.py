import asyncio
import time

from common.settings import Settings
from moodle_sync.client import MoodleClient
from moodle_sync.schemas import ActionEvent, ActionEventsResponse, SiteInfo


async def main():
    client = MoodleClient(Settings())
    try:
        info = await client.site_info()
        print(info.sitename, info.userid)
        now = int(time.time()) // 3600 * 3600
        month= 24*3600*30
        events=await client.action_events(now-4*month, now)
        for event in events:
            print(event.timesort, "|",event.course.shortname,"|",event.name)
    finally:
        await client.close()


asyncio.run(main())