# AI Usage — JetFood (Team 11)

This document honestly describes how AI tools were used during the development and testing of **JetFood**, what each tool generated, and what our team checked or changed manually.

---

## 1. Development & Testing AI Tools

| Area / Task | AI Tool | What AI Gave Us | What We Checked or Changed |
|---|---|---|---|
| **Database `CHECK` & `UNIQUE` constraints** | ChatGPT | Syntax examples for Django `models.CheckConstraint` and conditional `UniqueConstraint`. | Wrote [backend/test_db_constraints.py](backend/test_db_constraints.py) to verify every constraint raises `IntegrityError` on invalid data and allows blank emails where expected. |
| **Promo codes & JetPoints ledger** | ChatGPT / Gemini | Initial schema ideas (`Wallet`, `LedgerEntry`, `LoyaltyPolicy`) and discount calculation structure. | Replaced floating-point balances with integer minor units, added `select_for_update()` row locking and idempotency `event_key`s in `loyalty/services.py`, and separated quote preview from checkout consumption in `orders/promotions.py`. |
| **Card payment simulation & refunds** | ChatGPT | Boilerplate DRF views/serializers for `Payment`, `PaymentAttempt`, and `PaymentRefund`. | Added `transaction.atomic()` locks, role-based queryset filtering in `payments/views.py`, and disabled local simulation when `PAYMENTS_ALLOW_LEGACY_SIMULATION` is false. |
| **Leaflet A-to-B delivery map** | ChatGPT | Initial Leaflet polyline rendering and marker interpolation code. | Fixed zero-length segment and missing-ETA edge cases (`Number.isFinite(eta)`) in `frontend/src/app/orders/delivery-route-map.ts` and verified 6 Vitest unit tests. |
| **Reviews, moderation & notifications** | ChatGPT | Validation helpers for multi-rating forms and Angular notification list layout. | Enforced `1–5` integer rating checks, JPG/PNG/WebP and 5 MB upload limits in `reviews/views.py`, and duplicate-reminder protection (`get_or_create`) in `users/notifications.py`. |
| **UI/UX & Frontend acceptance tests** | ChatGPT / Gemini / Antigravity | Test scaffolding for `commerce.acceptance.spec.ts` (30 scenarios) and live browser QA diagnosis. | Fixed `#restaurants` anchor routing on `/dashboard`, preserved cart quote on invalid promo codes, scoped `Edit order` dish dropdown to the order's restaurant, and added missing EN/RU i18n keys. |

---

## 2. Runtime AI Feature (In-App Support Assistant)

JetFood includes an AI customer support assistant in `support/assistant.py` (using the OpenAI Responses API when `OPENAI_API_KEY` is configured in `.env`).

What we implemented and verified to keep it safe and accurate:
- **PII & credential redaction:** `redact_support_text()` masks passwords, API keys, JWTs, emails, and phone numbers before any message or FAQ reaches the external model.
- **Backend grounding:** `_order_context()` injects only the authenticated customer's own order, payment, and JetPoints state so the model cannot guess or leak another user's data.
- **Deterministic fallbacks:** `support/service_answers.py` and `support/catalog_answers.py` handle core service/FAQ questions reliably, and `SupportAIUnavailable` (HTTP 503) lets users fall back to FAQ or operator escalation when the AI service is unavailable.
- **Automated evaluation:** Verified via `support/test_grounding.py`, `support/test_service_answers.py`, `support/test_catalog_answers.py`, and documented in [AI_SUPPORT_EVALUATION.txt](../AI_SUPPORT_EVALUATION.txt).
