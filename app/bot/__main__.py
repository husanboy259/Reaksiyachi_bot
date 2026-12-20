"""``python -m app.bot`` entry point."""

import asyncio

from app.bot import run_bot
from app.database.session import dispose_engine


async def _main() -> None:
    try:
        await run_bot()
    finally:
        await dispose_engine()


if __name__ == "__main__":
    asyncio.run(_main())
