# JJ Creation — Flask Enquiries Backend

Small Flask app to collect enquiries for JJ Creation (wedding & event photography).

**Quick Links**

- **App:** [app.py](app.py)
- **Frontend:** [index.html](index.html)
- **Deps:** [requirements.txt](requirements.txt)
- **Procfile:** [Procfile](Procfile)
- **Env example:** [.env.example](.env.example)
- **Helpers / tests:** [make_admin_hash.py](make_admin_hash.py), [test_smtp.py](test_smtp.py), [submit_form.py](submit_form.py)

**Prerequisites**

- Python 3.11+ installed
- A Gmail account with an App Password (if using Gmail SMTP) or another SMTP provider

**Setup (local)**

1. Clone the repo and change directory:

```bash
git clone <repo-url>
cd JJCreation
```

2. Create and activate a virtual environment, then install dependencies:

```bash
python -m venv .venv
# Windows
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate
python -m pip install -r requirements.txt
```

3. Copy the example env and fill values (do NOT commit `.env`):

```bash
copy .env.example .env   # Windows
cp .env.example .env     # macOS / Linux
# Edit .env and fill SMTP_PASS, SECRET_KEY, etc.
```

**Important environment variables** (see [.env.example](.env.example))

- `SECRET_KEY`: random hex string for Flask sessions
- `ADMIN_USER`: admin username
- `ADMIN_PASS` / `ADMIN_PASS_HASH`: admin password (prefer hashed `ADMIN_PASS_HASH`)
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `NOTIFY_EMAIL`
- `HOST`, `PORT`, `DEBUG` (control runtime)

**Run (development)**

```bash
# enable debug for local development
$env:DEBUG="1"     # PowerShell
export DEBUG=1      # bash
python app.py
```

**Run (production)**

Use a WSGI server such as `gunicorn`. The included `Procfile` is ready for Heroku-style deploys.

```bash
python -m pip install -r requirements.txt
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

**Tests / Verification**

- `test_smtp.py`: verifies SMTP login and attempts a test send. Run after setting `SMTP_PASS` in `.env` or env.
- `submit_form.py`: submits a sample enquiry to the running app `/api/enquiry`.

**Admin password (recommended)**

Generate a secure hashed admin password locally and set `ADMIN_PASS_HASH` in `.env`:

```bash
python make_admin_hash.py "your-new-password"
# copy the printed hash into .env as ADMIN_PASS_HASH=<hash>
```

**Files to commit (recommended)**

- **App code:** [app.py](app.py)
- **Frontend:** [index.html](index.html)
- **Deps:** [requirements.txt](requirements.txt)
- **Procfile:** [Procfile](Procfile)
- **Helpers/tests:** [make_admin_hash.py](make_admin_hash.py), [test_smtp.py](test_smtp.py), [submit_form.py](submit_form.py)
- **Env example:** [.env.example](.env.example)
- **Ignore list:** [.gitignore](.gitignore)

**Do NOT commit**

- `.env` (contains secrets)
- `jjcreation.db` (SQLite DB)
- virtual environment directories (`.venv/`) and `__pycache__`

**Security checklist before deploy**

- Use `ADMIN_PASS_HASH` instead of `ADMIN_PASS` in production.
- Store secrets in a secret manager or CI/CD environment, not in `.env` in source control.
- Run behind HTTPS (TLS) and a reverse proxy (nginx).
- Replace SQLite with Postgres/MySQL for production scale and add migrations.

**Deployment notes / next steps**

- Consider adding a `Dockerfile` and `docker-compose.yml` with Postgres for reproducible deployments.
- Add logging / monitoring (Sentry) and health checks.
- Pin dependency versions and run a security scan on dependencies.

**Docker / docker-compose (optional)**

This project includes a `Dockerfile` and a `docker-compose.yml` that brings up a `web` service and a `Postgres` database. Note: the app currently uses SQLite by default; migrating to Postgres requires updating `app.py` to read `DATABASE_URL` and switch to a Postgres driver (psycopg/built-in DB-API).

Quick start with docker-compose (recommended for reproducible environments):

1. Copy the docker env example to `.env` and fill secrets:

```bash
cp env.docker.example .env
# Edit .env and add SMTP_PASS, SECRET_KEY, etc.
```

2. Build and start services:

```bash
docker compose up --build -d
```

3. Stop and remove:

```bash
docker compose down
```

If you want, I can also:
- update the app to support `DATABASE_URL` and switch to Postgres, and
- add a `docker-compose` setup that runs migrations and seeds the DB.


---


