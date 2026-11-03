import uuid
from datetime import UTC, datetime, timedelta

import pytest
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.runtime import Runtime

from src.agent import factory as agent_factory
from src.agent import streaming as agent_streaming
from src.agent import threads as agent_threads
from src.agent.context import AgentContext
from src.agent.notes import app_note
from src.agent.sent_at import (
    SENT_AT,
    SENT_AT_TIMEZONE,
    SentAtMiddleware,
    elapsed,
    sent_note,
)
from tests.utils.agent import THREAD, RecordingModel, collect, run_input

WEDNESDAY = datetime(2026, 7, 1, 13, 5, tzinfo=UTC)
FRIDAY = datetime(2026, 7, 3, 7, 40, tzinfo=UTC)
LONDON = AgentContext(user_id=uuid.uuid4(), timezone="Europe/London")


def stamped(sent_at: datetime, zone: str = "Europe/London") -> HumanMessage:
    return HumanMessage(
        content="hi",
        additional_kwargs={SENT_AT: sent_at.isoformat(), SENT_AT_TIMEZONE: zone},
    )


def note_text(message: HumanMessage | None) -> str:
    assert message
    return str(message.content)


def test_the_note_says_when_the_message_was_sent_in_the_users_timezone() -> None:
    assert note_text(sent_note(stamped(WEDNESDAY))) == (
        '<app_note type="sent_at">The user sent the next message on Wednesday '
        "2026-07-01 at 14:05 (Europe/London, UTC+01:00).</app_note>"
    )


@pytest.mark.parametrize(
    ("sent_at", "zone", "expected"),
    [
        (
            datetime(2026, 1, 15, 13, 5, tzinfo=UTC),
            "Europe/London",
            "13:05 (Europe/London, UTC+00:00)",
        ),
        (WEDNESDAY, "America/New_York", "09:05 (America/New_York, UTC-04:00)"),
        (WEDNESDAY, "Asia/Kolkata", "18:35 (Asia/Kolkata, UTC+05:30)"),
        (WEDNESDAY, "UTC", "13:05 (UTC, UTC+00:00)"),
    ],
)
def test_the_note_follows_the_zone_and_its_daylight_saving(
    sent_at: datetime, zone: str, expected: str
) -> None:
    assert f"at {expected}" in note_text(sent_note(stamped(sent_at, zone)))


def test_the_note_says_how_long_after_the_previous_message() -> None:
    note = note_text(sent_note(stamped(FRIDAY), previous=WEDNESDAY))

    assert note.endswith(
        ", 1 day 18 hours 35 minutes after their previous message.</app_note>"
    )


@pytest.mark.parametrize(
    ("gap", "expected"),
    [
        (timedelta(seconds=30), "less than a minute"),
        (timedelta(minutes=1), "1 minute"),
        (timedelta(hours=2, minutes=1), "2 hours 1 minute"),
        (timedelta(days=1), "1 day"),
        (timedelta(days=3, hours=1), "3 days 1 hour"),
        (timedelta(minutes=-5), "less than a minute"),
    ],
)
def test_a_gap_is_told_in_days_hours_and_minutes(gap: timedelta, expected: str) -> None:
    assert elapsed(gap) == expected


def test_a_message_that_was_never_stamped_gets_no_note() -> None:
    assert sent_note(HumanMessage(content="hi")) is None


async def test_only_the_user_message_a_run_starts_with_is_stamped() -> None:
    middleware = SentAtMiddleware(clock=lambda: WEDNESDAY)
    runtime = Runtime(context=LONDON)
    note = app_note("reply_stopped", "stopped")
    answered = stamped(WEDNESDAY)
    fresh = HumanMessage(content="hi")

    assert await middleware.abefore_agent({"messages": [note]}, runtime) is None
    assert await middleware.abefore_agent({"messages": [answered]}, runtime) is None
    assert await middleware.abefore_agent({"messages": []}, runtime) is None
    update = await middleware.abefore_agent({"messages": [fresh]}, runtime)
    assert update
    (message,) = update["messages"]
    assert message.id == fresh.id
    assert message.additional_kwargs == {
        SENT_AT: WEDNESDAY.isoformat(),
        SENT_AT_TIMEZONE: "Europe/London",
    }


def clocked_agent(
    monkeypatch: pytest.MonkeyPatch, model: RecordingModel, *moments: datetime
) -> object:
    ticks = iter(moments)
    monkeypatch.setattr(
        agent_factory, "SentAtMiddleware", lambda: SentAtMiddleware(lambda: next(ticks))
    )
    return agent_factory.build_agent(model, InMemorySaver())


async def test_the_model_is_told_when_each_user_message_was_sent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    model = RecordingModel()
    agent = clocked_agent(monkeypatch, model, WEDNESDAY, FRIDAY)

    for text in ("first", "second"):
        await collect(
            agent_streaming.stream_events(agent, run_input(text), LONDON)  # type: ignore[arg-type]
        )

    seen = [(m.type, str(m.content)) for m in model.seen[-1] if m.type != "system"]
    assert seen == [
        ("human", note_text(sent_note(stamped(WEDNESDAY)))),
        ("human", "first"),
        ("ai", "echo: first"),
        ("human", note_text(sent_note(stamped(FRIDAY), previous=WEDNESDAY))),
        ("human", "second"),
    ]


async def test_the_stamp_stays_with_the_message_and_the_notes_stay_out_of_the_transcript(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    agent = clocked_agent(monkeypatch, RecordingModel(), WEDNESDAY, FRIDAY)

    for text in ("first", "second"):
        await collect(
            agent_streaming.stream_events(agent, run_input(text), LONDON)  # type: ignore[arg-type]
        )

    state = await agent.graph.aget_state(agent_threads.thread_config(THREAD))  # type: ignore[attr-defined]
    humans = [m for m in state.values["messages"] if m.type == "human"]
    assert [m.additional_kwargs[SENT_AT] for m in humans] == [
        WEDNESDAY.isoformat(),
        FRIDAY.isoformat(),
    ]
    history = await agent_threads.read_history(agent, THREAD)  # type: ignore[arg-type]
    assert [m.content for m in history if m.role == "user"] == ["first", "second"]
