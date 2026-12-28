"""Input validation rules, written as Pydantic models."""
import re
from datetime import date

from flask import request
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from .errors import ApiError

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\+?[0-9][0-9 -]{6,18}[0-9]")
URL_RE = re.compile(r"https?://[^\s/$.?#][^\s]*", re.IGNORECASE)


def normalise_email(value):
    value = value.strip().lower()
    if len(value) > 254 or not EMAIL_RE.fullmatch(value):
        raise ValueError("Enter a valid email address")
    return value


class RegisterInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    email: str
    password: str = Field(min_length=8, max_length=128)

    _email = field_validator("email")(normalise_email)

    @field_validator("password")
    @classmethod
    def strong_enough(cls, value):
        if not re.search(r"[A-Za-z]", value) or not re.search(r"[0-9]", value):
            raise ValueError("Password must contain at least one letter and one number")
        return value


class LoginInput(BaseModel):
    """No strength rules here: login only checks what was registered."""

    model_config = ConfigDict(extra="forbid", strict=True)

    email: str = Field(max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def lower(cls, value):
        return value.strip().lower()


class ProfileFields(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    bio: str | None = Field(default=None, max_length=500)
    phone: str | None = None
    location: str | None = Field(default=None, max_length=100)
    date_of_birth: str | None = None
    website: str | None = Field(default=None, max_length=200)

    @field_validator("phone")
    @classmethod
    def valid_phone(cls, value):
        if value is not None and not PHONE_RE.fullmatch(value):
            raise ValueError("Enter a valid phone number, e.g. +91 98765 43210")
        return value

    @field_validator("date_of_birth")
    @classmethod
    def valid_date(cls, value):
        if value is None:
            return value
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("Use the format YYYY-MM-DD")
        parsed = date.fromisoformat(value)  # raises ValueError for impossible dates
        if not date(1900, 1, 1) <= parsed <= date.today():
            raise ValueError("Date must be between 1900-01-01 and today")
        return value

    @field_validator("website")
    @classmethod
    def valid_website(cls, value):
        if value is not None and not URL_RE.fullmatch(value):
            raise ValueError("Website must start with http:// or https://")
        return value


class ProfileCreateInput(ProfileFields):
    full_name: str = Field(min_length=2, max_length=100)


class ProfileUpdateInput(ProfileFields):
    # May be left out of an update, but can never be set to null.
    full_name: str = Field(default=None, min_length=2, max_length=100)


def parse_body(model):
    """Validate the JSON request body against a model, or raise a 400/422 error."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "invalid_json", "Send a JSON object with Content-Type: application/json.")
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        details = [
            {"field": ".".join(str(part) for part in e["loc"]), "message": e["msg"]}
            for e in exc.errors()
        ]
        raise ApiError(422, "validation_error", "Some fields are invalid.", details) from None
