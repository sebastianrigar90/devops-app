from fastapi import FastAPI

app = FastAPI(title="devops-app", version="1.0.0")


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "devops-app funcionando"}


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
