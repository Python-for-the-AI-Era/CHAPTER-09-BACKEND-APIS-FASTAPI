from fastapi import (
    APIRouter, Path, Query, Header, Cookie, Body,
    Form, File, UploadFile, Depends, Request, Response,
    status, HTTPException, BackgroundTasks
)
from typing import Annotated
from pydantic import BaseModel, Field

router = APIRouter(prefix="/users", tags=["users"])

# ── Path parameters ───────────────────────────────────────
@router.get("/{user_id}")
async def get_user(
    user_id: Annotated[int, Path(ge=1, description="User's ID")],
):
    ...

# ── Query parameters ──────────────────────────────────────
@router.get("/")
async def list_users(
    page    : Annotated[int, Query(ge=1, default=1)],
    limit   : Annotated[int, Query(ge=1, le=100, default=20)],
    search  : Annotated[str | None, Query(min_length=2)] = None,
    sort_by : Annotated[str, Query(pattern="^(name|created_at|score)$")] = "created_at",
    active  : bool | None = None,   # ?active=true / ?active=false
    tags    : list[str] = Query(default=[]),  # ?tags=a&tags=b → ["a","b"]
):
    ...

# ── Header & Cookie parameters ────────────────────────────
@router.get("/me")
async def get_me(
    authorization : Annotated[str, Header()],                # Authorization: Bearer ...
    x_request_id  : Annotated[str | None, Header()] = None, # X-Request-Id
    session_token : Annotated[str | None, Cookie()] = None, # session_token cookie
):
    # Header names are normalized: X-My-Header → x_my_header
    ...

# ── Request body — Pydantic model ─────────────────────────
class UserCreate(BaseModel):
    email    : str = Field(pattern=r"^[^@]+@[^@]+\.[^@]+$")
    name     : str = Field(min_length=2, max_length=100)
    phone    : str | None = None
    role     : str = Field(default="user", pattern="^(user|admin|viewer)$")

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_user(data: UserCreate):  # body parsed + validated automatically
    ...

# ── Multiple body params — Body() needed ──────────────────
@router.post("/transfer")
async def transfer(
    user    : Annotated[UserCreate, Body(embed=True)],   # {"user": {...}}
    amount  : Annotated[float,      Body(gt=0)],
):
    ...

# ── File upload ───────────────────────────────────────────
@router.post("/avatar")
async def upload_avatar(
    user_id : Annotated[int, Form()],
    file    : UploadFile,                               # single file
):
    if file.content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(400, "Only JPEG/PNG accepted")
    content = await file.read()
    # Save to S3, return URL
    ...

# ── Raw Request access ────────────────────────────────────
@router.get("/debug")
async def debug(request: Request):
    request.method                   # "GET"
    request.url                      # URL object
    request.headers                  # Headers mapping
    request.client.host              # client IP
    request.state                    # arbitrary state set by middleware
    body = await request.body()     # raw bytes
    data = await request.json()     # parsed JSON