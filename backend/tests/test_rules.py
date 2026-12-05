import os
import unittest

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Point import-time engine in backend.app.core.database to in-memory SQLite
# so importing backend modules never attempts to connect to PostgreSQL.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SMTP_USER"] = ""
os.environ["SMTP_PASSWORD"] = ""

from backend.app.core.database import Base  # noqa: E402
from backend.app.core.dependencies import get_current_user  # noqa: E402
from backend.app.core.security import create_password_reset_token  # noqa: E402
from backend.app.accounts.routes import login, register  # noqa: E402
from backend.app.accounts.schemas import UserCreate, UserLogin  # noqa: E402
from backend.app.budgets.models import Budget  # noqa: E402
from backend.app.budgets.routes import delete_budget, get_budgets, set_budget  # noqa: E402
from backend.app.budgets.schemas import BudgetCreate  # noqa: E402
from backend.app.categories.routes import (  # noqa: E402
    create_category,
    delete_category,
    get_categories,
    update_category,
)
from backend.app.categories.schemas import CategoryCreate, CategoryUpdate  # noqa: E402
from backend.app.goals.routes import (  # noqa: E402
    create_goal,
    delete_goal,
    get_goals,
    update_goal,
)
from backend.app.goals.schemas import GoalCreate, GoalUpdate  # noqa: E402
from backend.app.notifications.models import Notification  # noqa: E402
from backend.app.notifications.routes import get_notifications  # noqa: E402
from backend.app.notifications.services import create_notification_if_not_exists  # noqa: E402
from backend.app.subscriptions.routes import (  # noqa: E402
    create_subscription,
    delete_subscription,
    get_subscriptions,
)
from backend.app.subscriptions.schemas import SubscriptionCreate  # noqa: E402
from backend.app.transactions.routes import (  # noqa: E402
    create_transaction,
    delete_transaction,
    get_transactions,
    update_transaction,
)
from backend.app.transactions.schemas import TransactionCreate, TransactionUpdate  # noqa: E402


