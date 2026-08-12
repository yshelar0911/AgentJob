import asyncio

from app.adapters.naukri import NaukriAdapter
from app.config import load_profile
from app.services.agent import JobPilotAgent
from app.settings import settings


async def main() -> None:
    profile = load_profile()
    preferences = profile["preferences"]
    agent = JobPilotAgent(profile)
    adapter = NaukriAdapter(headless=settings.headless, storage_dir=settings.storage_dir)
    await adapter.open()

    all_jobs = []
    try:
        for role in preferences["roles"]:
            for location in preferences["locations"]:
                print(f"Searching: {role} | {location}")
                all_jobs.extend(
                    await adapter.search_jobs(role, location, pages=settings.search_pages)
                )

        unique_jobs = list({job["external_id"]: job for job in all_jobs}.values())
        ranked = agent.rank_jobs(unique_jobs)
        print(f"Eligible jobs: {len(ranked)}")

        if not settings.enable_applications:
            print("Application execution is disabled. Set JOBPILOT_ENABLE_APPLICATIONS=true only after dry-run validation.")
            return

        if not profile["automation"].get("auto_apply", False):
            print("Profile auto_apply is disabled; no applications will be submitted.")
            return

        results = await agent.apply_ranked_jobs(adapter, ranked)
        print(f"Application attempts completed: {len(results)}")
        for result in results:
            print(
                f"{result['status']:24} | {result['company']} | "
                f"{result['title']} | {result['reason']}"
            )
    finally:
        await adapter.close()


if __name__ == "__main__":
    asyncio.run(main())
