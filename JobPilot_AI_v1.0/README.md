# JobPilot AI — v1.0

JobPilot is a local job-discovery and application-tracking agent built around a Naukri browser session.

The project is deliberately split into small layers:

1. **Configuration** — environment variables + `config/profile.yaml`
2. **Database** — jobs, applications and manual-action queue
3. **Matcher** — deterministic scoring and exclusion rules
4. **Naukri adapter** — browser session, job extraction and application-flow detection
5. **Agent** — orchestration, duplicate protection and daily limit
6. **Dashboard/API** — status, applications and manual actions
7. **Tests** — offline unit/integration tests for the deterministic parts

## Important safety behavior

- CAPTCHA, OTP and MFA are never bypassed.
- External/company-site application redirects are sent to the manual-action queue.
- Unsupported or incomplete forms are sent to the manual-action queue instead of being guessed.
- Application execution has a separate environment kill switch: `JOBPILOT_ENABLE_APPLICATIONS=false` by default.
- The first validation run should always be a dry run.

## 1. Create the environment

Windows:

```cmd
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python setup_playwright.py
```

Copy `.env.example` to `.env` if you want custom settings.

## 2. Validate the installation

From the project root:

```cmd
python -m pytest -q
python -m compileall app tests connect_naukri.py dry_run_search.py run_agent.py run.py setup_playwright.py
```

Both commands should complete without errors.

## 3. Login to Naukri

```cmd
python connect_naukri.py
```

A visible Chromium window opens. Complete your own login and any CAPTCHA/OTP/MFA yourself. Press ENTER in the terminal after the account is logged in.

The session is stored in `data/browser/naukri_state.json`. Do not share that file.

## 4. Dry-run discovery and matching

```cmd
python dry_run_search.py
```

This searches the configured role/location combinations, removes duplicates, scores jobs and stores matching jobs. **No applications are submitted.**

## 5. Enable application execution only after dry-run validation

In `.env`:

```text
JOBPILOT_ENABLE_APPLICATIONS=true
```

Then:

```cmd
python run_agent.py
```

The agent will still obey the configured daily limit and profile threshold. Simple in-platform application flows can be attempted. CAPTCHA/OTP/MFA, external redirects, unsupported forms and uncertain confirmation states are placed in the manual-action queue.

## 6. Dashboard

```cmd
python run.py
```

Open `http://127.0.0.1:8000/`.

Useful endpoints:

- `/api/status`
- `/api/applications`
- `/api/manual-actions`
- `POST /api/manual-actions/{id}/resolve`

## Data layout

```text
app/                 application code
config/              candidate/job preferences
data/                local database, browser state and screenshots
tests/                offline tests
```

The virtual environment, browser session, database and screenshots are intentionally not packaged into the release ZIP.

## Naukri adapter note

Naukri can change its front-end and application flow. The integration is isolated in `app/adapters/naukri.py` so that selector or flow changes do not require rewriting the database, matcher or agent.

The project can be validated offline, but a live Naukri search/application run still depends on the current Naukri site, your logged-in account, network connectivity and the site's current DOM/application flow.
