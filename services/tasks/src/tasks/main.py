

from contextlib import asynccontextmanager
from tasks.consumer import router as rabbit_router
from fastapi import FastAPI, HTTPException

from tasks.db import engine

from fastapi import Depends
from sqlalchemy import select,  text
from sqlalchemy.ext.asyncio import AsyncSession

from tasks.db import Task
from tasks.deps import current_user_id, get_session
from tasks.schemas import TaskCreate, TaskOut


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()

app = FastAPI(lifespan=lifespan)
app.include_router(rabbit_router)
@app.get("/ready")
async def ready():
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ready"}




@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/hello")
async def hello(name: str = "Akbota"):
    return {"message": f"hello {name}"}

@app.post("/tasks", response_model=TaskOut,status_code=200)
async def create_task(
    body:TaskCreate,
    user_id: int=Depends(current_user_id),
    session: AsyncSession=Depends(get_session),
):
    task=Task(
        user_id=user_id,
        title=body.title,
        due_at=body.due_at,
        planned_for=body.planned_for,
        )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task

@app.get("/tasks", response_model=list[TaskOut],status_code=200)
async def get_tasks(
    user_id: int=Depends(current_user_id),
    session: AsyncSession=Depends(get_session)):
    stmt=(select (Task).where(Task.user_id==user_id).order_by(Task.due_at.asc().nulls_last()))
    res=await session.scalars(stmt)
    return res.all()

@app.patch("/tasks/{task_id}/done", response_model=TaskOut)
async def mark_done(
    task_id: int,
    user_id:int=Depends(current_user_id),
    session:AsyncSession=Depends(get_session)):
    task=await session.scalar(select(Task).where(Task.id==task_id, Task.user_id==user_id))
    if task is None:
        raise HTTPException(status_code=404, detail="task not found")
    task.done=True
    await session.commit()
    return task
