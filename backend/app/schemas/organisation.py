from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


def _strip_optional_string(value: object) -> object:
    return value.strip() if isinstance(value, str) else value


class OrganisationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=160)
    slug: str | None = Field(
        default=None, min_length=2, max_length=80, pattern=SLUG_PATTERN
    )
    description: str | None = Field(default=None, max_length=1000)
    industry_type: str | None = Field(default=None, max_length=100)
    country: str | None = Field(default=None, max_length=100)

    @field_validator(
        "name", "slug", "description", "industry_type", "country", mode="before"
    )
    @classmethod
    def strip_strings(cls, value: object) -> object:
        return _strip_optional_string(value)

    @field_validator("description", "industry_type", "country")
    @classmethod
    def empty_to_none(cls, value: str | None) -> str | None:
        return value or None


class OrganisationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    industry_type: str | None = Field(default=None, max_length=100)
    country: str | None = Field(default=None, max_length=100)

    @field_validator("name", "description", "industry_type", "country", mode="before")
    @classmethod
    def strip_strings(cls, value: object) -> object:
        return _strip_optional_string(value)

    @model_validator(mode="after")
    def validate_name_not_null(self) -> "OrganisationUpdate":
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Organisation name cannot be null.")
        return self


class OrganisationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    description: str | None
    industry_type: str | None
    country: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
