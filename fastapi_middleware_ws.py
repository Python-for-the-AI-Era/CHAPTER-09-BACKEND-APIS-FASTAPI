from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from fastapi import WebSocket, WebSocketDisconnect, BackgroundTasks
import time, uuid

# ── Custom middleware ─────────────────────────────────────
class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.perf_counter()
        response = await call_next(request)
        duration = time.perf_counter() - start
        response.headers["X-Request-ID"]    = request_id
        response.headers["X-Process-Time"]  = str(duration)
        logger.info(f"{request.method} {request.url.path} → {response.status_code} ({duration:.3f}s)")
        return response

app.add_middleware(RequestIDMiddleware)

# ── WebSocket endpoint ────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.active: dict[int, WebSocket] = {}

    async def connect(self, ws: WebSocket, user_id: int):
        await ws.accept()
        self.active[user_id] = ws

    def disconnect(self, user_id: int):
        self.active.pop(user_id, None)

    async def send_to_user(self, user_id: int, data: dict):
        if ws := self.active.get(user_id):
            await ws.send_json(data)

    async def broadcast(self, data: dict):
        for ws in self.active.values():
            await ws.send_json(data)

manager = ConnectionManager()

@app.websocket("/ws/{user_id}")
async def websocket_endpoint(ws: WebSocket, user_id: int, token: str):
    await verify_ws_token(token)   # auth before accept
    await manager.connect(ws, user_id)
    try:
        while True:
            data = await ws.receive_json()
            await handle_ws_message(user_id, data)
    except WebSocketDisconnect:
        manager.disconnect(user_id)

# ── BackgroundTasks — fire and forget ─────────────────────
async def send_alert_notifications(alert_id: int, contacts: list):
    for contact in contacts:
        await send_push_notification(contact.fcm_token, alert_id)
        await send_sms(contact.phone, alert_id)

@router.post("/alerts", status_code=201)
async def create_alert(
    data       : AlertCreate,
    db         : DBDep,
    user       : AuthDep,
    background : BackgroundTasks,
):
    alert = await save_alert(db, user, data)
    contacts = await get_emergency_contacts(db, user.id)
    # This runs AFTER the response is sent — doesn't block the client
    background.add_task(send_alert_notifications, alert.id, contacts)
    return alert