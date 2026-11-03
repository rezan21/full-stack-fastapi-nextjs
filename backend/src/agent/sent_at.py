from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from langchain.agents.middleware import (
    AgentMiddleware,
    AgentState,
    ModelRequest,
    ModelResponse,
)
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.runtime import Runtime

from src.agent.context import AgentContext
from src.agent.notes import app_note, is_app_note
from src.models import get_datetime_utc

SENT_AT = "sent_at"
SENT_AT_TIMEZONE = "sent_at_timezone"
WEEKDAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)


def sent_time(message: HumanMessage) -> datetime | None:
    """Return when the user sent the message, or None for a message that was never stamped."""
    sent_at = message.additional_kwargs.get(SENT_AT)
    return datetime.fromisoformat(sent_at) if isinstance(sent_at, str) else None


def elapsed(gap: timedelta) -> str:
    """Return a gap in days, hours and minutes."""
    minutes = max(int(gap.total_seconds() // 60), 0)
    days, minutes = divmod(minutes, 24 * 60)
    hours, minutes = divmod(minutes, 60)
    parts = [
        f"{count} {unit}{'' if count == 1 else 's'}"
        for count, unit in ((days, "day"), (hours, "hour"), (minutes, "minute"))
        if count
    ]
    return " ".join(parts) or "less than a minute"


def sent_note(
    message: HumanMessage, previous: datetime | None = None
) -> HumanMessage | None:
    """Return the note that says when the user sent the message and how long after their previous one, or None for a message that was never stamped."""
    sent_at = sent_time(message)
    zone = message.additional_kwargs.get(SENT_AT_TIMEZONE)
    if sent_at is None or not isinstance(zone, str):
        return None
    local = sent_at.astimezone(ZoneInfo(zone))
    offset = f"{local:%z}"
    later = (
        f", {elapsed(sent_at - previous)} after their previous message"
        if previous
        else ""
    )
    return app_note(
        SENT_AT,
        f"The user sent the next message on {WEEKDAYS[local.weekday()]} "
        f"{local:%Y-%m-%d} at {local:%H:%M} ({zone}, UTC{offset[:3]}:{offset[3:]}){later}.",
    )


class SentAtMiddleware(AgentMiddleware[AgentState[Any], AgentContext]):
    """Stamps each new user message with when it was sent and shows the model that time before the message."""

    def __init__(self, clock: Callable[[], datetime] = get_datetime_utc) -> None:
        super().__init__()
        self.clock = clock

    async def abefore_agent(
        self, state: AgentState[Any], runtime: Runtime[AgentContext]
    ) -> dict[str, Any] | None:
        """Stamp the user message a run starts with, once."""
        messages = state["messages"]
        newest = messages[-1] if messages else None
        if (
            not isinstance(newest, HumanMessage)
            or is_app_note(newest)
            or SENT_AT in newest.additional_kwargs
        ):
            return None
        stamp = {
            SENT_AT: self.clock().isoformat(),
            SENT_AT_TIMEZONE: runtime.context.timezone,
        }
        stamped = newest.model_copy(
            update={"additional_kwargs": {**newest.additional_kwargs, **stamp}}
        )
        return {"messages": [stamped]}

    async def awrap_model_call(
        self,
        request: ModelRequest[AgentContext],
        handler: Callable[[ModelRequest[AgentContext]], Awaitable[ModelResponse[Any]]],
    ) -> ModelResponse[Any] | AIMessage:
        """Put the note of when the user sent each message before it, in what the model is given."""
        shown: list[AnyMessage] = []
        previous: datetime | None = None
        for message in request.messages:
            if isinstance(message, HumanMessage) and (
                note := sent_note(message, previous)
            ):
                shown.append(note)
                previous = sent_time(message)
            shown.append(message)
        return await handler(request.override(messages=shown))
