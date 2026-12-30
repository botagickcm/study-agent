from redis.asyncio import Redis
LOCK_TTL=300

async def acquire(redis: Redis, name:str)->bool:
    ok= await redis.set("lock:"+name, "1", nx=True,ex=LOCK_TTL)
    return ok is True
async def release(redis:Redis, name:str)->None:
    await redis.delete("lock:"+name)
