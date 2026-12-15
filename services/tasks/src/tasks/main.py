from fastapi import FastAPI

app= FastAPI()


@app.get("/health")
async def health():
    return {"status":"ok"}

@app.get("/hello")
async def hello(name:str="Akbota"):
    return {"message":f"hello {name}"}