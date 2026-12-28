import httpx
from common.settings import Settings
from moodle_sync.schemas import ActionEvent, ActionEventsResponse, SiteInfo
import asyncio

MAX_CONCURRENT = 5
RETRIES = 3
PAGE_SIZE = 10
class MoodleError (Exception):
    def __init__(self, code: str, message:str):
        super().__init__(f"{code}: {message}")
        self.code=code

class MoodleClient:
    
    def __init__(self, settings:Settings):
        self.url=settings.moodle_url+"/webservice/rest/server.php"
        self.token=settings.moodle_token.get_secret_value()
        self.http=httpx.AsyncClient(timeout=60)
        self.limit=asyncio.Semaphore(MAX_CONCURRENT)

    async def call(self, function:str, **params)-> dict | list:
        data = {
            "wstoken": self.token,
            "wsfunction": function,
            "moodlewsrestformat": "json",
            **params,
        }
        
        for attempt in range(1, RETRIES+1):
            try:
                async with self.limit:
                    response=await self.http.post(self.url, data=data)
                response.raise_for_status()
                break
            except(httpx.TransportError, httpx.HTTPStatusError):
                print("попытка", attempt, "не удалась")
                if attempt==RETRIES:
                    raise
                await asyncio.sleep(2**attempt)
        body = response.json()
        if isinstance (body, dict)and "errorcode" in body:
            raise MoodleError(body["errorcode"], body.get("message", ""))
        return body


    
    async def close(self):
        await self.http.aclose()

    async def site_info(self) -> SiteInfo:
        data = await self.call("core_webservice_get_site_info")
        return SiteInfo.model_validate(data)

    async def action_events(self, time_from: int, time_to: int) -> list[ActionEvent]:
        res:list[ActionEvent]=[]
        after_id=0
        while True:
            data = await self.call(
                "core_calendar_get_action_events_by_timesort",
                timesortfrom=time_from,
                timesortto=time_to,
                limitnum=PAGE_SIZE,
                aftereventid=after_id
            )
            page=ActionEventsResponse.model_validate(data)
            res.extend(page.events)
            if len(page.events)<PAGE_SIZE or page.lastid is None:
                break
            after_id=page.lastid
            print("страница:", len(page.events), "событий, lastid =", page.lastid)

        return res
    
 






