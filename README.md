# CHAPTER 09 — BACKEND & APIS — FASTAPI

A comprehensive collection of FastAPI examples covering modern web API development with async patterns, dependency injection, Pydantic v2, and production-ready features.

## 📁 Project Structure

```
CHAPTER 09 — BACKEND & APIS — FASTAPI/
├── fastapi_app_setup.py           # App initialization and middleware
├── fastapi_routing_all_params.py   # Routing with all parameter types
├── pydantic_v2_complete.py         # Pydantic v2 models and validation
├── fastapi_di_complete.py          # Dependency injection patterns
├── sqlalchemy_async_complete.py    # Async SQLAlchemy 2.0 operations
├── fastapi_errors_responses.py     # Error handling and response types
├── fastapi_middleware_ws.py        # Custom middleware and WebSockets
├── test_fastapi.py                 # Testing strategies
└── README.md                       # This file
```

## 🚀 Features

### FastAPI Core
- **Modern App Setup**: Lifespan management, middleware stack, CORS
- **Advanced Routing**: Path, query, header, cookie, body parameters
- **Dependency Injection**: Database, auth, pagination, rate limiting
- **Error Handling**: Custom exceptions, validation errors, response formatting

### Data & Validation
- **Pydantic v2**: Modern validation, computed fields, discriminated unions
- **Async SQLAlchemy**: 2.0 syntax with connection pooling
- **Database Integration**: Session management, CRUD operations, eager loading

### Production Features
- **Middleware**: Request ID, logging, compression, security headers
- **WebSockets**: Connection management, real-time communication
- **Background Tasks**: Async job processing without blocking responses
- **Testing**: Sync/async tests, dependency overrides, WebSocket testing

## 📋 Usage Examples

### App Setup (`fastapi_app_setup.py`)
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from contextlib import asynccontextmanager
import logging

# Lifespan management (replaces @app.on_event)
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting up")
    await db.connect()
    await redis.ping()
    yield                         # app runs here
    # Shutdown
    logger.info("Shutting down")
    await db.disconnect()

app = FastAPI(
    title="Vaultryn API",
    version="2.0.0",
    description="Safety platform API",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Middleware stack (order matters)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["vaultryn.com"])
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.vaultryn.com"],
    allow_credentials=True,
    allow_methods=["GET","POST","PUT","PATCH","DELETE"],
    allow_headers=["*"],
)
```

### Advanced Routing (`fastapi_routing_all_params.py`)
```python
from fastapi import (
    APIRouter, Path, Query, Header, Cookie, Body,
    Form, File, UploadFile, Depends, Request
)
from typing import Annotated
from pydantic import BaseModel, Field

router = APIRouter(prefix="/users", tags=["users"])

# Path parameters with validation
@router.get("/{user_id}")
async def get_user(
    user_id: Annotated[int, Path(ge=1, description="User's ID")],
):
    ...

# Query parameters with complex validation
@router.get("/")
async def list_users(
    page    : Annotated[int, Query(ge=1, default=1)],
    limit   : Annotated[int, Query(ge=1, le=100, default=20)],
    search  : Annotated[str | None, Query(min_length=2)] = None,
    sort_by : Annotated[str, Query(pattern="^(name|created_at|score)$")] = "created_at",
    active  : bool | None = None,
    tags    : list[str] = Query(default=[]),
):
    ...

# Header and cookie parameters
@router.get("/me")
async def get_me(
    authorization : Annotated[str, Header()],
    x_request_id  : Annotated[str | None, Header()] = None,
    session_token : Annotated[str | None, Cookie()] = None,
):
    ...

# Request body with Pydantic validation
class UserCreate(BaseModel):
    email    : str = Field(pattern=r"^[^@]+@[^@]+\.[^@]+$")
    name     : str = Field(min_length=2, max_length=100)
    role     : str = Field(default="user", pattern="^(user|admin|viewer)$")

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_user(data: UserCreate):
    ...

