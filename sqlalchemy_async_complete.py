from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, selectinload
from sqlalchemy import String, Integer, Float, Boolean, DateTime, ForeignKey, Index, text
from sqlalchemy.future import select
from datetime import datetime

# ── Engine + Session factory ──────────────────────────────
engine = create_async_engine(
    "postgresql+asyncpg://user:pass@localhost/vaultryn",
    echo=False,
    pool_size=20,               # connections to keep open
    max_overflow=10,            # extra connections beyond pool_size
    pool_timeout=30,            # seconds to wait for connection
    pool_recycle=3600,          # recycle connections after 1h (prevents stale)
    pool_pre_ping=True,         # test connection before using (prevents disconnects)
)

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# ── Declarative ORM models (2.0 style with Mapped[]) ──────
class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_email_active", "email", "is_active"),  # composite index
    )

    id         : Mapped[int]           = mapped_column(primary_key=True)
    email      : Mapped[str]           = mapped_column(String(255), unique=True, index=True)
    name       : Mapped[str]           = mapped_column(String(100))
    password   : Mapped[str]           = mapped_column(String(255))
    role       : Mapped[str]           = mapped_column(String(20), default="user")
    is_active  : Mapped[bool]          = mapped_column(default=True)
    created_at : Mapped[datetime]      = mapped_column(default=datetime.utcnow)
    updated_at : Mapped[datetime | None] = mapped_column(onupdate=datetime.utcnow)

    alerts    : Mapped[list["Alert"]]    = relationship("Alert", back_populates="user", lazy="noload")
    contacts  : Mapped[list["Contact"]]  = relationship("Contact", back_populates="user", lazy="noload")

# ── CRUD operations (2.0 style) ───────────────────────────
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
            .values(**kwargs).returning(User))  # single round trip
    result = await db.execute(stmt)
    return result.scalar_one_or_none()

async def bulk_create(db: AsyncSession, users: list[dict]):
    db.add_all([User(**u) for u in users])   # batched insert
    await db.flush()                           # write to DB without committing