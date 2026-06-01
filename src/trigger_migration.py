import httpx
import sys

def create_migration(message: str):
    try:
        response = httpx.post(f"http://localhost:8000/create-migration?message={message}")
        response.raise_for_status()
        print(response.json())
    except httpx.HTTPStatusError as e:
        print(f"Error creating migration: {e.response.text}")

def run_migration(revision: str = "head"):
    try:
        response = httpx.post(f"http://localhost:8000/run-migration?revision={revision}")
        response.raise_for_status()
        print(response.json())
    except httpx.HTTPStatusError as e:
        print(f"Error running migration: {e.response.text}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "create":
        message = sys.argv[2] if len(sys.argv) > 2 else "New migration"
        create_migration(message)
    elif len(sys.argv) > 1 and sys.argv[1] == "run":
        revision = sys.argv[2] if len(sys.argv) > 2 else "head"
        run_migration(revision)
    else:
        print("Usage: python trigger_migration.py [create|run] [message|revision]")
