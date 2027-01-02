from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field



class TaskCreate(BaseModel):
    title: str= Field(min_length=1, max_length=300)
    due_at:datetime | None =None
    planned_for: datetime | None =None

class TaskOut(BaseModel):
    model_config=ConfigDict(from_attributes=True)
    id:int
    title: str
    due_at: datetime | None
    planned_for: datetime | None
    done: bool
    source: str
    course: str | None
    url: str | None
    created_at: datetime