from datetime import datetime


from pydantic import BaseModel


ASSIGNMENT_UPSERTED = "moodle.assignment.upserted"

class AssigmentUpserted(BaseModel):
    user_id:int
    moodle_module_id: int
    title: str
    course: str
    due_at: datetime
    url:str

