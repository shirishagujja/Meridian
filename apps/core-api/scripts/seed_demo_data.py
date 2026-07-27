"""One-off script: seeds goals, budgets, an investment account, and holdings
for a given user so the full app UI has realistic data to show. Run inside
the core-api container: `python -m scripts.seed_demo_data user@example.com`
"""

import sys
from datetime import date

from sqlalchemy import select

import app.accounts.models  # noqa: F401
import app.alerts.models  # noqa: F401
import app.auth.models  # noqa: F401
import app.budgets.models  # noqa: F401
import app.categories.models  # noqa: F401
import app.goals.models  # noqa: F401
import app.insights.models  # noqa: F401
import app.institutions.models  # noqa: F401
import app.investments.models  # noqa: F401
import app.networth.models  # noqa: F401
import app.transactions.models  # noqa: F401
from app.accounts.models import Account
from app.auth.models import User
from app.budgets.models import Budget
from app.core.db import SessionLocal
from app.goals.models import Goal
from app.investments.models import Holding, Security


def get_or_create_security(db, symbol: str, name: str) -> Security:
    security = db.scalar(select(Security).where(Security.symbol == symbol))
    if security is None:
        security = Security(symbol=symbol, name=name)
        db.add(security)
        db.flush()
    return security


def main(email: str) -> None:
    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            print(f"No user with email {email}")
            return

        brokerage = db.scalar(
            select(Account).where(Account.user_id == user.id, Account.name == "Robinhood Brokerage")
        )
        if brokerage is None:
            brokerage = Account(
                user_id=user.id,
                name="Robinhood Brokerage",
                type="investment",
                currency="USD",
                current_balance_minor=0,
            )
            db.add(brokerage)
            db.flush()
            print(f"Created investment account {brokerage.id}")
        else:
            print("Investment account already exists, reusing it")

        holdings_seed = [
            ("TSLA", "Tesla, Inc.", 12, 265000),
            ("AAPL", "Apple Inc.", 25, 462500),
            ("VTI", "Vanguard Total Stock Market ETF", 15, 375000),
            ("NVDA", "NVIDIA Corporation", 8, 96000),
        ]
        for symbol, name, qty, cost_minor in holdings_seed:
            security = get_or_create_security(db, symbol, name)
            existing = db.scalar(
                select(Holding).where(Holding.account_id == brokerage.id, Holding.security_id == security.id)
            )
            if existing is None:
                db.add(Holding(account_id=brokerage.id, security_id=security.id, quantity=qty, cost_basis_minor=cost_minor))
                print(f"Added holding {symbol} x{qty}")

        goals_seed = [
            ("Emergency Fund", 1_000_000, 620_000, date(2026, 12, 31)),
            ("Vacation to Japan", 500_000, 180_000, date(2027, 4, 1)),
            ("New Car Down Payment", 800_000, 95_000, date(2027, 9, 1)),
        ]
        for name, target, current, target_date in goals_seed:
            existing = db.scalar(select(Goal).where(Goal.user_id == user.id, Goal.name == name))
            if existing is None:
                db.add(
                    Goal(
                        user_id=user.id,
                        name=name,
                        target_amount_minor=target,
                        current_amount_minor=current,
                        target_date=target_date,
                    )
                )
                print(f"Added goal {name}")

        month = date(2026, 7, 1)
        budgets_seed = [
            ("Food & Dining", 40000),
            ("Transportation", 15000),
            ("Shopping", 20000),
            ("Entertainment", 8000),
            ("Bills & Utilities", 25000),
            ("Housing", 150000),
        ]
        from app.categories.models import Category

        cat_rows = {row.name: row.id for row in db.scalars(select(Category))}
        for cat_name, amount in budgets_seed:
            category_id = cat_rows.get(cat_name)
            if category_id is None:
                continue
            existing = db.scalar(
                select(Budget).where(Budget.user_id == user.id, Budget.category_id == category_id, Budget.month == month)
            )
            if existing is None:
                db.add(Budget(user_id=user.id, category_id=category_id, month=month, amount_minor=amount))
                print(f"Added budget {cat_name} = {amount}")

        db.commit()
        print("Done.")
    finally:
        db.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python -m scripts.seed_demo_data <email>")
        sys.exit(1)
    main(sys.argv[1])
