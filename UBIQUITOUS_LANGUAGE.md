# FinTrack — Ubiquitous Language Specification

Canonical domain vocabulary for **FinTrack** (Personal Financial Management Platform). Every term below reflects the real product domain—not generic framework wrappers—and maps directly to the codebase.

---

## 1. Domain Terms

### Identity & Access Management

| Term | Definition | Aliases to avoid | Named in code at |
|---|---|---|---|
| **User Account** | Registered person owning an isolated financial workspace identified by a unique email address. | Customer, Profile, Client | `backend/app/accounts/models.py:5` (`User`), `backend/app/accounts/schemas.py:29` (`UserResponse`) |
| **Authentication Provider** | Credential authority verifying identity: `local` (email + bcrypt) or `google` (OIDC ID token). | Login mode, Auth type | `backend/app/accounts/models.py:12` (`auth_provider`), `backend/app/accounts/routes.py:55,131` |
| **Access Token** | Signed HS256 JWT authorizing Bearer API requests for 24 hours (`1440` minutes). | Session key, Cookie | `backend/app/core/security.py:24` (`create_access_token`), `backend/app/core/config.py:11` |
| **Password Reset Token** | Short-lived (`15`-minute) signed JWT bound to a User Account email for credential recovery. | Temporary password, Reset pin | `backend/app/core/security.py:41` (`create_password_reset_token`), `backend/app/core/security.py:53` (`verify_password_reset_token`) |

### Financial Ledger & Categories (Core Domain)

| Term | Definition | Aliases to avoid | Named in code at |
|---|---|---|---|
| **Transaction** | Recorded monetary movement (`amount > 0`) on a `YYYY-MM-DD` date belonging to one User Account. | Payment, Record, Movement, Entry | `backend/app/transactions/models.py:6` (`Transaction`), `backend/app/transactions/schemas.py:5` (`TransactionBase`) |
| **Transaction Type** | Binary polarity of a Transaction: strictly `income` (Inflow) or `expense` (Outflow). | Direction, Flow, Debit/Credit | `backend/app/transactions/models.py:13` (`type`), `backend/app/transactions/schemas.py:8` |
| **Inflow** | Monetary value credited to the ledger (`type == "income"`), increasing Net Balance. | Money in, Receipt | `backend/app/transactions/routes.py:103` (`total_income`), `frontend/src/components/ReportModal.jsx:89,282` (`totalInflow`) |
| **Outflow** | Monetary value debited from the ledger (`type == "expense"`), reducing Net Balance and consuming Budget limits. | Money out, Burn | `backend/app/transactions/routes.py:104` (`total_expenses`), `frontend/src/components/ReportModal.jsx:90,286` (`totalOutflow`) |
| **Payment Method** | Financial settlement instrument used for a Transaction or Subscription (e.g., UPI, Credit Card, Net Banking, Cash). | Wallet, Card type, Account | `backend/app/transactions/models.py:18` (`payment_method`), `frontend/src/pages/HomePage.jsx:65` (`PAYMENT_METHODS`) |
| **Category** | Taxonomic group classifying Transactions as either an immutable System Category (`is_system=True`) or a user-created Custom Category (`is_system=False`). | Tag, Label, Folder | `backend/app/categories/models.py:6` (`Category`), `backend/app/categories/routes.py:18` (`SYSTEM_CATEGORIES`) |

### Budgeting & Spending Control (Core Domain)

| Term | Definition | Aliases to avoid | Named in code at |
|---|---|---|---|
| **Master Budget Ceiling** | Overall monthly expenditure limit across all Outflows for a User Account (`category_name = None`). | Monthly limit, Max spend | `backend/app/budgets/models.py:13` (`category_name`), `backend/app/budgets/routes.py:62` (`overall_budget_resp`) |
| **Category Budget** | Monthly spending cap scoped to one Category and one Billing Period (`YYYY-MM`). | Sub-budget, Cap | `backend/app/budgets/models.py:22` (`uq_user_category_month_budget`), `backend/app/budgets/routes.py:79-96` |
| **Billing Period** | Gregorian calendar month (`YYYY-MM`) over which Outflows are summed against Budget limits. | Cycle, Timeframe | `backend/app/budgets/models.py:15` (`month_year`), `backend/app/budgets/schemas.py:9` |
| **Budget Utilization** | Percentage of a budget limit consumed by Outflows in the Billing Period: `(spent / limit) * 100`. | Spend percent, Budget progress | `backend/app/budgets/routes.py:65,82` (`percentage_spent`), `frontend/src/pages/HomePage.jsx:1006` (`budgetSpentPct`) |
| **Remaining Buffer** | Unspent liquidity before reaching a budget limit: `max(0, limit - spent)`. | Leftover money, Free balance | `backend/app/budgets/routes.py:73,90` (`remaining_amount`), `frontend/src/pages/HomePage.jsx:1007` (`budgetRemaining`) |

