from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from app.settings import settings


@lru_cache(maxsize=1)
def load_profile(path: str | Path | None = None) -> dict[str, Any]:
    profile_path = Path(path) if path else settings.profile_file
    profile_path = profile_path.expanduser().resolve()

    if not profile_path.exists():
        raise FileNotFoundError(
            f"Profile file not found: {profile_path}"
        )

    if not profile_path.is_file():
        raise ValueError(
            f"Profile path is not a file: {profile_path}"
        )

    with profile_path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file) or {}

    if not isinstance(data, dict):
        raise ValueError(
            "Profile YAML must contain a top-level mapping"
        )

    _validate_profile(data)

    return data


def _validate_profile(profile: dict[str, Any]) -> None:
    required_sections = (
        "candidate",
        "preferences",
        "automation",
        "notifications",
    )

    for section in required_sections:
        if section not in profile:
            raise ValueError(
                f"Profile must contain a '{section}' mapping"
            )

        if not isinstance(profile[section], dict):
            raise ValueError(
                f"Profile '{section}' must be a mapping"
            )

    candidate = profile["candidate"]
    preferences = profile["preferences"]
    automation = profile["automation"]
    notifications = profile["notifications"]

    _validate_candidate(candidate)
    _validate_preferences(preferences)
    _validate_automation(automation)
    _validate_notifications(notifications)


def _validate_candidate(candidate: dict[str, Any]) -> None:
    numeric_fields = {
        "current_ctc_lpa": "candidate.current_ctc_lpa",
        "expected_ctc_lpa": "candidate.expected_ctc_lpa",
        "experience_years": "candidate.experience_years",
        "notice_period_days": "candidate.notice_period_days",
    }

    for field, field_name in numeric_fields.items():
        value = candidate.get(field)

        if value is None:
            raise ValueError(
                f"{field_name} must be provided"
            )

        try:
            numeric_value = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"{field_name} must be numeric"
            ) from exc

        if numeric_value < 0:
            raise ValueError(
                f"{field_name} cannot be negative"
            )

    if not isinstance(candidate.get("resume_path"), str):
        raise ValueError(
            "candidate.resume_path must be a string"
        )


def _validate_preferences(
    preferences: dict[str, Any],
) -> None:
    required_lists = (
        "locations",
        "work_modes",
        "roles",
        "skills",
        "exclude_keywords",
        "preferred_company_types",
    )

    for key in required_lists:
        value = preferences.get(key)

        if not isinstance(value, list):
            raise ValueError(
                f"preferences.{key} must be a list"
            )

        if not all(isinstance(item, str) for item in value):
            raise ValueError(
                f"preferences.{key} must contain only strings"
            )

    try:
        minimum_salary = float(
            preferences.get("minimum_salary_lpa", 0)
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "preferences.minimum_salary_lpa must be numeric"
        ) from exc

    if minimum_salary < 0:
        raise ValueError(
            "preferences.minimum_salary_lpa cannot be negative"
        )


def _validate_automation(
    automation: dict[str, Any],
) -> None:
    try:
        daily_limit = int(
            automation.get("daily_application_limit", 0)
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "automation.daily_application_limit must be an integer"
        ) from exc

    if daily_limit < 0:
        raise ValueError(
            "automation.daily_application_limit cannot be negative"
        )

    try:
        score = float(
            automation.get("minimum_match_score", 0)
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "automation.minimum_match_score must be numeric"
        ) from exc

    if not 0 <= score <= 100:
        raise ValueError(
            "automation.minimum_match_score must be between 0 and 100"
        )

    if not isinstance(
        automation.get("auto_apply"),
        bool,
    ):
        raise ValueError(
            "automation.auto_apply must be a boolean"
        )

    manual_intervention_on = automation.get(
        "manual_intervention_on"
    )

    if not isinstance(manual_intervention_on, list):
        raise ValueError(
            "automation.manual_intervention_on must be a list"
        )

    if not all(
        isinstance(item, str)
        for item in manual_intervention_on
    ):
        raise ValueError(
            "automation.manual_intervention_on must contain only strings"
        )

    if not isinstance(
        automation.get("retry_failed_applications"),
        bool,
    ):
        raise ValueError(
            "automation.retry_failed_applications must be a boolean"
        )

    try:
        max_retries = int(
            automation.get("max_retries", 0)
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "automation.max_retries must be an integer"
        ) from exc

    if max_retries < 0:
        raise ValueError(
            "automation.max_retries cannot be negative"
        )


def _validate_notifications(
    notifications: dict[str, Any],
) -> None:
    for key in (
        "end_of_day",
        "manual_intervention",
    ):
        if not isinstance(
            notifications.get(key),
            bool,
        ):
            raise ValueError(
                f"notifications.{key} must be a boolean"
            )