# Legal Bridge – AI Case Management System

A full-stack legal practice management web application built with **Python, Django, Django REST Framework, MySQL, HTML5, CSS3, JavaScript and Bootstrap 5**.
Law firms use it to manage cases, lawyers, clients, documents and appointments, with optional AI summarization, extraction and case search.

---

## Features

| Module | What it does |
|---|---|
| **Authentication** | Register, login/logout, forgot/reset password (email), profile, role-based access (Admin, Lawyer, Client), JWT for the API |
| **Admin Dashboard** | Totals for users, lawyers, clients, cases, pending/completed cases, case pipeline chart, recent activity, upcoming appointments |
| **Lawyer Management** | Add / view / update / delete lawyers, professional profiles, assign cases |
| **Client Management** | Add / view / update / delete clients, client case history |
| **Case Management** | Auto-generated Case IDs (`LB-2026-0001`), title, description, category, status, priority, filing & hearing dates, court, lawyer assignment, search and filters, activity timeline and notes |
| **Document Management** | Upload / view / download / delete, attach to cases, categorize, text extraction from PDF/DOCX/TXT |
| **Appointments** | Schedule, edit and cancel lawyer–client appointments, upcoming / all views |
| **AI Assistant** | Document summarization, case summarization, key-information extraction (parties, dates, amounts, obligations, risks), natural-language case search |
| **REST API** | Full CRUD for every module — see [docs/API.md](docs/API.md) |

---

## Project Structure

```
LegalBridge/
├── manage.py
├── requirements.txt
├── .env.example            # copy to .env
├── README.md
├── config/                 # settings.py, urls.py, wsgi.py, asgi.py
├── accounts/               # custom User model, auth, roles, dashboard, seed_data command
├── lawyers/                # LawyerProfile
├── clients/                # ClientProfile
├── cases/                  # LegalCase, CaseActivity
├── documents/              # CaseDocument, text extraction
├── appointments/           # Appointment
├── ai_assistant/           # AI provider integration + AIInteractionLog
├── templates/              # base.html, dashboard.html, accounts/, cases/, lawyers/, clients/, documents/, appointments/, ai_assistant/
├── static/                 # css/, js/
├── media/                  # uploaded documents (created automatically)
├── database/setup_mysql.sql
├── docs/API.md
└── tests/test_smoke.py     # end-to-end tests
```

Each app contains `models.py`, `views.py`, `urls.py`, `forms.py`, `serializers.py`, `api_views.py`, `api_urls.py`, `admin.py` and `migrations/`.

---

## Database Design (MySQL)

| Table | Model | Key relationships |
|---|---|---|
| `users` | `accounts.User` | custom user with `role` = ADMIN / LAWYER / CLIENT |
| `lawyers` | `LawyerProfile` | one-to-one → users |
| `clients` | `ClientProfile` | one-to-one → users |
| `legal_cases` | `LegalCase` | FK → clients, FK → lawyers (assigned), FK → users (created_by) |
| `case_documents` | `CaseDocument` | FK → legal_cases, FK → users (uploaded_by) |
| `appointments` | `Appointment` | FK → lawyers, FK → clients, FK → legal_cases (optional) |
| `case_activities` | `CaseActivity` | FK → legal_cases, FK → users — audit trail |
| `ai_interaction_logs` | `AIInteractionLog` | FK → users, legal_cases, case_documents |

---

## Setup in Visual Studio Code (Windows)

Open the `LegalBridge` folder in VS Code, then open a terminal (**Terminal → New Terminal**) and run the steps below.

### 1. Prerequisites
- Python 3.10+ (`python --version`)
- MySQL Server 8.x running (`MySQL80` service)

### 2. Virtual environment and dependencies
A `.venv` is already present. To create it from scratch:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
If PowerShell blocks activation, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
In VS Code, choose **Python: Select Interpreter → .venv**.

### 3. Create the MySQL database
```powershell
mysql -u root -p < database\setup_mysql.sql
```
This creates the `legal_bridge_db` database (utf8mb4) and a `legalbridge` user. Edit the password in the SQL file first if you like. (Or create only the database and use `root`.)

