import asyncio

from app.adapters.naukri import NaukriAdapter
from app.settings import settings


async def main() -> None:
    adapter = NaukriAdapter(headless=False, storage_dir=settings.storage_dir)
    await adapter.open()
    try:
        await adapter.interactive_login()
    finally:
        await adapter.close()


if __name__ == "__main__":
    asyncio.run(main())
