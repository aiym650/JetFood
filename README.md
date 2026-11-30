# JetFood — Food Delivery System

- **Lecture time:** `[TODO: Lecture day and time]`
- **Group number and name:** `[TODO: Group number and name]`
- **Team number:** `Team 11`
- **Project name:** `JetFood — Food Delivery System`

## Team Contributions

| Student ID | GitHub username | Contribution |
|---|---|---|
| `24B031086` | `Erb01` | Testing, analytics, reports, order summary, integrations, A-to-B delivery map, AI support chat, frontend acceptance tests |
| `24B031744` | | System analysis and role updates, delivery status notifications and UI design, moderated feedback & rating system |
| `24B032047` | `aiym650` | Database `CHECK`/`UNIQUE` constraints, backend–frontend–database integration, card payment simulation and refunds |
| `24B031924` | | Backend core, frontend API integration, DRF serializers, menu and restaurant classification |
| `24B032072` | | Authentication and role access, admin/manager/courier workflows, promo codes, JetPoints cashback, user flow |
| `24B032221` | | Backend password protection, UI/UX testing (20 UI/UX & 30 frontend tests), bug reporting and fixes |

---

## What the System Does

**JetFood** is a full-stack, role-based food delivery web platform built with **Django 5.2.13 + Django REST Framework** (backend), **Angular 21 + TypeScript + Leaflet** (frontend), and **SQLite** (`db.sqlite3`).

It supports four roles (`customer`, `manager`, `delivery`, `admin`/`analyst`):
- **Customers** browse restaurants and categorized menus, apply promo codes and **JetPoints** cashback (`5%`/`7%`/`10%` + second-order bonus), pay online or cash on delivery, track orders and A-to-B delivery routes on a Leaflet map, submit moderated reviews, and ask the backend-grounded AI support assistant.
- **Restaurant managers** manage menus, confirm orders, advance preparation statuses, and assign couriers.
- **Couriers** save A-to-B delivery routes and update delivery completion statuses.
- **Admins & analysts** manage users/roles, moderate reviews, monitor payments/refunds, view analytics, and export reports.

---

## Status of Demo Components

| Component | Status | Details |
|---|---|---|
| **5+ Functions** | **Works** | Auth & role dashboards (`users/`), restaurant & menu catalog (`restaurants/`), cart/promo/orders (`orders/`), payments & refunds (`payments/`), JetPoints ledger (`loyalty/`), moderated reviews (`reviews/`), Leaflet A-to-B route map, grounded AI support (`support/`), analytics & reports (`analytics/`, `reports/`). |
| **Multi-language** | **Works** | Full `EN` / `RU` / `KZ` language switcher across landing, auth, dashboard, restaurants, orders, profile, payments, and support chat (`frontend/src/app/i18n/`). |
| **Search** | **Works** | Live search and filtering for restaurants (by name, cuisine, branch address), menu categories, and FAQ/catalog queries. |
| **Admin panel** | **Works** | Django Admin (`/admin/`) plus in-app Angular Admin/Manager panels (`/admin`, `/analytics`, `/reports`, `/integration`). |

---

## How to Run

### 1. Backend (Django)
```powershell
copy .env.example .env
py manage.py migrate
py manage.py seed_service_faq
py manage.py create_demo_roles
py manage.py runserver
```
> `create_demo_roles` creates `demo_admin`, `demo_manager`, and `demo_courier` and prints one-time random passwords in the terminal (no passwords or API keys are stored in the repository).

### 2. Frontend (Angular)
```powershell
cd frontend
npm install
npm start
```
Open `http://localhost:4200/` (Django Admin: `http://localhost:8000/admin/`).

### 3. Tests
```powershell
# Backend tests (278 tests)
py manage.py test --settings=backend.test_settings --noinput

# Frontend tests (201 tests)
cd frontend
npm test -- --watch=false
```

---

## Documentation & Links
- Project docs (aim, objectives, competitor analysis, SWOT, Use-Case & ER diagrams): [docs/README.md](docs/README.md)
- AI tools & verification log: [AI_USAGE.md](AI_USAGE.md)
- Setup, financial rules, and payment configuration: [COMMERCE_IMPLEMENTATION.txt](COMMERCE_IMPLEMENTATION.txt), [PAYMENT_SETUP_RU.txt](PAYMENT_SETUP_RU.txt)
- JetPoints loyalty rules: [JETPOINTS_IMPLEMENTATION.txt](JETPOINTS_IMPLEMENTATION.txt)
- Test & AI evaluation reports: [FRONTEND_TEST_REPORT.md](FRONTEND_TEST_REPORT.md), [AI_SUPPORT_EVALUATION.txt](AI_SUPPORT_EVALUATION.txt)
