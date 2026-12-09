# Legal Bridge – REST API Reference

Base URL (development): `http://127.0.0.1:8000`

All endpoints except **register** and **login** require authentication. Two methods are supported:

| Method | How |
|---|---|
| **JWT (recommended for Postman)** | `POST /api/auth/login/` → copy `access` → send header `Authorization: Bearer <access>` |
| **Session** | Log in through the web UI; the browsable API at any `/api/...` URL then works in the same browser |

List endpoints are paginated (`?page=2`, 20 per page) and support `?search=` and `?ordering=` where noted.
Results are always scoped by role: **Admin** sees everything, **Lawyer** sees their assigned cases and related records, **Client** sees only their own.

---

## 1. Authentication — `/api/auth/`

| Method | Endpoint | Body / Params | Notes |
|---|---|---|---|
| POST | `/api/auth/register/` | `username, email, first_name, last_name, password, role (CLIENT\|LAWYER), phone` | Public. Returns user + JWT tokens |
| POST | `/api/auth/login/` | `username` (or `email`), `password` | Public. Returns `{ user, access, refresh }` |
| POST | `/api/auth/token/refresh/` | `refresh` | New access token |
| GET / PATCH | `/api/auth/profile/` | user fields | Current user's profile |
| POST | `/api/auth/change-password/` | `old_password, new_password` | |
| GET / POST | `/api/auth/users/` | `?role=LAWYER&is_active=true` | **Admin only** — user management |
| GET / PUT / PATCH / DELETE | `/api/auth/users/{id}/` | | **Admin only** |

**Example – login**
```http
POST /api/auth/login/
Content-Type: application/json

{"username": "admin", "password": "Admin@12345"}
```

## 2. Lawyers — `/api/lawyers/`

| Method | Endpoint | Notes |
|---|---|---|
| GET | `/api/lawyers/` | `?search=` name, `?specialization=`, `?availability_status=`, `?is_verified=` |
| POST | `/api/lawyers/` | Admin only. Creates user + lawyer profile |
| GET / PUT / PATCH / DELETE | `/api/lawyers/{id}/` | Delete: Admin only |
| POST | `/api/lawyers/{id}/assign-case/` | Admin only. Body `{"case_id": 3}` — assign a case to this lawyer |

## 3. Clients — `/api/clients/`

| Method | Endpoint | Notes |
|---|---|---|
| GET | `/api/clients/` | `?search=` name/email/company |
| POST | `/api/clients/` | Admin/Lawyer |
| GET / PUT / PATCH / DELETE | `/api/clients/{id}/` | Delete: Admin only |

## 4. Legal Cases — `/api/cases/`

| Method | Endpoint | Notes |
|---|---|---|
| GET | `/api/cases/` | Filters: `?status=PENDING\|IN_PROGRESS\|COMPLETED`, `?priority=`, `?category=`, `?assigned_lawyer=`, `?client=`, `?search=` |
| POST | `/api/cases/` | `case_id` is generated automatically (e.g. `LB-2026-0006`) |
| GET / PUT / PATCH / DELETE | `/api/cases/{id}/` | Delete: Admin only |
| GET | `/api/cases/{id}/activities/` | Case activity timeline |
| POST | `/api/cases/{id}/activities/` | Body `{"description": "Hearing adjourned"}` — add a note |

**Example – create a case**
```json
{
  "title": "Breach of Lease Agreement",
  "category": "Civil",
  "status": "PENDING",
  "priority": "HIGH",
  "client": 1,
  "assigned_lawyer": 2,
  "filing_date": "2026-11-27",
  "hearing_date": "2026-12-15",
  "court_name": "District Court, Kollam",
  "description": "Tenant failed to pay rent for 4 months."
}
```

## 5. Documents — `/api/documents/`

| Method | Endpoint | Notes |
|---|---|---|
| GET | `/api/documents/` | `?case=`, `?category=`, `?file_extension=`, `?search=` |
| POST | `/api/documents/` | **multipart/form-data**: `case, title, category, file, description`. Allowed: .pdf .docx .txt .md .csv .png .jpg .jpeg (max 15 MB) |
| GET / PATCH / DELETE | `/api/documents/{id}/` | Response includes `file` URL for download |

In Postman: Body → *form-data*, set the `file` key type to **File**.

## 6. Appointments — `/api/appointments/`

| Method | Endpoint | Notes |
|---|---|---|
| GET | `/api/appointments/` | `?status=`, `?appointment_type=`, `?lawyer=`, `?client=`, `?case=` |
| POST | `/api/appointments/` | `title, appointment_type, lawyer, client, case, scheduled_at (ISO 8601), duration_minutes, location_or_link, notes` |
| GET / PUT / PATCH / DELETE | `/api/appointments/{id}/` | |
| POST | `/api/appointments/{id}/cancel/` | Marks status `CANCELLED` |

## 7. AI Assistant — `/api/ai/`

Requires `AI_API_KEY` in `.env`. Without it these return **503** with a configuration message; a provider error (bad key, unreadable document) returns **400** with the provider's message. No output is ever simulated.

| Method | Endpoint | Body |
|---|---|---|
| GET | `/api/ai/status/` | — returns `{configured, provider, model}` |
| POST | `/api/ai/summarize-document/` | `{"document_id": 4}` |
| POST | `/api/ai/extract-info/` | `{"document_id": 4}` → parties, key dates, amounts, obligations, risks |
| POST | `/api/ai/summarize-case/` | `{"case_id": 2}` |
| POST | `/api/ai/search-assist/` | `{"query": "high priority property disputes"}` |

---

## Status codes

| Code | Meaning |
|---|---|
| 200 / 201 / 204 | OK / Created / Deleted |
| 400 | Validation error — body lists field errors |
| 401 / 403 | Not authenticated / role not permitted |
| 404 | Not found **or** outside your role's scope |
| 503 | AI provider not configured |
