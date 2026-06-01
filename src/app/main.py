from fastapi import FastAPI, HTTPException
from app.api.api import api_router

app = FastAPI(title="Hitalent Department Test")

app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def read_root():
    return {"message": "Welcome to the Hitalent Department Test API"}


@app.post("/run-tests")
def run_tests():
    import shlex
    import subprocess

    command = "pytest"
    try:
        result = subprocess.run(shlex.split(command), capture_output=True, text=True, check=True)
        return {"status": "success", "output": result.stdout}
    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=400, detail=f"Tests failed: {e.stderr}")
