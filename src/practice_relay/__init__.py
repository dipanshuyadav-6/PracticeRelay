def main() -> None:
    """Console entry point: `uv run practice-relay`."""
    import uvicorn

    uvicorn.run("practice_relay.api.app:app", host="127.0.0.1", port=8000)
