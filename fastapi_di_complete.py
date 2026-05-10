from fastapi import Depends, HTTPException, status, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
import jwt

# ── Database session dependency ────────────────────────────
async def get_db() -> AsyncSession:
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()       # commit on success
        except:
            await session.rollback()    # rollback on exception
            raise

DBDep = Annotated[AsyncSession, Depends(get_db)]  # reusable type alias

# ── Auth dependency chain ──────────────────────────────────
oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/token")

async def get_current_user(
    token: Annotated[str, Depends(oauth2)],
    db:    DBDep,
) -> User:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        user_id = payload["sub"]
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token",
                             headers={"WWW-Authenticate": "Bearer"})
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
    return user

AuthDep = Annotated[User, Depends(get_current_user)]

def require_role(*roles: str):
    def checker(current_user: AuthDep) -> User:
        if current_user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return current_user
    return checker

AdminDep = Annotated[User, Depends(require_role("admin"))]

# ── Class-based dependencies ───────────────────────────────
class PaginationDep:
    def __init__(self,
        page  : Annotated[int, Query(ge=1)]    = 1,
        limit : Annotated[int, Query(le=100)]  = 20,
    ):
        self.offset = (page - 1) * limit
        self.limit  = limit

# ── Rate limiting dependency ───────────────────────────────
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

rate_limit = RateLimiter(calls=60, period=60)

# ── Using all deps together ───────────────────────────────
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

# ── Override for testing ──────────────────────────────────
def get_test_db():
    yield test_session

app.dependency_overrides[get_db] = get_test_db   # swap in tests