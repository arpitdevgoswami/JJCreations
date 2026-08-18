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

3. Copy the example env and fill values:

```bash
copy .env.example .env   # Windows
cp .env.example .env     # macOS / Linux
# Edit .env and fill SMTP_PASS, SECRET_KEY, etc.
```

**Important environment variables** 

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

