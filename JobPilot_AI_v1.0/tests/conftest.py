import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault(
    "JOBPILOT_DB_URL",
    f"sqlite:///{(PROJECT_ROOT / 'data' / 'test_jobpilot.db').as_posix()}",
)
os.environ.setdefault("JOBPILOT_ENABLE_APPLICATIONS", "false")
