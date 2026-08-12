from __future__ import annotations

from datetime import datetime, time, timedelta, timezone
from typing import Any

from sqlalchemy import func, select

from app.db import Application, Job, ManualAction, SessionLocal


APPLIED_STATUSES = {"APPLIED"}

UPDATABLE_APPLICATION_FIELDS = {
    "status",
    "reason",
    "screenshot",
    "applied_at",
}


def get_job_by_external_id(external_id: str) -> Job | None:
    with SessionLocal() as session:
        return session.scalar(
            select(Job).where(Job.external_id == external_id)
        )


def upsert_job(data: dict[str, Any], score: float) -> Job:
    with SessionLocal() as session:
        job = session.scalar(
            select(Job).where(Job.external_id == data["external_id"])
        )

        if job is None:
            job = Job(
                external_id=data["external_id"],
                company=data.get("company", ""),
                title=data.get("title", ""),
                location=data.get("location", ""),
                url=data["url"],
                description=data.get("description", ""),
                match_score=score,
            )
            session.add(job)
        else:
            job.company = data.get("company", job.company)
            job.title = data.get("title", job.title)
            job.location = data.get("location", job.location)
            job.url = data.get("url", job.url)
            job.description = data.get("description", job.description)
            job.match_score = score
            job.updated_at = datetime.now(timezone.utc)

        session.commit()
        session.refresh(job)

        return job


def is_applied(external_id: str) -> bool:
    with SessionLocal() as session:
        job_id = session.scalar(
            select(Job.id).where(Job.external_id == external_id)
        )

        if job_id is None:
            return False

        return (
            session.scalar(
                select(func.count(Application.id)).where(
                    Application.job_id == job_id,
                    Application.status.in_(APPLIED_STATUSES),
                )
            )
            or 0
        ) > 0


def application_count_today() -> int:
    now = datetime.now(timezone.utc)

    start = datetime.combine(
        now.date(),
        time.min,
        tzinfo=timezone.utc,
    )
    end = start + timedelta(days=1)

    with SessionLocal() as session:
        return int(
            session.scalar(
                select(func.count(Application.id)).where(
                    Application.status.in_(APPLIED_STATUSES),
                    Application.applied_at >= start,
                    Application.applied_at < end,
                )
            )
            or 0
        )


def create_application(
    job_id: int,
    data: dict[str, Any],
    status: str,
    reason: str = "",
    screenshot: str = "",
) -> Application:
    with SessionLocal() as session:
        application = Application(
            job_id=job_id,
            company=data.get("company", ""),
            title=data.get("title", ""),
            url=data["url"],
            status=status,
            reason=reason,
            screenshot=screenshot,
            applied_at=(
                datetime.now(timezone.utc)
                if status == "APPLIED"
                else None
            ),
        )

        session.add(application)
        session.commit()
        session.refresh(application)

        return application


def update_application(
    application_id: int,
    **changes: Any,
) -> None:
    with SessionLocal() as session:
        application = session.get(Application, application_id)

        if application is None:
            raise ValueError(
                f"Application {application_id} does not exist"
            )

        for key, value in changes.items():
            if key not in UPDATABLE_APPLICATION_FIELDS:
                raise ValueError(
                    f"Unknown or non-updatable Application field: {key}"
                )

            setattr(application, key, value)

        if (
            changes.get("status") == "APPLIED"
            and application.applied_at is None
        ):
            application.applied_at = datetime.now(timezone.utc)

        session.commit()


def record_manual_action(
    application_id: int,
    company: str,
    url: str,
    reason: str,
    screenshot: str = "",
) -> ManualAction:
    with SessionLocal() as session:
        item = ManualAction(
            application_id=application_id,
            company=company,
            url=url,
            reason=reason,
            screenshot=screenshot,
        )

        session.add(item)
        session.commit()
        session.refresh(item)

        return item


def pending_manual_actions() -> list[ManualAction]:
    with SessionLocal() as session:
        return list(
            session.scalars(
                select(ManualAction)
                .where(ManualAction.resolved.is_(False))
                .order_by(ManualAction.id.desc())
            ).all()
        )