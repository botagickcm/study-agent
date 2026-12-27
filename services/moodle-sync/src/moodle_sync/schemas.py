from datetime import datetime

from pydantic import BaseModel

class SiteInfo(BaseModel):
    sitename:str
    userid:int

class EventCourse(BaseModel):
    id:int
    shortname:str


class ActionEvent(BaseModel):
    id: int
    name: str
    modulename: str
    instance: int
    timesort: datetime
    url: str
    course: EventCourse


class ActionEventsResponse(BaseModel):
    events: list[ActionEvent]
    lastid: int | None = None