### Savings Goals & Subscriptions

| Term | Definition | Aliases to avoid | Named in code at |
|---|---|---|---|
| **Savings Goal** | Named asset accumulation objective with a positive monetary Target Amount, funded `current` balance, and optional Target Deadline. | Piggy bank, Locker, Vault, Jar | `backend/app/goals/models.py:6` (`SavingsGoal`), `backend/app/goals/schemas.py:5` (`GoalBase`) |
| **Goal Deposit** | Incremental positive contribution that adds to `SavingsGoal.current` and records a linked Outflow Transaction under `Investments & Dividends`. | Transfer in, Add money | `backend/app/goals/schemas.py:23` (`deposit`), `backend/app/goals/routes.py:93-94`, `frontend/src/pages/HomePage.jsx:601` (`handleDepositToGoal`) |
| **Subscription** | Recurring service commitment (`active`, `paused`, or `cancelled`) tracked with a Billing Cycle and `next_billing_date`. | Recurring bill, Standing order | `backend/app/subscriptions/models.py:5` (`Subscription`), `backend/app/subscriptions/schemas.py:5` |
| **Billing Cycle** | Recurrence frequency of a Subscription (`monthly`, `annual`, or `weekly`). | Frequency, Interval | `backend/app/subscriptions/models.py:12` (`billing_cycle`), `backend/app/subscriptions/routes.py:53-59` |
| **Monthly Recurring Burn** | Normalized monthly Outflow committed across all `active` Subscriptions: `monthly + (annual / 12) + (weekly * 4.33)`. | Fixed cost, Auto-debit total | `backend/app/subscriptions/routes.py:49-60` (`total_monthly_burn`), `frontend/src/components/SubscriptionsManager.jsx:134` (`totalMonthlyBurn`) |

### Analytics, Notifications & Reports

| Term | Definition | Aliases to avoid | Named in code at |
|---|---|---|---|
| **Savings Rate** | Percentage of Inflow retained as Net Surplus: `max(0, (surplus / inflow) * 100)`. | Retained earnings % | `backend/app/transactions/routes.py:107-109` (`savings_rate`), `frontend/src/pages/AnalyticsPage.jsx:110` |
| **Notification** | Persistent alert record (`info`, `warning`, `alert`, or `success`) emitted by budget, goal, or renewal rules with a deduplication window. | Email, Message | `backend/app/notifications/models.py:5` (`Notification`), `backend/app/notifications/services.py:10` |
| **Financial Statement** | Auditable summary and itemized ledger report for a `startDate`–`endDate` Statement Period, exportable via CSV, JSON, or CSS print PDF. | Invoice, Bill, Slip | `frontend/src/components/ReportModal.jsx:16` (`ReportModal`), `frontend/src/components/StatementPreviewModal.jsx:16` (`StatementPreviewModal`) |

---

## 2. Flagged Ambiguities

The following ambiguities currently exist across the codebase where **one word means two things** or **two words mean one thing**. Each entry specifies which canonical term wins.

