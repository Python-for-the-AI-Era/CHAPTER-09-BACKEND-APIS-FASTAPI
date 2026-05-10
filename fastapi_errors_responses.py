from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse, FileResponse, HTMLResponse
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
import asyncio

# ── Custom exception classes ──────────────────────────────
class AppError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code        = code
        self.message     = message
        self.status_code = status_code

class NotFoundError(AppError):
    def __init__(self, resource: str, id: int):
        super().__init__(f"{resource}_not_found", f"{resource} {id} not found", 404)

# ── Global exception handlers ─────────────────────────────
@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.code, "message": exc.message}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Customize the 422 validation error format
    errors = [
        {"field": ".".join([str(l) for l in e["loc"][1:]]), "message": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"errors": errors})

# ── Response types ────────────────────────────────────────
@router.get("/export")
async def export_csv():
    async def generate():
        yield "id,name,email\n"
        async for user in iter_users():
            yield f"{user.id},{user.name},{user.email}\n"
    return StreamingResponse(
        generate(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=users.csv"}
    )

@router.delete("/{id}", status_code=204)
async def delete_user(id: int, db: DBDep):
    await db.execute(delete(User).where(User.id == id))
    return Response(status_code=204)   # no body

# ── Response model + response_model_exclude ───────────────
@router.get("/{id}", response_model=UserProfile,
             response_model_exclude={"password"},
             response_model_exclude_none=True)    # omit None fields from JSON
async def get_user(id: int, db: DBDep):
    user = await get_user_or_404(db, id)
    return user