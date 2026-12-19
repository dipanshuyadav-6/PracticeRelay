def main() -> None:
    """Console entry point: `uv run micro-crm`."""
    import uvicorn

    uvicorn.run("micro_crm.web:app", host="127.0.0.1", port=8000)
