from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url


PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)

    if value is None:
        return default

    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)

    if value is None or not value.strip():
        return default

    return int(value)


def _env_float(name: str, default: float) -> float:
    value = os.getenv(name)

    if value is None or not value.strip():
        return default

    return float(value)


@dataclass(frozen=True)
class Settings:
    headless: bool
    daily_limit: int
    min_match_score: float
    db_url: str
    profile_file: Path
    storage_dir: Path
    screenshot_dir: Path
    telegram_token: str
    telegram_chat_id: str
    search_pages: int
    request_timeout_seconds: int
    enable_applications: bool

    @classmethod
    def from_env(cls) -> "Settings":
        db_url = os.getenv("JOBPILOT_DB_URL", "").strip()

        if not db_url:
            db_url = (
                f"sqlite:///"
                f"{(PROJECT_ROOT / 'data' / 'jobpilot.db').as_posix()}"
            )

        profile_file = Path(
            os.getenv(
                "JOBPILOT_PROFILE_FILE",
                str(PROJECT_ROOT / "config" / "profile.yaml"),
            )
        ).expanduser()

        if not profile_file.is_absolute():
            profile_file = (PROJECT_ROOT / profile_file).resolve()

        storage_dir = Path(
            os.getenv(
                "JOBPILOT_STORAGE_DIR",
                str(PROJECT_ROOT / "data" / "browser"),
            )
        ).expanduser()

        if not storage_dir.is_absolute():
            storage_dir = (PROJECT_ROOT / storage_dir).resolve()

        screenshot_dir = Path(
            os.getenv(
                "JOBPILOT_SCREENSHOT_DIR",
                str(PROJECT_ROOT / "data" / "screenshots"),
            )
        ).expanduser()

        if not screenshot_dir.is_absolute():
            screenshot_dir = (PROJECT_ROOT / screenshot_dir).resolve()

        daily_limit = _env_int("JOBPILOT_DAILY_LIMIT", 50)
        min_match_score = _env_float(
            "JOBPILOT_MIN_MATCH_SCORE",
            75.0,
        )
        search_pages = _env_int("JOBPILOT_SEARCH_PAGES", 1)
        timeout = _env_int(
            "JOBPILOT_REQUEST_TIMEOUT_SECONDS",
            30,
        )

        if daily_limit < 0:
            raise ValueError(
                "JOBPILOT_DAILY_LIMIT cannot be negative"
            )

        if not 0 <= min_match_score <= 100:
            raise ValueError(
                "JOBPILOT_MIN_MATCH_SCORE must be between 0 and 100"
            )

        if search_pages < 1:
            raise ValueError(
                "JOBPILOT_SEARCH_PAGES must be at least 1"
            )

        if timeout < 5:
            raise ValueError(
                "JOBPILOT_REQUEST_TIMEOUT_SECONDS must be at least 5"
            )

        return cls(
            headless=_env_bool(
                "JOBPILOT_HEADLESS",
                False,
            ),
            daily_limit=daily_limit,
            min_match_score=min_match_score,
            db_url=db_url,
            profile_file=profile_file,
            storage_dir=storage_dir,
            screenshot_dir=screenshot_dir,
            telegram_token=os.getenv(
                "JOBPILOT_TELEGRAM_BOT_TOKEN",
                "",
            ).strip(),
            telegram_chat_id=os.getenv(
                "JOBPILOT_TELEGRAM_CHAT_ID",
                "",
            ).strip(),
            search_pages=search_pages,
            request_timeout_seconds=timeout,
            enable_applications=_env_bool(
                "JOBPILOT_ENABLE_APPLICATIONS",
                False,
            ),
        )

    @property
    def is_sqlite(self) -> bool:
        return make_url(self.db_url).get_backend_name() == "sqlite"


settings = Settings.from_env()

settings.storage_dir.mkdir(
    parents=True,
    exist_ok=True,
)

settings.screenshot_dir.mkdir(
    parents=True,
    exist_ok=True,
)

if settings.is_sqlite:
    database = make_url(settings.db_url).database

    if database and database != ":memory:":
        Path(database).expanduser().parent.mkdir(
            parents=True,
            exist_ok=True,
        )