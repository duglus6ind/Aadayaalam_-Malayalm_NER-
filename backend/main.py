from fastapi import FastAPI

app = FastAPI(title="Adayaalam")


@app.get("/")
def home():
    return {"message": "Adayaalam Backend Running"}
