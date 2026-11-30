# Competitor Analysis & SWOT — JetFood

## Competitor Analysis

| Competitor | What they do well | Weak points | How JetFood is different |
|---|---|---|---|
| **Wolt** | Polished mobile UX, fast courier dispatch, live map tracking. | High commission fees for local restaurants; limited transparency in review moderation. | JetFood provides transparent role-based restaurant/order management, moderated 4-criteria reviews, and an open analytics/reporting module. |
| **Glovo** | Wide multi-category delivery, promo codes, multiple payment methods. | Generic customer support bots that often fail to explain order/payment state accurately. | JetFood uses a backend-grounded AI assistant (`support/assistant.py`) that reads real order/payment/JetPoints state and redacts PII before LLM calls. |
| **Chocofood** | Strong local Almaty restaurant coverage and local payment support. | Older UI patterns and limited courier A-to-B route planning tools inside the web dashboard. | JetFood combines a modern Angular 21 SPA, Leaflet A-to-B route saving for couriers, and tiered JetPoints cashback with an immutable ledger. |

---

## SWOT Analysis

| Strengths | Weaknesses |
|---|---|
| - Modular full-stack architecture (Django 5.2.13 + DRF + Angular 21) with 10 backend apps.<br>- Strong data integrity: DB `CHECK`/`UNIQUE` constraints + `278` backend & `201` frontend tests.<br>- Grounded AI support chat with PII redaction and trilingual UI (`EN`, `RU`, `KZ`). | - Uses SQLite (`db.sqlite3`) by default instead of PostgreSQL for high-concurrency production.<br>- Configured for local development (`localhost:4200` / `localhost:8000`) without cloud deployment yet.<br>- 5 demo restaurants still need full dish catalog entries. |
| **Opportunities** | **Threats** |
| - Deploy to cloud (Docker + PostgreSQL) with real payment gateway webhooks.<br>- Expand AI assistant for personalized dish recommendations.<br>- Add mobile push notifications and WebSocket live courier GPS. | - Strong competition from established aggregators (Wolt, Glovo, Yandex Eats).<br>- Security risks around payment webhooks and PII if `.env` secrets are misconfigured.<br>- Delivery SLA delays during peak hours. |
