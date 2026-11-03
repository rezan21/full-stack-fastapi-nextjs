import uuid
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, field_validator

DEFAULT_TIMEZONE = "UTC"


class AgentContext(BaseModel):
    user_id: uuid.UUID
    timezone: str = DEFAULT_TIMEZONE

    @field_validator("timezone", mode="before")
    @classmethod
    def known_timezone(cls, name: Any) -> str:
        """Return the timezone's name, or UTC when the server does not know it."""
        try:
            return ZoneInfo(name).key
        except TypeError, ValueError, ZoneInfoNotFoundError:
            return DEFAULT_TIMEZONE