class FinTrackRulesTestCase(unittest.TestCase):
    """Automated backend tests mapping directly to the five rules in DESIGN.md."""

    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        self.TestingSessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=self.engine
        )
        Base.metadata.create_all(bind=self.engine)
        self.db = self.TestingSessionLocal()

    def tearDown(self) -> None:
        self.db.close()
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    def _register_and_auth_user(self, email: str, name: str = "Test User"):
        register(
            UserCreate(email=email, password="secret123", full_name=name),
            db=self.db,
        )
        token_obj = login(UserLogin(email=email, password="secret123"), db=self.db)
        return get_current_user(token=token_obj.access_token, db=self.db)

    # RULE 1: User Account Isolation Rule
    def test_rule1_user_account_isolation(self) -> None:
        # Missing or wrong-type (password_reset) tokens must fail with HTTP 401
        with self.assertRaises(HTTPException) as missing_ctx:
            get_current_user(token=None, db=self.db)
        self.assertEqual(missing_ctx.exception.status_code, 401)

        alice = self._register_and_auth_user("alice@fintrack.test", name="Alice")
        bob = self._register_and_auth_user("bob@fintrack.test", name="Bob")

        reset_token = create_password_reset_token(alice.email)
        with self.assertRaises(HTTPException) as wrong_type_ctx:
            get_current_user(token=reset_token, db=self.db)
        self.assertEqual(wrong_type_ctx.exception.status_code, 401)

        # Alice creates a Transaction, Goal, Budget, and Subscription
        alice_tx = create_transaction(
            TransactionCreate(
                title="Rent Payment",
                amount=15000.0,
                type="expense",
                category="Housing & Rent",
                date="2026-11-01",
            ),
            current_user=alice,
            db=self.db,
        )
        alice_goal = create_goal(
            GoalCreate(name="Laptop Fund", target=80000.0),
            current_user=alice,
            db=self.db,
        )
        alice_budget = set_budget(
            BudgetCreate(
                category_name="Food & Dining", amount_limit=5000.0, month_year="2026-11"
            ),
            current_user=alice,
            db=self.db,
        )
        alice_sub = create_subscription(
            SubscriptionCreate(
                name="Netflix",
                amount=499.0,
                billing_cycle="monthly",
                next_billing_date="2026-12-01",
            ),
            current_user=alice,
            db=self.db,
        )

        # Bob must see zero records from Alice
        self.assertEqual(
            get_transactions(
                type=None, category=None, search=None, start_date=None, end_date=None,
                limit=100, offset=0, current_user=bob, db=self.db
            ),
            [],
        )
        self.assertEqual(get_goals(current_user=bob, db=self.db), [])
        self.assertEqual(get_subscriptions(status_filter=None, current_user=bob, db=self.db), [])

        # Cross-user update and delete attempts must return 404
        for fn in [
            lambda: update_transaction(alice_tx.id, TransactionUpdate(amount=1.0), current_user=bob, db=self.db),
            lambda: delete_transaction(alice_tx.id, current_user=bob, db=self.db),
            lambda: delete_goal(alice_goal.id, current_user=bob, db=self.db),
            lambda: delete_budget(alice_budget.id, current_user=bob, db=self.db),
            lambda: delete_subscription(alice_sub.id, current_user=bob, db=self.db),
        ]:
            with self.assertRaises(HTTPException) as err:
                fn()
            self.assertEqual(err.exception.status_code, 404)

    # RULE 2: Positive Monetary & Binary Polarity Rule
    def test_rule2_positive_monetary_and_binary_polarity(self) -> None:
        user = self._register_and_auth_user("rules2@fintrack.test")

        # Zero, negative, and non-binary types rejected at Pydantic schema boundary
        for bad_kwargs in [
            {"title": "Zero", "amount": 0, "type": "expense", "category": "Shopping", "date": "2026-11-05"},
            {"title": "Neg", "amount": -100, "type": "income", "category": "Salary & Income", "date": "2026-11-05"},
            {"title": "BadType", "amount": 500, "type": "transfer", "category": "Shopping", "date": "2026-11-05"},
        ]:
            with self.assertRaises(ValidationError):
                TransactionCreate(**bad_kwargs)

        with self.assertRaises(ValidationError):
            BudgetCreate(category_name=None, amount_limit=0, month_year="2026-11")
        with self.assertRaises(ValidationError):
            GoalCreate(name="Bad Goal", target=-50)
        with self.assertRaises(ValidationError):
            SubscriptionCreate(name="Bad Sub", amount=0, next_billing_date="2026-12-01")

        # Valid transaction rounds amount to 2 decimals and honors paymentMethod alias
        tx = create_transaction(
            TransactionCreate(
                title="Coffee",
                amount=199.996,
                type="expense",
                category="Food & Dining",
                paymentMethod="UPI (Google Pay / PhonePe / Paytm)",
                date="2026-11-05",
            ),
            current_user=user,
            db=self.db,
        )
        self.assertEqual(tx.amount, 200.0)
        self.assertEqual(tx.type, "expense")
        self.assertEqual(tx.payment_method, "UPI (Google Pay / PhonePe / Paytm)")

    # RULE 3: System Category Immutability & Unique Name Rule
    def test_rule3_system_category_immutability_and_unique_names(self) -> None:
        user = self._register_and_auth_user("rules3@fintrack.test")

        # 11 default System Categories are auto-seeded
        cats = get_categories(type=None, current_user=user, db=self.db)
        system_cats = [c for c in cats if c.is_system]
        self.assertEqual(len(system_cats), 11)

        # System Categories cannot be updated or deleted (404)
        sys_id = system_cats[0].id
        with self.assertRaises(HTTPException) as edit_err:
            update_category(sys_id, CategoryUpdate(name="Hacked"), current_user=user, db=self.db)
        self.assertEqual(edit_err.exception.status_code, 404)

        with self.assertRaises(HTTPException) as del_err:
            delete_category(sys_id, current_user=user, db=self.db)
        self.assertEqual(del_err.exception.status_code, 404)

        # Case-insensitive duplicate against System Category rejected with 400
        with self.assertRaises(HTTPException) as dup_sys_err:
            create_category(CategoryCreate(name="food & dining", type="expense"), current_user=user, db=self.db)
        self.assertEqual(dup_sys_err.exception.status_code, 400)

        # Custom Category creation succeeds, duplicate fails (400), deletion succeeds
        custom = create_category(
            CategoryCreate(name="Pet Care", icon="🐾", color="mint", type="expense"),
            current_user=user,
            db=self.db,
        )
        self.assertFalse(custom.is_system)

        with self.assertRaises(HTTPException) as dup_custom_err:
            create_category(CategoryCreate(name="pet care", type="expense"), current_user=user, db=self.db)
        self.assertEqual(dup_custom_err.exception.status_code, 400)

        res = delete_category(custom.id, current_user=user, db=self.db)
        self.assertEqual(res["message"], "Category deleted successfully")

    # RULE 4: Unique Monthly Budget Allocation & Deduplicated Alert Rule
    def test_rule4_unique_monthly_budget_upsert_and_dedup(self) -> None:
        user = self._register_and_auth_user("rules4@fintrack.test")

        # Setting the same (category_name, month_year) twice upserts instead of duplicating
        set_budget(
            BudgetCreate(category_name="Food & Dining", amount_limit=4000.0, month_year="2026-11"),
            current_user=user,
            db=self.db,
        )
        set_budget(
            BudgetCreate(category_name="Food & Dining", amount_limit=5000.0, month_year="2026-11"),
            current_user=user,
            db=self.db,
        )
        set_budget(
            BudgetCreate(category_name=None, amount_limit=20000.0, month_year="2026-11"),
            current_user=user,
            db=self.db,
        )
        self.assertEqual(self.db.query(Budget).count(), 2)

        # Spend 4,200 (84% of 5,000) -> Near Ceiling (>= 80%), not Over Budget
        create_transaction(
            TransactionCreate(
                title="Dinner", amount=4200.0, type="expense", category="Food & Dining", date="2026-11-10"
            ),
            current_user=user,
            db=self.db,
        )
        overview_84 = get_budgets(month="2026-11", current_user=user, db=self.db)
        cat_84 = overview_84.category_budgets[0]
        self.assertEqual(cat_84.percentage_spent, 84.0)
        self.assertTrue(cat_84.is_near_ceiling)
        self.assertFalse(cat_84.is_over_budget)
        self.assertEqual(cat_84.remaining_amount, 800.0)

        # Spend 1,000 more (104%) -> Over Budget
        create_transaction(
            TransactionCreate(
                title="Lunch", amount=1000.0, type="expense", category="Food & Dining", date="2026-11-12"
            ),
            current_user=user,
            db=self.db,
        )
        overview_104 = get_budgets(month="2026-11", current_user=user, db=self.db)
        cat_104 = overview_104.category_budgets[0]
        self.assertEqual(cat_104.percentage_spent, 104.0)
        self.assertTrue(cat_104.is_over_budget)
        self.assertEqual(cat_104.remaining_amount, 0.0)

        # Deduplication helper prevents duplicate notifications inside 24h window
        first = create_notification_if_not_exists(
            self.db, user_id=user.id, title="Test Budget Alert", message="Msg 1", type="warning", recent_hours=24
        )
        second = create_notification_if_not_exists(
            self.db, user_id=user.id, title="Test Budget Alert", message="Msg 2", type="warning", recent_hours=24
        )
        self.assertIsNotNone(first)
        self.assertIsNone(second)
        self.assertEqual(
            self.db.query(Notification).filter(Notification.title == "Test Budget Alert").count(), 1
        )

    # RULE 5: Goal Deposit & Milestone Rule (Backend Goal State + Alert)
    def test_rule5_goal_deposit_and_milestone_notification(self) -> None:
        user = self._register_and_auth_user("rules5@fintrack.test")

        goal = create_goal(
            GoalCreate(name="Emergency Fund", target=10000.0, current=2000.0),
            current_user=user,
            db=self.db,
        )

        # Partial deposit increments current without firing Goal Achieved notification
        dep1 = update_goal(goal.id, GoalUpdate(deposit=3000.0), current_user=user, db=self.db)
        self.assertEqual(dep1.current, 5000.0)
        self.assertEqual(get_notifications(current_user=user, db=self.db).unread_count, 0)

        # Completing deposit reaches target and fires Goal Achieved notification
        dep2 = update_goal(goal.id, GoalUpdate(deposit=5000.0), current_user=user, db=self.db)
        self.assertEqual(dep2.current, 10000.0)

        notifs = get_notifications(current_user=user, db=self.db)
        self.assertEqual(notifs.unread_count, 1)
        self.assertEqual(notifs.notifications[0].type, "success")
        self.assertIn("Goal Achieved: Emergency Fund", notifs.notifications[0].title)


if __name__ == "__main__":
    unittest.main(verbosity=2)
