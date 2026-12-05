# FinTrack — Testing & Verification Matrix

Automated verification mapping the five rules defined in [DESIGN.md](DESIGN.md) to [backend/tests/test_rules.py](backend/tests/test_rules.py), executed via Python's built-in `unittest` against an isolated in-memory SQLite database (`5 passed in 4.018s`).

```bash
.\venv\Scripts\python.exe -m unittest discover -s backend/tests -v
```

---

## 1. Rule-to-Test Coverage Table

| # | Rule (from `DESIGN.md`) | Test `file:line` | If untested — what stops us |
|---|---|---|---|
| 1 | **User Account Isolation Rule** — rejects missing or `password_reset` tokens with `401`, hides another User Account's records (`[]`), and rejects cross-user `PUT`/`DELETE` with `404`. | `backend/tests/test_rules.py:85-155` | Tested at router + `get_current_user` dependency layer; HTTP ASGI middleware/CORS routing is untested in-process because `httpx` is not installed for FastAPI `TestClient`. |
| 2 | **Positive Monetary & Binary Polarity Rule** — rejects `<= 0` amounts and non-`income`/`expense` types via Pydantic `ValidationError`, rounds to 2 decimals, and supports `paymentMethod` alias. | `backend/tests/test_rules.py:158-192` | Tested at Pydantic schema + `create_transaction` layer; no Vitest client-side form validation tests exist in `frontend/package.json:6-11`. |
| 3 | **System Category Immutability & Unique Name Rule** — seeds 11 `is_system=True` categories, blocks system category edit/delete (`404`), rejects case-insensitive duplicate names (`400`), and allows custom CRUD. | `backend/tests/test_rules.py:195-231` | Tested end-to-end against SQLite backend routes. |
| 4 | **Unique Monthly Budget Allocation & Deduplicated Alert Rule** — upserts unique `(user_id, category_name, month_year)` budgets, computes `80%`/`100%` utilization flags in `get_budgets`, and verifies 24h notification deduplication. | `backend/tests/test_rules.py:234-295` | **Partially tested:** end-to-end alert emission via `check_budget_triggers` (`transactions/routes.py:85-89`) is untested because `backend/app/notifications/services.py:77` checks undefined `b.is_overall`, raising an `AttributeError` silently caught by `except Exception: pass` (`transactions/routes.py:88-89`). |
| 5 | **Goal Deposit & Milestone Rule** — `PUT /goals/{id}` `deposit` increments `SavingsGoal.current` and triggers `Goal Achieved` (`success`) notification only when `current >= target`. | `backend/tests/test_rules.py:298-319` | **Partially tested:** backend goal state and milestone notification are verified, while automatic creation of the linked `Investments & Dividends` Outflow transaction lives in React (`frontend/src/pages/HomePage.jsx:615-634`) and cannot run without installing `vitest` / `@testing-library/react`. |

---

## 2. Coverage & Honesty Summary

- **How many of your five rules are tested:** **5 of 5** rules have passing automated backend tests (`3` fully covered at the backend layer: Rules 1–3; `2` partially covered at the backend layer: Rules 4–5).
- **One test you would call weak, and why:** `test_rule4_unique_monthly_budget_upsert_and_dedup` (`backend/tests/test_rules.py:234-295`) is weak because it tests `set_budget` upserts, `get_budgets` percentage flags, and `create_notification_if_not_exists` deduplication **in isolation**, stopping short of asserting that `create_transaction` actually inserts a `Notification` row—hiding the real `b.is_overall` `AttributeError` at `backend/app/notifications/services.py:77`.
