"""The ASGI entry point: uvicorn tenthdigit_api.main:app"""

from tenthdigit_api.app import create_app

app = create_app()