| # | Ambiguity Pattern | Conflicting Usages Observed in Code | Which One Wins (Canonical Decision) |
|---|---|---|---|
| 1 | **Two words for one concept:** `payment_method` vs `paymentMethod` *(and `Net Banking` vs `Bank Transfer`)* | Backend ORM (`backend/app/transactions/models.py:18`) uses `payment_method`; Pydantic schemas (`backend/app/transactions/schemas.py:13,29`) accept both via `AliasChoices('payment_method', 'paymentMethod')`; frontend (`frontend/src/pages/HomePage.jsx:84,562,629,1507`) mixes both. Meanwhile `PAYMENT_METHODS` (`HomePage.jsx:69`) defines `'Net Banking'`, whereas Goal Deposit (`HomePage.jsx:622,666`) logs `'Bank Transfer'`. | **`Payment Method`** (`payment_method` in API/DB contracts) wins over `paymentMethod`; **`'Net Banking'`** wins over `'Bank Transfer'`. |
| 2 | **Two words for one concept:** `annual` vs `yearly` *(Billing Cycle)* | Summary normalization in `backend/app/subscriptions/routes.py:54` and `frontend/src/components/SubscriptionsManager.jsx:140` explicitly check `cycle == "annual" or cycle == "yearly"`, while card suffix rendering (`SubscriptionsManager.jsx:507`) checks only `sub.billing_cycle === 'annual'`. | **`annual`** wins as the canonical Billing Cycle token (`monthly \| annual \| weekly`). |
| 3 | **Two words for one concept:** `Savings Goal` vs `Vault` *(and `Deposit` vs `Transfer`)* | Backend model & routes (`backend/app/goals/models.py:6`, `routes.py:16`) use `SavingsGoal` / `/goals`, and UI headings say "Savings Goal", yet local storage keys and profile export labels (`frontend/src/pages/HomePage.jsx:289`, `frontend/src/pages/ProfilePage.jsx:153,169`) still use `fintrack_vaults` / `vaults`, and deposits (`HomePage.jsx:616`) create a `"Transfer to ..."` transaction. | **`Savings Goal`** wins over `Vault`; **`Goal Deposit`** wins over `Transfer`. |
| 4 | **Two words for one concept:** `Net Balance` vs `Net Savings` vs `Net Cashflow` | `backend/app/transactions/routes.py:105` sets `total_balance = total_income - total_expenses`. In `frontend/src/pages/HomePage.jsx:484-486`, `netSavings` is `inc - exp` while `netBalance` adds `baseBalance = 250000` only in Demo Mode (`0` for real users). `AnalyticsPage.jsx:109` and `StatementPreviewModal.jsx:36` name `inc - exp` `netSavings`, while `ReportModal.jsx:95` names it `netCashflow`. | **`Net Surplus / Deficit`** (`Total Inflow - Total Outflow`) wins for period cash movement; **`Net Balance`** applies strictly to cumulative account balance. |
| 5 | **One word for two things:** `Budget` *(Master Ceiling vs Category Budget)* and Near-Ceiling threshold (`80%` vs `90%`) | `Budget` (`backend/app/budgets/models.py:7-23`) models both the **Master Budget Ceiling** (`category_name = None` per `budgets/routes.py:62`) and **Category Budgets**. Furthermore, `backend/app/notifications/services.py:77` references `b.is_overall` (an undefined attribute on `Budget`). Separately, `budgets/routes.py:76,93` and `notifications/services.py:90` define Near Ceiling at **`>= 80%`**, whereas `HomePage.jsx:1216` displays the `"Near Ceiling"` badge at **`>= 90%`** (and yellow bar at `> 75%` at `HomePage.jsx:1253`). | **`Master Budget Ceiling`** (`category_name IS NULL`) and **`Category Budget`** (`category_name IS NOT NULL`) win as distinct concepts; **`80%`** wins as the canonical Near-Ceiling threshold enforced on the backend. |
| 6 | **One word for two things:** `User` *(Authenticated User Account vs Demo/Guest Session)* | `User` represents a persisted DB owner (`backend/app/accounts/models.py:5`), while unauthenticated visits still pass a synthetic `activeUser` (`auth_provider: 'demo'` or `'guest'` in `frontend/src/App.jsx:43-45`) into `HomePage`, `AnalyticsPage`, and `ProfilePage`. | **`User Account`** wins exclusively for DB-authenticated owners (`isRealUser == true`); unauthenticated client state is a **Demo Session**. |
| 7 | **One word for two things:** `Category` *(Normalized Entity vs Denormalized String)* | `Category` exists as a normalized entity (`backend/app/categories/models.py:6`), and `Budget` references `category_id` (`backend/app/budgets/models.py:12`), yet `Transaction.category` (`backend/app/transactions/models.py:14`) and `Subscription.category` (`backend/app/subscriptions/models.py:14`) store raw strings (`String(100)`), and the dashboard filter dropdown (`frontend/src/pages/HomePage.jsx:1484`) iterates over hardcoded `TRANSACTION_CATEGORIES` rather than live `categories` state. | **`Category`** refers to the `categories` entity (`Category.id` / `Category.name`); string fields on Transactions and Subscriptions must match a valid `Category.name`. |
