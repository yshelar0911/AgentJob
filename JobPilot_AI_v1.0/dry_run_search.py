import asyncio

from app.adapters.naukri import NaukriAdapter
from app.config import load_profile
from app.services.agent import JobPilotAgent
from app.settings import settings


async def main() -> None:
    profile = load_profile()
    preferences = profile["preferences"]
    adapter = NaukriAdapter(headless=settings.headless, storage_dir=settings.storage_dir)
    agent = JobPilotAgent(profile)
    await adapter.open()

    all_jobs = []
    try:
        for role in preferences["roles"]:
            for location in preferences["locations"]:
                print(f"Searching: {role} | {location}")
                jobs = await adapter.search_jobs(role, location, pages=settings.search_pages)
                print(f"  Found: {len(jobs)}")
                all_jobs.extend(jobs)
    finally:
        await adapter.close()

    unique = {job["external_id"]: job for job in all_jobs}
    ranked = agent.rank_jobs(list(unique.values()))

    print("\n" + "=" * 90)
    print("JOBPILOT AI - DRY RUN (NO APPLICATIONS SUBMITTED)")
    print("=" * 90)
    print(f"Unique jobs considered: {len(unique)}")
    print(f"Matching jobs: {len(ranked)}")

    for index, job in enumerate(ranked[:50], 1):
        print(
            f"{index:02d}. {job['match_score']:>5.1f}% | "
            f"{job['title']} | {job['company']} | {job['location']}"
        )
        print(f"    {job['url']}")


if __name__ == "__main__":
    asyncio.run(main())