# File upload
@router.post("/avatar")
async def upload_avatar(
    user_id : Annotated[int, Form()],
    file    : UploadFile,
):
    if file.content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(400, "Only JPEG/PNG accepted")
    content = await file.read()
    # Process file
```

### Pydantic v2 Models (`pydantic_v2_complete.py`)
```python
from pydantic import (
    BaseModel, Field, field_validator, model_validator,
    computed_field, ConfigDict, AliasChoices
)
from pydantic.types import PositiveInt, EmailStr, HttpUrl, SecretStr
from typing import Annotated, Literal

# Modern BaseModel with full features
class UserProfile(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,       # allow ORM objects
        populate_by_name=True,      # allow field name or alias
        use_enum_values=True,
        validate_default=True,
        str_strip_whitespace=True,
        extra="ignore",            # "forbid" raises error on extra fields
    )

    id         : PositiveInt
    email      : EmailStr
    name       : str = Field(min_length=2, max_length=100)
    password   : SecretStr           # hidden from repr/logs
    role       : Literal["user", "admin", "viewer"] = "user"
    website    : HttpUrl | None = None
    tags       : list[str] = Field(default_factory=list)
    score      : float = Field(ge=0.0, le=100.0, default=0.0)
    created_at : datetime = Field(default_factory=datetime.utcnow)

    # Alias for flexible input
    display_name: str = Field(
        validation_alias=AliasChoices("display_name", "displayName", "name")
    )

    # Computed field
    @computed_field
    @property
    def full_label(self) -> str:
        return f"{self.name} ({self.role})"

# Field validators (v2 syntax)
class RegistrationForm(BaseModel):
    email    : str
    password : str
    confirm  : str

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v:
            raise ValueError("Invalid email")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Min 8 characters")
        if not any(c.isupper() for c in v):
            raise ValueError("Must contain uppercase letter")
        return v

    # Model validator for cross-field validation
    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm:
            raise ValueError("Passwords do not match")
        return self

# Discriminated unions
class SOSAlert(BaseModel):
    type: Literal["sos"]
    location: tuple[float, float]
    message: str

class FallAlert(BaseModel):
    type: Literal["fall"]
    severity: Literal["low", "medium", "high"]
    auto_detected: bool = True

Alert = Annotated[SOSAlert | FallAlert, Field(discriminator="type")]
```

### Dependency Injection (`fastapi_di_complete.py`)
```python
from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
import jwt

# Database session dependency
async def get_db() -> AsyncSession:
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except:
            await session.rollback()
            raise

DBDep = Annotated[AsyncSession, Depends(get_db)]

# Auth dependency chain
async def get_current_user(
    token: Annotated[str, Depends(oauth2)],
    db:    DBDep,
) -> User:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        user_id = payload["sub"]
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
    return user

AuthDep = Annotated[User, Depends(get_current_user)]

# Role-based authorization
def require_role(*roles: str):
    def checker(current_user: AuthDep) -> User:
        if current_user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return current_user
    return checker

AdminDep = Annotated[User, Depends(require_role("admin"))]

# Class-based dependencies
class PaginationDep:
    def __init__(self,
        page  : Annotated[int, Query(ge=1)]    = 1,
        limit : Annotated[int, Query(le=100)]  = 20,
    ):
        self.offset = (page - 1) * limit
        self.limit  = limit

# Rate limiting dependency
class RateLimiter:
    def __init__(self, calls: int = 60, period: int = 60):
        self.calls  = calls
        self.period = period

    async def __call__(self, request: Request, redis = Depends(get_redis)):
        key   = f"rate:{request.client.host}"
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, self.period)
        if count > self.calls:
            raise HTTPException(429, "Rate limit exceeded")

