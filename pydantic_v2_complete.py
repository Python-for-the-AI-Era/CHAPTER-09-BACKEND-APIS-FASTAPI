from pydantic import (
    BaseModel, Field, field_validator, model_validator,
    computed_field, ConfigDict, AliasChoices, AliasPath,
    model_serializer, BeforeValidator, AfterValidator,
    PlainValidator, StringConstraints
)
from pydantic.types import PositiveInt, EmailStr, HttpUrl, SecretStr
from typing import Annotated, Literal
from datetime import datetime

# ── BaseModel — full feature set ──────────────────────────
class UserProfile(BaseModel):
    # model_config replaces Config class (v2)
    model_config = ConfigDict(
        from_attributes=True,       # allow ORM objects (replaces orm_mode)
        populate_by_name=True,      # allow using field name or alias
        use_enum_values=True,
        validate_default=True,
        str_strip_whitespace=True,  # auto-strip all strings
        str_max_length=1000,
        frozen=False,               # True = immutable (hashable)
        extra="ignore",            # "forbid" raises error on extra fields
    )

    id         : PositiveInt
    email      : EmailStr                    # validates email format
    name       : str = Field(min_length=2, max_length=100)
    password   : SecretStr                   # hidden from repr/logs
    role       : Literal["user", "admin", "viewer"] = "user"
    website    : HttpUrl | None = None
    tags       : list[str] = Field(default_factory=list)
    metadata   : dict[str, str] = {}
    score      : float = Field(ge=0.0, le=100.0, default=0.0)
    created_at : datetime = Field(default_factory=datetime.utcnow)

    # Alias — accept "user_name" OR "username" OR "name" from JSON
    display_name: str = Field(
        validation_alias=AliasChoices("display_name", "displayName", "name")
    )

    # Computed field — not in input, derived at model creation
    @computed_field
    @property
    def full_label(self) -> str:
        return f"{self.name} ({self.role})"

# ── Field validators (v2 syntax) ─────────────────────────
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

    # Model validator — runs after all field validators
    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm:
            raise ValueError("Passwords do not match")
        return self

    # mode="before" runs before field validators — receives raw dict
    @model_validator(mode="before")
    @classmethod
    def normalize_input(cls, data):
        if isinstance(data, dict):
            data["email"] = data.get("email", "").strip()
        return data

# ── Custom annotated types ────────────────────────────────
PhoneNumber = Annotated[str, StringConstraints(pattern=r"^\+\d{10,15}$")]
NonEmptyStr = Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)]

PositiveFloat = Annotated[float, Field(gt=0)]

# ── Discriminated unions — tagged variants ────────────────
class SOSAlert(BaseModel):
    type: Literal["sos"]
    location: tuple[float, float]
    message: str

class FallAlert(BaseModel):
    type: Literal["fall"]
    severity: Literal["low", "medium", "high"]
    auto_detected: bool = True

Alert = Annotated[SOSAlert | FallAlert, Field(discriminator="type")]

class AlertRequest(BaseModel):
    alert: Alert           # dispatches to correct model based on "type" field

# ── Serialisation control ─────────────────────────────────
user = UserProfile(...)
user.model_dump()                        # dict
user.model_dump(exclude={"password"})    # exclude fields
user.model_dump(include={"id","email"}) # include only
user.model_dump(mode="json")             # JSON-serialisable types only
user.model_dump_json()                    # JSON string directly
UserProfile.model_validate(orm_obj)      # from ORM (from_attributes=True)
UserProfile.model_validate_json(json_str) # from JSON string