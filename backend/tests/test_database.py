import ast
import json
import uuid
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlmodel.ext.asyncio.session import AsyncSession
from starlette.types import Message, Receive, Scope, Send

from src.config import settings
from src.database import get_db
from src.items import service as items_service
from src.items.schemas import ItemCreate
from src.main import app
from tests.utils.item import stored
from tests.utils.user import create_random_user

SRC = Path(__file__).parents[1] / "src"
ENDING_A_TRANSACTION_THEY_WERE_HANDED = {
    "auth/service.py:record_failure",
    "chat/dependencies.py:prepare_run",
}


def handed_a_session_and_ending_its_transaction() -> set[str]:
    found: set[str] = set()
    for path in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            handed = "session" in {
                argument.arg for argument in node.args.args + node.args.kwonlyargs
            }
            ends = any(
                isinstance(child, ast.Attribute)
                and child.attr in {"commit", "rollback"}
                for child in ast.walk(node)
            )
            if handed and ends:
                found.add(f"{path.relative_to(SRC)}:{node.name}")
    return found


def test_the_commit_is_left_to_whoever_opened_the_session() -> None:
    assert (
        handed_a_session_and_ending_its_transaction()
        == ENDING_A_TRANSACTION_THEY_WERE_HANDED
    )


async def test_a_write_is_stored_before_its_response_is_sent(
    normal_user_token_headers: dict[str, str],
) -> None:
    stored_when_sent: list[bool] = []

    async def observed(scope: Scope, receive: Receive, send: Send) -> None:
        async def observing_send(message: Message) -> None:
            if message["type"] == "http.response.body":
                item_id = uuid.UUID(json.loads(message["body"])["id"])
                stored_when_sent.append(await stored(item_id) is not None)
            await send(message)

        await app(scope, receive, observing_send)

    async with AsyncClient(
        transport=ASGITransport(app=observed), base_url="http://test"
    ) as client:
        await client.post(
            f"{settings.API_V1_STR}/items",
            headers=normal_user_token_headers,
            json={"title": "Stored in time"},
        )

    assert stored_when_sent == [True]


async def test_what_a_failed_request_wrote_is_not_stored(db: AsyncSession) -> None:
    owner = await create_random_user(db)
    request = get_db()
    session = await anext(request)
    item = await items_service.create_item(
        session, ItemCreate(title="Never stored"), owner.id
    )

    with pytest.raises(RuntimeError):
        await request.athrow(RuntimeError())

    assert await stored(item.id) is None
