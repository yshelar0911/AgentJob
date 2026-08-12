from datetime import datetime, timezone

from app.db import Application, Base, Job, SessionLocal, engine, init_db
from app.services.tracker import application_count_today, is_applied, upsert_job


def setup_function():
    Base.metadata.drop_all(engine)
    init_db()


def teardown_function():
    Base.metadata.drop_all(engine)


def test_upsert_job_and_duplicate_application_detection():
    data = {
        "external_id": "abc-123",
        "company": "Acme",
        "title": "Java Developer",
        "location": "Pune",
        "url": "https://example.com/job",
        "description": "Java Spring Boot",
    }
    job = upsert_job(data, 82.5)
    assert job.id is not None
    assert not is_applied("abc-123")

    with SessionLocal() as session:
        session.add(
            Application(
                job_id=job.id,
                company="Acme",
                title="Java Developer",
                url=data["url"],
                status="APPLIED",
                applied_at=datetime.now(timezone.utc),
            )
        )
        session.commit()

    assert is_applied("abc-123")
    assert application_count_today() == 1
