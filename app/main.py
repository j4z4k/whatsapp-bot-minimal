import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

from app.dashboard.manager import dashboard_manager
from app.db.models import Base
from app.db.session import engine
from app.routers import chat, orders, whatsapp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Tabellen erstellen (für Demo — in Produktion nutze Alembic)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Datenbank-Tabellen erstellt")
    yield
    # Shutdown
    await engine.dispose()


app = FastAPI(
    title="Restaurant Bestellagent",
    description="KI-gesteuerter Bestellassistent für Restaurants",
    version="0.1.0",
    lifespan=lifespan,
)

# Routers
app.include_router(whatsapp.router)
app.include_router(orders.router)
app.include_router(chat.router)


# Dashboard
TEMPLATE_DIR = Path(__file__).parent / "dashboard" / "templates"


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    html = (TEMPLATE_DIR / "index.html").read_text()
    return HTMLResponse(html)


@app.websocket("/ws/dashboard")
async def dashboard_ws(ws: WebSocket):
    await dashboard_manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        dashboard_manager.disconnect(ws)


@app.get("/health")
async def health():
    return {"status": "ok"}
