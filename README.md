# FinTrack — Personal Financial Management Platform

**FinTrack** is a full-stack Personal Financial Management (PFM) platform standardized in Indian Rupees (INR, ₹). It enables individuals to manage daily inflows and outflows, organize expenses across system and custom categories, enforce monthly and category-level spending ceilings, track savings goals and recurring subscriptions, receive proactive alerts, analyze spending patterns, and export CSV, JSON, or printable PDF financial statements.

---

## Live URL

- **Live Web App (Vercel):** https://fintrack-eight-inky.vercel.app/
- **Backend API & Swagger Docs (Render):** https://fintrack-6e4y.onrender.com/docs *(frontend `/api/*` requests are proxied via [frontend/vercel.json](frontend/vercel.json#L1-L8))*
- **Render FastAPI Build Command:**
  ```bash
  pip install -r requirements.txt && pip install "fastapi==0.141.1" "psycopg[binary]" requests
  ```

---

## Run Locally (5 Commands)

**Prerequisites:** Python 3.10+, Node.js 18+ (PostgreSQL optional — defaults to SQLite via `DATABASE_URL` in [backend/app/core/config.py](backend/app/core/config.py#L15)).

```bash
# 1. Create and activate a Python virtual environment (macOS/Linux: python3 -m venv venv && source venv/bin/activate)
python -m venv venv; .\venv\Scripts\activate

# 2. Install backend dependencies
pip install -r requirements.txt

# 3. Install frontend dependencies
npm --prefix frontend install

# 4. Start the FastAPI backend server (Terminal 1 — http://127.0.0.1:8000)
python -m uvicorn backend.app.main:app --reload

# 5. Start the React + Vite frontend dev server (Terminal 2 — http://localhost:5173)
npm --prefix frontend run dev
```

Vite proxies `/api/*` requests locally to `http://127.0.0.1:8000` ([frontend/vite.config.js](frontend/vite.config.js#L13-L19)).

---

## Tech Stack

| Layer | Technologies | Implementation Notes |
|---|---|---|
| **Frontend** | React 18, Vite 5, Tailwind CSS 3, Axios, Lucide React, `@react-oauth/google` | Single-page glassmorphic dashboard, `@media print` A4 PDF statement styling ([frontend/src/index.css](frontend/src/index.css#L73-L130)), Demo Mode `localStorage` fallback. |
| **Backend** | Python, FastAPI, SQLAlchemy 2.0, Pydantic v2 / `pydantic-settings`, Uvicorn | Modular domain packages (`accounts`, `transactions`, `categories`, `budgets`, `goals`, `subscriptions`, `notifications`) mounted in [backend/app/main.py](backend/app/main.py#L43-L49). |
| **Database** | PostgreSQL (Production via `psycopg` / `psycopg2-binary`), SQLite (Local / Test) | Engine & session management in [backend/app/core/database.py](backend/app/core/database.py#L6-L29) with strict `user_id` tenant isolation. |
| **Auth & Security** | HS256 JWT (`python-jose`), `bcrypt`, Google OAuth 2.0 (`google-auth`) | 24h Access Tokens, 15m Password Reset Tokens ([backend/app/core/security.py](backend/app/core/security.py#L24-L62)), `get_current_user` dependency ([backend/app/core/dependencies.py](backend/app/core/dependencies.py#L17-L45)). |
| **Email Delivery** | Brevo HTTPS REST API (Port 443) + SMTP fallback (`465` / `587` / `2525`) | Campus-firewall-resilient reset emails in [backend/app/core/email.py](backend/app/core/email.py#L14-L172). |
| **Testing & Hosting** | Python `unittest` + in-memory SQLite (`StaticPool`), Vercel (Frontend), Render (API + DB) | Domain rule verification in [backend/tests/test_rules.py](backend/tests/test_rules.py). |

---

## Core Modules (Short Overview)

1. **Accounts & Authentication (`backend/app/accounts/`):** Email/password registration and login, Google OAuth2 sign-in, JWT session verification, profile updates (`PATCH /auth/me`), in-app password change, and email-based password reset.
2. **Transactions Ledger (`backend/app/transactions/`):** Full CRUD for positive `income` (Inflow) and `expense` (Outflow) records, search by title/category/mood, date filtering, `limit`/`offset` pagination, summary metrics, and Payment Method tracking (UPI, Credit/Debit Card, Net Banking, Cash, Brokerage).
3. **Category Management (`backend/app/categories/`):** Auto-seeds 11 immutable System Categories (`is_system = True`) and supports user-owned Custom Categories with custom emojis, colors, and case-insensitive uniqueness validation.
4. **Budget Management (`backend/app/budgets/`):** Upserts a monthly **Master Budget Ceiling** (`category_name = NULL`) and **Category Budgets** per `YYYY-MM` Billing Period, calculating live spend, Remaining Buffer, and `>= 80%` Near-Ceiling / `> 100%` Over-Budget utilization flags.
5. **Savings Goals (`backend/app/goals/`):** Target-based savings goals with funded percentage bars, deadlines, incremental Goal Deposits, and linked `Investments & Dividends` Outflow ledger entries.
6. **Subscriptions Tracker (`backend/app/subscriptions/`):** Tracks `active`, `paused`, and `cancelled` subscriptions (`monthly`, `annual`, `weekly`), quick presets (Netflix, Spotify, Prime, WiFi, etc.), upcoming 3-day renewal countdowns, and normalized **Monthly Recurring Burn**.
7. **Notifications & Alerts (`backend/app/notifications/`):** Persistent unread badge bell drawer (`NotificationBell.jsx`), automatic 3-day subscription renewal alerts, `Goal Achieved` milestone alerts, and deduplicated notification persistence (`create_notification_if_not_exists`).
8. **Financial Analytics (`frontend/src/pages/AnalyticsPage.jsx`):** Timeframe filtering (`30d`, `90d`, `1y`, `all`), monthly Income vs. Expense cashflow bars, category expense distribution, daily spending intensity, and top 5 expense outlets.
9. **Reports & Financial Statements (`ReportModal.jsx`, `StatementPreviewModal.jsx`):** Date-range preset filtering (`Current Month`, `Last Month`, `Q3 2026`, custom), CSV/JSON downloads, and A4 printable PDF statements.

---

## Repository Structure

```text
FinTrack/
├── backend/
│   ├── app/
│   │   ├── core/            # Config, DB engine/session, bcrypt/JWT security, auth dependency, Brevo email adapter
│   │   ├── accounts/        # User model, register/login, Google OAuth, forgot/reset password, profile
│   │   ├── transactions/    # Ledger model, CRUD, search/filter, pagination, summary
│   │   ├── categories/      # 11 seeded System Categories + custom user categories
│   │   ├── budgets/         # Master & Category Budgets per YYYY-MM + live spend aggregation
│   │   ├── goals/           # Savings Goals CRUD & incremental deposits
│   │   ├── subscriptions/   # Recurring commitments, billing cycles & Monthly Recurring Burn
│   │   ├── notifications/   # Notification log, deduplicated alert services & mark-read routes
│   │   └── main.py          # FastAPI entrypoint, CORS setup, router registration
│   └── tests/
│       └── test_rules.py    # Automated unittest suite covering the 5 rules in DESIGN.md
├── frontend/
│   ├── src/
│   │   ├── components/      # NotificationBell, SubscriptionsManager, ReportModal, StatementPreviewModal
│   │   ├── context/         # AuthContext (JWT session bootstrap & logout)
│   │   ├── pages/           # LandingPage, HomePage, AnalyticsPage, ProfilePage, Auth pages
│   │   ├── services/api.js  # Axios client + Bearer interceptor
│   │   └── App.jsx          # View routing & Google OAuth provider
│   └── vercel.json          # Production /api/* proxy rewrite to Render
├── UBIQUITOUS_LANGUAGE.md   # Canonical domain vocabulary & flagged ambiguities
├── DESIGN.md                # 5 domain rules, 3 design decisions, 1 boundary, AI use
└── TESTING.md               # Rule-to-test matrix & gap analysis
```

---

## Evaluation Documentation

- [UBIQUITOUS_LANGUAGE.md](UBIQUITOUS_LANGUAGE.md) — Canonical domain terms, `file:line` references, and flagged semantic ambiguities.
- [DESIGN.md](DESIGN.md) — Five enforced domain rules, three design decisions with citations, one boundary, and AI usage log.
- [TESTING.md](TESTING.md) — Rule-by-rule test mapping ([backend/tests/test_rules.py](backend/tests/test_rules.py)) and honest gap analysis.
