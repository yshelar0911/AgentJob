from __future__ import annotations

from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy import select

from app.db import Application, ManualAction, SessionLocal
from app.services.agent import JobPilotAgent


app = FastAPI(title="JobPilot AI", version="1.0.0")
agent = JobPilotAgent()


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    status = agent.status()
    return f"""
    <html>
      <head><title>JobPilot AI</title></head>
      <body style="font-family:Arial;max-width:900px;margin:40px auto">
        <h1>JobPilot AI</h1>
        <p>Job discovery, matching, application tracking and manual-intervention dashboard.</p>
        <ul>
          <li>Daily application limit: {status['daily_limit']}</li>
          <li>Applications today: {status['applications_today']}</li>
          <li>Minimum match score: {status['minimum_match_score']}%</li>
          <li>Total applications tracked: {status['applications_total']}</li>
          <li>Pending manual actions: {status['manual_actions_pending']}</li>
        </ul>
        <p>API: <a href="/api/status">/api/status</a></p>
      </body>
    </html>
    """


@app.get("/api/status")
def api_status() -> dict:
    return agent.status()


@app.get("/api/applications")
def applications() -> list[dict]:
    with SessionLocal() as session:
        rows = session.scalars(select(Application).order_by(Application.id.desc())).all()
        return [
            {
                "id": row.id,
                "company": row.company,
                "title": row.title,
                "url": row.url,
                "status": row.status,
                "reason": row.reason,
                "applied_at": row.applied_at.isoformat() if row.applied_at else None,
            }
            for row in rows
        ]


@app.get("/api/manual-actions")
def manual_actions() -> list[dict]:
    with SessionLocal() as session:
        rows = session.scalars(
            select(ManualAction)
            .where(ManualAction.resolved.is_(False))
            .order_by(ManualAction.id.desc())
        ).all()
        return [
            {
                "id": row.id,
                "application_id": row.application_id,
                "company": row.company,
                "url": row.url,
                "reason": row.reason,
                "screenshot": row.screenshot,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ]


@app.post("/api/manual-actions/{action_id}/resolve")
def resolve_manual_action(action_id: int) -> dict:
    with SessionLocal() as session:
        action = session.get(ManualAction, action_id)
        if action is None:
            raise HTTPException(status_code=404, detail="Manual action not found")
        action.resolved = True
        action.resolved_at = datetime.utcnow()
        session.commit()
        return {"id": action.id, "resolved": True}
