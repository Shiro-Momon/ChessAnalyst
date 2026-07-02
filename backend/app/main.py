from contextlib import asynccontextmanager

from fastapi import FastAPI

from .db import init_db
from .routers import analyze, auth, games, stats, sync
from .services.analysis_service import worker


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    worker.start()
    yield
    worker.stop()


app = FastAPI(title="ChessAnalyst", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(sync.router)
app.include_router(games.router)
app.include_router(stats.router)
app.include_router(analyze.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
