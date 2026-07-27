from datetime import date, datetime, timezone, timedelta
from uuid import UUID

from sqlalchemy import Column, Date, DateTime, Integer, String, Table, Text, Uuid, create_engine, func, select
from sqlalchemy import MetaData
from sqlalchemy.orm import sessionmaker

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)

metadata = MetaData()

transactions_table = Table(
    "transactions",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("account_id", Uuid),
    Column("category_id", Uuid, nullable=True),
    Column("merchant_name", String),
    Column("amount_minor", Integer),
    Column("txn_date", Date),
)

alerts_table = Table(
    "alerts",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("user_id", Uuid),
    Column("alert_type", String),
    Column("severity", String),
    Column("title", String),
    Column("detail", Text),
    Column("related_transaction_id", Uuid, nullable=True),
    Column("created_at", DateTime(timezone=True)),
)


def find_duplicate_charge(
    account_id: UUID, merchant_name: str, amount_minor: int, txn_date: date, exclude_transaction_id: UUID
) -> UUID | None:
    since = txn_date - timedelta(days=2)
    with SessionLocal() as session:
        return session.execute(
            select(transactions_table.c.id).where(
                transactions_table.c.account_id == account_id,
                transactions_table.c.merchant_name == merchant_name,
                transactions_table.c.amount_minor == amount_minor,
                transactions_table.c.txn_date >= since,
                transactions_table.c.txn_date <= txn_date,
                transactions_table.c.id != exclude_transaction_id,
            )
        ).scalars().first()


def average_category_spend(account_id: UUID, category_id: UUID, before: date, lookback_days: int = 90) -> tuple[float, int]:
    since = before - timedelta(days=lookback_days)
    with SessionLocal() as session:
        row = session.execute(
            select(func.avg(func.abs(transactions_table.c.amount_minor)), func.count())
            .where(
                transactions_table.c.account_id == account_id,
                transactions_table.c.category_id == category_id,
                transactions_table.c.amount_minor < 0,
                transactions_table.c.txn_date >= since,
                transactions_table.c.txn_date < before,
            )
        ).one()
        avg_amount, count = row
        return float(avg_amount or 0), int(count or 0)


def most_recent_prior_amount(
    account_id: UUID, merchant_name: str, before: date, exclude_transaction_id: UUID
) -> int | None:
    with SessionLocal() as session:
        return session.execute(
            select(transactions_table.c.amount_minor)
            .where(
                transactions_table.c.account_id == account_id,
                transactions_table.c.merchant_name == merchant_name,
                transactions_table.c.txn_date < before,
                transactions_table.c.id != exclude_transaction_id,
            )
            .order_by(transactions_table.c.txn_date.desc())
            .limit(1)
        ).scalars().first()


def create_alert(
    alert_id: UUID,
    user_id: UUID,
    alert_type: str,
    severity: str,
    title: str,
    detail: str,
    related_transaction_id: UUID | None,
) -> None:
    with SessionLocal() as session:
        session.execute(
            alerts_table.insert().values(
                id=alert_id,
                user_id=user_id,
                alert_type=alert_type,
                severity=severity,
                title=title,
                detail=detail,
                related_transaction_id=related_transaction_id,
                created_at=datetime.now(timezone.utc),
            )
        )
        session.commit()
