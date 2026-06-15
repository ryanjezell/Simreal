from __future__ import annotations

import asyncio
from typing import Any

from fastapi import Body, FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import EngineConfig
from app.engine.simulation import SimulationController

app = FastAPI(title="Market Pilot Simulator", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

controller = SimulationController()


@app.on_event("startup")
async def startup() -> None:
    # Do not auto-start a simulation session here. The controller is
    # constructed in an idle (not running) state and a session is only
    # started when the user explicitly presses Start (POST /api/session/start),
    # via /api/session/reset, or via /api/backtest/run.
    return None


@app.on_event("shutdown")
async def shutdown() -> None:
    await controller.stop()


@app.get("/health")
async def health() -> dict[str, Any]:
    return {"status": "ok", "running": controller.running, "activity_guarantee": controller.config.cycle_interval_seconds <= 10.0}


@app.get("/api/state")
async def get_state() -> dict[str, Any]:
    return controller.state()


@app.post("/api/session/start")
async def start_session(payload: dict[str, Any] | None = Body(default=None)) -> dict[str, Any]:
    if payload:
        await controller.reset(EngineConfig.from_mapping({**controller.config.to_dict(), **payload}), autostart=True)
    else:
        await controller.start()
    return controller.state()


@app.post("/api/session/stop")
async def stop_session() -> dict[str, Any]:
    await controller.stop()
    return controller.state()


@app.post("/api/session/reset")
async def reset_session(payload: dict[str, Any] | None = Body(default=None)) -> dict[str, Any]:
    config = EngineConfig.from_mapping({**controller.config.to_dict(), **(payload or {})})
    await controller.reset(config, autostart=True)
    return controller.state()


@app.patch("/api/config")
async def update_config(payload: dict[str, Any] = Body(default_factory=dict)) -> dict[str, Any]:
    await controller.apply_config_patch(payload)
    return controller.state()


@app.post("/api/backtest/run")
async def run_backtest(payload: dict[str, Any] | None = Body(default=None)) -> dict[str, Any]:
    cycles = int((payload or {}).get("cycles", 240))
    await controller.run_backtest(cycles=cycles)
    return controller.state()


@app.websocket("/ws")
async def websocket_state(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(controller.state())
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        return