# Using dependencies together
@router.get("/alerts")
async def list_alerts(
    db        : DBDep,
    user      : AuthDep,
    pagination: Annotated[PaginationDep, Depends()],
    _         : Annotated[None, Depends(rate_limit)],
):
    return await db.execute(
        select(Alert)
        .where(Alert.user_id == user.id)
        .offset(pagination.offset)
        .limit(pagination.limit)
    )
```

### Async SQLAlchemy (`sqlalchemy_async_complete.py`)
```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.future import select

# Engine with production settings
engine = create_async_engine(
    "postgresql+asyncpg://user:pass@localhost/vaultryn",
    echo=False,
    pool_size=20,
    max_overflow=10,
    pool_timeout=30,
    pool_recycle=3600,
    pool_pre_ping=True,
)

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# Modern ORM models (2.0 style)
class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_email_active", "email", "is_active"),
    )

    id         : Mapped[int]           = mapped_column(primary_key=True)
    email      : Mapped[str]           = mapped_column(String(255), unique=True, index=True)
    name       : Mapped[str]           = mapped_column(String(100))
    role       : Mapped[str]           = mapped_column(String(20), default="user")
    is_active  : Mapped[bool]          = mapped_column(default=True)
    created_at : Mapped[datetime]      = mapped_column(default=datetime.utcnow)

    alerts    : Mapped[list["Alert"]]    = relationship("Alert", back_populates="user", lazy="noload")

# CRUD operations (2.0 style)
async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()

async def list_users(db: AsyncSession, offset: int = 0, limit: int = 20,
                       role: str | None = None) -> list[User]:
    stmt = select(User).where(User.is_active == True)
    if role:
        stmt = stmt.where(User.role == role)
    stmt = stmt.offset(offset).limit(limit).order_by(User.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()

async def get_user_with_alerts(db: AsyncSession, user_id: int) -> User | None:
    result = await db.execute(
        select(User)
        .options(selectinload(User.alerts))  # eager load — prevents N+1
        .where(User.id == user_id)
    )
    return result.scalar_one_or_none()

async def update_user(db: AsyncSession, user_id: int, **kwargs) -> User | None:
    from sqlalchemy import update
    stmt = (update(User).where(User.id == user_id)
            .values(**kwargs).returning(User))
    result = await db.execute(stmt)
    return result.scalar_one_or_none()
```

### Error Handling (`fastapi_errors_responses.py`)
```python
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.exceptions import RequestValidationError

# Custom exception classes
class AppError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code        = code
        self.message     = message
        self.status_code = status_code

class NotFoundError(AppError):
    def __init__(self, resource: str, id: int):
        super().__init__(f"{resource}_not_found", f"{resource} {id} not found", 404)

# Global exception handlers
@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.code, "message": exc.message}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = [
        {"field": ".".join([str(l) for l in e["loc"][1:]]), "message": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"errors": errors})

# Response types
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
    return Response(status_code=204)

# Response model control
@router.get("/{id}", response_model=UserProfile,
             response_model_exclude={"password"},
             response_model_exclude_none=True)
async def get_user(id: int, db: DBDep):
    user = await get_user_or_404(db, id)
    return user
```

### Middleware & WebSockets (`fastapi_middleware_ws.py`)
```python
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import WebSocket, WebSocketDisconnect, BackgroundTasks
import time, uuid

# Custom middleware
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

# WebSocket connection manager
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
    await verify_ws_token(token)
    await manager.connect(ws, user_id)
    try:
        while True:
            data = await ws.receive_json()
            await handle_ws_message(user_id, data)
    except WebSocketDisconnect:
        manager.disconnect(user_id)

# Background tasks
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
    # Runs AFTER response is sent — doesn't block client
    background.add_task(send_alert_notifications, alert.id, contacts)
    return alert
```

### Testing (`test_fastapi.py`)
```python
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi.testclient import TestClient

# Sync tests (simpler)
client = TestClient(app)

def test_create_user():
    response = client.post("/users/", json={"email": "test@ex.com", "name": "Test"})
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@ex.com"

