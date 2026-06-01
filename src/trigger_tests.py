import httpx

def run_tests():
    try:
        response = httpx.post("http://localhost:8000/run-tests", timeout=120.0)
        response.raise_for_status()
        print(response.json()["output"])
    except httpx.HTTPStatusError as e:
        print(f"Error running tests: {e.response.text}")

if __name__ == "__main__":
    run_tests()
