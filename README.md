# Illegal Building Complaint System

A Django web application for KCCA's Building Control Section to receive,
review, and resolve citizen complaints about illegal/non-compliant building
developments.

## The process this implements

**Citizen -> Physical Planner -> Supervisor -> Director (go-ahead) -> Supervisor (final approval)**

1. Citizen accesses the web application and submits a complaint: division,
   location, description, a **required** formal letter upload, and
   **required** contact details (name, phone, email) - no login needed.
2. The system validates the form inline (field-specific errors) and
   generates a unique reference number. The complaint category is assigned
   automatically behind the scenes - citizens are not asked to classify it.
3. The complaint is **automatically forwarded** to Building Control and
   assigned to the Physical Planner responsible for that division - no
   manual triage step.
4. The Physical Planner reviews the complaint (including the uploaded
   letter) and submits a recommendation: findings + suggested way forward
   (close / warn / enforce).
5. The Supervisor reviews the full complaint (including the letter and the
   citizen's contact details) and sends it to the **Director** for a
   go-ahead - optionally CC'ing hierarchy contacts (Manager, Deputy
   Director) by email, purely for their awareness.
6. The **Director** reviews the same full detail and either gives the
   **Go-Ahead** or puts the complaint **On Hold** (with required comments
   explaining why).
7. Only once the Director has given the go-ahead can the Supervisor give
   **final approval** - enforced server-side (the approval page 404s until
   the go-ahead exists, not just hidden in the UI).
8. On approval, the Supervisor may add an **optional message for the
   citizen** describing how it was resolved. Action is taken, the complaint
   is marked resolved, and the citizen is notified (including that message,
   if provided). If the Director puts it on hold, it returns to the
   Supervisor's queue to be re-sent once addressed.

## Actors

| Actor | Login? | Role |
|---|---|---|
| Citizen | No | Submits and tracks complaints; must provide contact details and a formal letter |
| Physical Planner | Yes | Investigates, recommends a way forward |
| Supervisor, Building Control | Yes | Sends to Director, gives final approval, can leave a citizen-facing resolution message |
| Director, Physical Planning | Yes | Gives go-ahead or puts on hold |
| System Administrator | Yes (Django admin) | Manages categories, divisions, staff, hierarchy CC contacts |

## What's implemented

- **Citizen flow (no login):** landing page, complaint form with only
  Division / Location / Description / Formal Letter (required upload) /
  Contact Details (required), inline field-specific validation errors,
  automatic duplicate-report detection (same division + similar location
  within 72 hours), unique reference number generation (`PP-2026-00001`),
  automatic assignment to the division's Physical Planner, confirmation
  page with copy-to-clipboard reference number, public tracking by
  reference number - showing the current status, or, once resolved, a
  green "Resolved" badge plus the Supervisor's optional message on how it
  was solved.
- **Physical Planner:** "My Assigned Complaints" queue, review + submit
  recommendation (findings, close/warn/enforce, optional site visit date);
  sees the full complaint, including the uploaded letter.
- **Supervisor:** queue showing what needs sending to the Director vs. what's
  ready for final approval; send-to-Director form (with optional hierarchy
  CC + note); final approval form (approve -> resolved + citizen notified,
  or return to Physical Planner) with an optional citizen-facing resolution
  message - **only reachable after the Director's go-ahead**. Sees the full
  complaint, including the letter and citizen's contact details.
- **Director:** queue of pending go-ahead requests; decision form (Go-Ahead
  or Hold - Hold requires a comment explaining why). Sees the full
  complaint, including the letter.
- **System Administrator:** Django admin for `HierarchyRecipient` (CC
  contacts), `ComplaintCategory`, `Division`, staff `User` accounts, and
  read-only visibility into every complaint/report/decision.
- **Full audit trail:** every status change recorded in
  `ComplaintStatusHistory`, including who changed it (or "system" if
  automatic) and when.

## Getting started

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Uses SQLite by default - nothing else needed for local dev.
python manage.py migrate
python manage.py seed_demo_data   # divisions, categories, demo staff + superuser + hierarchy contacts
python manage.py runserver
```

Then visit:
- `http://127.0.0.1:8000/` - citizen landing page
- `http://127.0.0.1:8000/staff/login/` - staff login
- `http://127.0.0.1:8000/django-admin/` - admin panel

**Demo accounts** (all created by `seed_demo_data`):

| Username | Role | Division | Password |
|---|---|---|---|
| planner_central | Physical Planner | Central | ksirs-demo-2026 |
| planner_kawempe | Physical Planner | Kawempe | ksirs-demo-2026 |
| supervisor1 | Supervisor, Building Control | All divisions | ksirs-demo-2026 |
| director1 | Director, Physical Planning | All divisions | ksirs-demo-2026 |
| admin | System Administrator (superuser) | - | ksirs-admin-2026 |

## Switching to PostgreSQL

```bash
export USE_POSTGRES=true
export DB_NAME=ksirs
export DB_USER=ksirs_user
export DB_PASSWORD=yourpassword
export DB_HOST=localhost
export DB_PORT=5432
```

Then `pip install psycopg2-binary` (already in requirements.txt), create the
database/user in Postgres, and run `python manage.py migrate` again.

## Running the smoke test

`smoke_test.py` exercises the full process end-to-end: landing page, form
validation (including required letter + required contact details), auto
category assignment, automatic Planner assignment, Planner recommendation,
Supervisor's send-to-Director step (with full complaint/letter visibility),
Director's go-ahead/hold decision (including that Hold requires a comment),
the server-side-enforced block on early approval, final approval with an
optional citizen-facing resolution message, resolution, citizen
notification, full audit trail, and public tracking (including the
resolution message).

```bash
python3 smoke_test.py
```

## Project layout

```
ksirs_config/        # Django project settings/urls
accounts/            # User (Planner/Supervisor/Director/Admin), Division, HierarchyRecipient, staff login
complaints/          # Complaint, categories, attachments, audit trail, citizen views, auto-assignment
inspections/         # InspectionReport + Physical Planner's review/recommendation views
approvals/           # DirectorGoAheadRequest + ApprovalAction (incl. citizen_message) + Supervisor/Director views
notifications/       # Notification log + send_sms/send_email/notify_* helpers
dashboard/           # Staff dashboard (role-scoped, links to the right queue)
templates/           # All HTML templates (Bootstrap 5)
static/css/           # Custom design tokens on top of Bootstrap (KCCA-inspired palette)
```
