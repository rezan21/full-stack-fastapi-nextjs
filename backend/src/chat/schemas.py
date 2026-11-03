import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import Field as PydanticField
from sqlmodel import Field, SQLModel

MAX_MESSAGE_CHARS = 4000
MAX_TOOL_RESULT_CHARS = 2000
MAX_CLIENT_TOOLS = 10
MAX_ANSWERS = 10
MAX_INTERRUPT_ID_CHARS = 100
MAX_TIMEZONE_CHARS = 64


class ConversationPublic(SQLModel):
    id: uuid.UUID
    title: str | None
    created_at: datetime
    updated_at: datetime


class ConversationsPublic(SQLModel):
    data: list[ConversationPublic]
    count: int


class ChatRunMessage(SQLModel):
    role: str
    content: Any = None
    tool_call_id: str | None = Field(default=None, alias="toolCallId")


class ChatRunTool(SQLModel):
    name: str


class ChatRunResume(SQLModel):
    interrupt_id: str = Field(alias="interruptId", max_length=MAX_INTERRUPT_ID_CHARS)
    status: Literal["resolved", "cancelled"]
    payload: dict[str, Any] | None = None


ChatRunMessages = Annotated[
    list[ChatRunMessage],
    PydanticField(json_schema_extra={"x-max-user-message-length": MAX_MESSAGE_CHARS}),
]


class ChatRun(SQLModel):
    thread_id: str = Field(alias="threadId")
    run_id: str = Field(alias="runId")
    messages: ChatRunMessages
    tools: Annotated[list[ChatRunTool], PydanticField(max_length=MAX_CLIENT_TOOLS)] = (
        Field(default_factory=list)
    )
    resume: Annotated[list[ChatRunResume], PydanticField(max_length=MAX_ANSWERS)] = (
        Field(default_factory=list)
    )
    timezone: str | None = Field(default=None, max_length=MAX_TIMEZONE_CHARS)


class ChatMessagePublic(SQLModel):
    id: uuid.UUID
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime


class ChatMessagesPublic(SQLModel):
    data: list[ChatMessagePublic]
    count: int
