from collections.abc import AsyncIterator

from httpx import AsyncClient

from src.config import settings
from src.main import MAX_BODY_BYTES

SIGNUP = f"{settings.API_V1_STR}/users/signup"


async def test_a_body_is_read_up_to_the_limit_and_refused_past_it(
    client: AsyncClient,
) -> None:
    at_limit = await client.post(SIGNUP, content=b"x" * MAX_BODY_BYTES)
    over = await client.post(SIGNUP, content=b"x" * (MAX_BODY_BYTES + 1))

    assert (at_limit.status_code, over.status_code) == (422, 413)


async def test_a_body_sent_without_its_length_is_refused_past_the_limit(
    client: AsyncClient,
) -> None:
    async def body() -> AsyncIterator[bytes]:
        yield b"x" * MAX_BODY_BYTES
        yield b"x"

    response = await client.post(SIGNUP, content=body())

    assert response.status_code == 413
