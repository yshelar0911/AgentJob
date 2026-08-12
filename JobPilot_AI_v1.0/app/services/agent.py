from __future__ import annotations

from typing import Any

from app.config import load_profile
from app.db import Application, ManualAction, SessionLocal
from app.settings import settings
from app.services.matcher import score_job
from app.services.notifier import notify_manual
from app.services.tracker import (
    application_count_today,
    create_application,
    is_applied,
    record_manual_action,
    upsert_job,
    update_application,
)


class JobPilotAgent:
    def __init__(self, profile: dict[str, Any] | None = None):
        from app.db import init_db

        init_db()
        self.profile = profile or load_profile()

    def status(self) -> dict[str, Any]:
        with SessionLocal() as session:
            applications_total = session.query(Application).count()
            manual_pending = (
                session.query(ManualAction)
                .filter(ManualAction.resolved.is_(False))
                .count()
            )

        return {
            "daily_limit": int(
                self.profile["automation"]["daily_application_limit"]
            ),
            "minimum_match_score": float(
                self.profile["automation"]["minimum_match_score"]
            ),
            "applications_total": applications_total,
            "applications_today": application_count_today(),
            "manual_actions_pending": manual_pending,
        }

    def rank_jobs(
        self,
        jobs: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        ranked: list[dict[str, Any]] = []
        threshold = float(
            self.profile["automation"]["minimum_match_score"]
        )

        for job in jobs:
            if is_applied(job["external_id"]):
                continue

            score = score_job(job, self.profile)

            job = dict(job)
            job["match_score"] = score

            upsert_job(job, score)

            if score >= threshold:
                ranked.append(job)

        return sorted(
            ranked,
            key=lambda item: item["match_score"],
            reverse=True,
        )

    def daily_limit_remaining(self) -> int:
        limit = int(
            self.profile["automation"]["daily_application_limit"]
        )

        return max(
            0,
            limit - application_count_today(),
        )

    async def apply_ranked_jobs(
        self,
        adapter,
        jobs: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []

        profile_auto_apply = bool(
            self.profile["automation"].get("auto_apply", False)
        )

        if not settings.enable_applications or not profile_auto_apply:
            return results

        remaining = self.daily_limit_remaining()

        if remaining <= 0:
            return results

        candidate = self.profile["candidate"]

        for job in jobs[:remaining]:
            if is_applied(job["external_id"]):
                continue

            persisted = upsert_job(
                job,
                float(job["match_score"]),
            )

            application = create_application(
                persisted.id,
                job,
                status="APPLYING",
                reason="application_attempt_started",
            )

            result = await adapter.apply_to_job(
                job,
                candidate,
                settings.screenshot_dir,
            )

            update_application(
                application.id,
                status=result.status,
                reason=result.reason,
                screenshot=result.screenshot,
            )

            item = {
                "application_id": application.id,
                "company": job.get("company", ""),
                "title": job.get("title", ""),
                "status": result.status,
                "reason": result.reason,
            }

            results.append(item)

            if result.status == "MANUAL_ACTION_REQUIRED":
                record_manual_action(
                    application.id,
                    job.get("company", ""),
                    job["url"],
                    result.reason,
                    result.screenshot,
                )

                notify_manual(
                    job.get("company", ""),
                    job["url"],
                    result.reason,
                )

        return results