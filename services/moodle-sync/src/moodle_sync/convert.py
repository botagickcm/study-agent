from urllib.parse import parse_qs, urlparse

from moodle_sync.schemas import ActionEvent

from common.events import AssigmentUpserted

def clean_title(name:str)-> str:
    return name.removesuffix(" is due").removesuffix(" should be completed")

def module_id_from_url(url:str)->int :
    query=parse_qs(urlparse(url).query)
    return int(query["id"][0])

def to_message(user_id:int, event: ActionEvent):
    return AssigmentUpserted(
        user_id=user_id,
        moodle_module_id=module_id_from_url(event.url),
        title= clean_title(event.name),
        course= event.course.shortname,
        due_at= event.timesort,
        url=event.url,
    )
