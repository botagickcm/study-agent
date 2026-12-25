import httpx
from common.settings import Settings

class MoodleError (Exception):
    def __init__(self, code: str, message:str):
        super().__init__(f"{code}: {message}")
        self.code=code
class MoodleClient:
    def __init__(self, settings:Settings):
        self.url=settings.moodle_url+"/webservice/rest/server.php"
        self.token=settings.moodle_token.get_secret_value()
        self.http=httpx.AsyncClient(timeout=60)

    async def call(self, function:str, **params)-> dict:
        data = {
            "wstoken": self.token,
            "wsfunction": function,
            "moodlewsrestformat": "json",
            **params,
        }
        response = await self.http.post(self.url,data=data)
        response.raise_for_status()
        body = response.json()
        if isinstance (body, dict)and "errorcode" in body:
            raise MoodleError(body["errorcode"], body.get("message", ""))
        return body
    async def close(self):
        await self.http.aclose()






