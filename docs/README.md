# JetFood — Project Documentation (BIS Team 11)

## Problem and Users
Customers in Almaty need a unified, transparent way to browse local restaurants, apply promo codes or loyalty bonuses, pay online or by cash, and track their delivery route in real time. At the same time, restaurant managers, couriers, and platform administrators need a single role-based system to confirm orders, assign couriers, moderate reviews, monitor payments, and analyze sales performance.

**Target user roles:**
- **Customer (`customer`)**
- **Restaurant Manager (`manager`)**
- **Courier (`delivery`)**
- **Administrator & Analyst (`admin`, `analyst`)**

## Aim
To build a full-stack, role-based food delivery web platform (**JetFood**) that automates ordering, hosted/cash payments, JetPoints loyalty rewards, real-time delivery tracking, AI customer support, and business analytics.

## Objectives
1. Implement secure token-based authentication and role-based access control (`customer`, `manager`, `delivery`, `analyst`, `admin`) with database-level `CHECK` and `UNIQUE` constraints.
2. Provide a restaurant catalog, menu classification, cart checkout with promo codes, JetPoints cashback (`5%`/`7%`/`10%` + second-order bonus), and payment processing with refund requests.
3. Support end-to-end order lifecycle tracking (`pending` → `confirmed` → `preparing` → `ready_for_pickup` → `delivering` → `delivered`) with an interactive A-to-B Leaflet delivery map and status notifications.
4. Build a grounded AI support chat with PII redaction, FAQ fallback, and operator escalation, plus moderated multi-criteria customer reviews.
5. Verify system reliability through automated Django backend tests (`278` tests) and Angular/Vitest frontend tests (`201` tests).

## Contents
- [Competitor Analysis & SWOT](competitor_analysis_and_swot.md)
- [Use-Case Diagram](use_case_diagram.md)
- [ER Diagram](er_diagram.md)
