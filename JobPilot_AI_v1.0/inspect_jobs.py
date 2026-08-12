import asyncio
from pprint import pprint

from app.adapters.naukri import NaukriAdapter
from app.settings import settings


async def main():
    adapter = NaukriAdapter(
        headless=False,
        storage_dir=settings.storage_dir,
    )

    await adapter.open()

    try:
        jobs = await adapter.search_jobs(
            "Java Backend Developer",
            "Pune",
            pages=1,
        )

        print(f"Found: {len(jobs)}")

        for i, job in enumerate(jobs[:5], 1):
            print("\n" + "=" * 80)
            print(f"JOB {i}")
            print("=" * 80)
            pprint(job)

    finally:
        await adapter.close()


if __name__ == "__main__":
    asyncio.run(main())