### 4. Configure `.env`
```powershell
copy .env.example .env
```
Edit `.env`:
```ini
DB_ENGINE=mysql
DB_NAME=legal_bridge_db
DB_USER=legalbridge
DB_PASSWORD=ChangeMe_LegalBridge#2026
DB_HOST=127.0.0.1
DB_PORT=3306
SECRET_KEY=any-long-random-string
```
> `DB_ENGINE=sqlite` switches to a local `db.sqlite3` file — handy for a quick demo without MySQL.

### 5. Migrate, seed and run
```powershell
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```
Open **http://127.0.0.1:8000**

### 6. Demo accounts (created by `seed_data`)

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin@12345` |
| Lawyer | `adv_meera` | `Lawyer@12345` |
| Client | `client_rahul` | `Client@12345` |

Other seeded lawyers: `adv_arjun`, `adv_sophia`; clients: `client_ananya`, `client_daniel`, `client_apex` (same passwords per role). Change these before any real use.

### 7. Create your own admin
```powershell
python manage.py createsuperuser
```
Superusers get the Admin role automatically and can also use the Django admin at **/admin/**.

### 8. Run the tests
```powershell
python manage.py test tests
```
11 end-to-end tests cover every page for every role, CRUD for cases/lawyers/clients/appointments, document upload/download, role restrictions, the REST API with JWT, and AI behaviour without a key.

---

## AI Configuration

AI features call a real provider API. **Nothing is generated or faked without a key** — the UI shows "AI not configured" and the buttons are disabled.

1. Get an API key from your provider:
   - **Anthropic Claude (default)**: https://console.anthropic.com/settings/keys
   - Google Gemini: https://aistudio.google.com/app/apikey
   - OpenAI: https://platform.openai.com/api-keys
   - Any OpenAI-compatible server (e.g. a local Ollama at `http://localhost:11434/v1`)
2. Set it in `.env`:
   ```ini
   AI_PROVIDER=anthropic       # anthropic | gemini | openai | openai_compatible
   AI_API_KEY=your-real-key
   AI_MODEL=                   # blank = provider default
   AI_BASE_URL=                # only for openai_compatible
   AI_TIMEOUT_SECONDS=120
   ```
   Defaults when `AI_MODEL` is blank: `claude-opus-5-5` (Anthropic), `gemini-2.5-flash` (Gemini), `gpt-4o-mini` (OpenAI). For a cheaper/faster Claude, set `AI_MODEL=claude-sonnet-5-5` or `claude-haiku-5-5`.
3. Restart `runserver`. The AI Assistant page shows **Connected** with the provider and model.

The integration lives in [ai_assistant/services.py](ai_assistant/services.py). Claude is called through the official `anthropic` Python SDK. Requests turn on Anthropic's server-side refusal fallback (`fallbacks="default"`): if the model declines a request, the API retries it on a fallback model. If every model declines, the app shows "Claude declined to process this request." To turn the fallback off, remove the `betas` and `fallbacks` arguments in `AnthropicProvider.generate`.

To add another provider, subclass `BaseAIProvider`, implement `generate(system_prompt, user_prompt)`, and register it in `get_ai_provider()`.

---

## Password Reset Emails

By default `EMAIL_BACKEND` is the console backend: the reset link is printed in the terminal running `runserver`. For real email, set `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` and the SMTP settings in `.env` (for Gmail, use an App Password).

---

## API Testing with Postman

1. `POST http://127.0.0.1:8000/api/auth/login/` with JSON `{"username":"admin","password":"Admin@12345"}`
2. Copy `access` from the response.
3. On other requests: **Authorization → Bearer Token** → paste.

Full endpoint list: [docs/API.md](docs/API.md).

---

## Git & GitHub

```powershell
git init
git add .
git commit -m "Legal Bridge - AI Case Management System"
git branch -M main
git remote add origin https://github.com/<your-username>/LegalBridge.git
git push -u origin main
```
`.env`, `.venv/`, `db.sqlite3` and `media/` are git-ignored.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Access denied for user` | Wrong `DB_USER`/`DB_PASSWORD` in `.env` |
| `Unknown database 'legal_bridge_db'` | Run step 3 |
| `Can't connect to MySQL server` | Start the MySQL service: `Get-Service MySQL*` / `Start-Service MySQL80` |
| `cryptography package is required` | `pip install -r requirements.txt` (needed for MySQL 8 auth) |
| Static files missing with `DEBUG=False` | `python manage.py collectstatic` and serve `staticfiles/` |
