from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from app.main import app as api

STATIC_DIR = Path(__file__).resolve().parents[1] / "static"

class SPAFiles(StaticFiles):
    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except HTTPException as error:
            if error.status_code == 404:
                return await super().get_response("index.html", scope)
            raise

server = FastAPI(lifespan=api.router.lifespan_context)
server.mount("/api", api)

if STATIC_DIR.is_dir():
    server.mount("/", SPAFiles(directory=STATIC_DIR, html=True))