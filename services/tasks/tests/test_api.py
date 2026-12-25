from tasks.main import app
from httpx import ASGITransport, AsyncClient

async def test_health():
    transport=ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response= await client.get("/health")
    assert response.status_code==200
    assert response.json()=={"status": "ok"}

async def test_hello_default():
    transport=ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response= await client.get("/hello")
    assert response.status_code==200
    assert response.json()=={"message": "hello Akbota"}

async def test_hello_with_name():
    transport=ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response= await client.get("/hello?name=Diana")
    assert response.status_code==200
    assert response.json()=={"message": "hello Diana"}
    
    