def test_validation_error():
    response = client.post("/users/", json={"email": "not-an-email"})
    assert response.status_code == 422

# Async tests with httpx
@pytest.fixture
async def async_client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c

@pytest.fixture
def auth_headers(test_user):
    token = create_token(test_user.id, test_user.role)
    return {"Authorization": f"Bearer {token}"}

@pytest.mark.asyncio
async def test_create_alert(async_client, auth_headers, db_session):
    # Override DB for test
    app.dependency_overrides[get_db] = lambda: db_session
    response = await async_client.post("/alerts",
        json={"type": "sos", "location": [6.5, 3.4], "message": "help"},
        headers=auth_headers)
    assert response.status_code == 201
    app.dependency_overrides.clear()

# WebSocket test
def test_websocket():
    with client.websocket_connect("/ws/42?token=test_token") as ws:
        ws.send_json({"type": "ping"})
        data = ws.receive_json()
        assert data["type"] == "pong"
```

## 🛠️ Requirements

### Core Dependencies
- **FastAPI**: `pip install fastapi[all]`
- **Pydantic**: `pip install pydantic[email]` (v2)
- **SQLAlchemy**: `pip install sqlalchemy[asyncio]`
- **asyncpg**: `pip install asyncpg`
- **uvicorn**: `pip install uvicorn[standard]`

### Development Dependencies
- **pytest**: `pip install pytest pytest-asyncio`
- **httpx**: `pip install httpx`
- **python-jose**: `pip install python-jose[cryptography]`

## 📚 Learning Objectives

This codebase demonstrates:

1. **Modern FastAPI**: Latest patterns, lifespan management, middleware
2. **Advanced Routing**: All parameter types, validation, file uploads
3. **Pydantic v2**: Modern validation, computed fields, discriminated unions
4. **Dependency Injection**: Database, auth, pagination, rate limiting
5. **Async Database**: SQLAlchemy 2.0 with connection pooling
6. **Error Handling**: Custom exceptions, validation errors, response formatting
7. **Real-time Features**: WebSockets, background tasks, middleware
8. **Testing Strategies**: Sync/async tests, dependency overrides

## 🔧 Getting Started

1. Install dependencies:
   ```bash
   pip install fastapi[all] pydantic[email] sqlalchemy[asyncio] asyncpg uvicorn[standard]
   pip install pytest pytest-asyncio httpx python-jose[cryptography]
   ```

2. Start the development server:
   ```bash
   uvicorn fastapi_app_setup:app --reload --host 0.0.0.0 --port 8000
   ```

3. Access API documentation:
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

4. Run tests:
   ```bash
   pytest test_fastapi.py -v
   ```

## 📖 Best Practices Covered

- **Async/Await**: Use async patterns for I/O-bound operations
- **Dependency Injection**: Clean separation of concerns and testability
- **Type Safety**: Full type annotations with Pydantic v2
- **Error Handling**: Structured error responses and validation
- **Performance**: Connection pooling, eager loading, background tasks
- **Security**: CORS middleware, authentication, rate limiting
- **Testing**: Comprehensive test coverage with dependency overrides

## 🚀 Advanced Topics

- **Lifespan Management**: Proper startup/shutdown handling
- **Middleware Pipeline**: Custom middleware for logging, security
- **WebSocket Management**: Real-time bidirectional communication
- **Background Tasks**: Non-blocking async job processing
- **Database Optimization**: Connection pooling, eager loading, bulk operations
- **Response Streaming**: Efficient file downloads and data exports
- **Discriminated Unions**: Type-safe variant handling

## 🤝 Contributing

This is an educational repository. Feel free to:
- Add more FastAPI patterns and examples
- Improve error handling and validation
- Add comprehensive tests
- Update documentation with additional use cases
- Share performance optimization techniques

---

*Part of a larger educational series on Python web development and APIs.*

