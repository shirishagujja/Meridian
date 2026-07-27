from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import Boolean, Column, Date, DateTime, MetaData, String, Table, Uuid, create_engine, select
from sqlalchemy.orm import sessionmaker

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)

metadata = MetaData()

# Minimal column subsets of tables owned by core-api. Enrichment-service
# only needs to read categories and update one column on transactions —
# it does not own this schema and never runs migrations against it.
categories_table = Table(
    "categories",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("name", String),
)

transactions_table = Table(
    "transactions",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("account_id", Uuid),
    Column("merchant_name", String),
    Column("category_id", Uuid, nullable=True),
    Column("txn_date", Date),
    Column("pending", Boolean),
    Column("created_at", DateTime(timezone=True)),
)


def get_category_id_by_name(name: str) -> UUID | None:
    with SessionLocal() as session:
        return session.execute(
            select(categories_table.c.id).where(categories_table.c.name == name)
        ).scalar_one_or_none()


def set_transaction_category(transaction_id: UUID, category_id: UUID) -> None:
    with SessionLocal() as session:
        session.execute(
            transactions_table.update()
            .where(transactions_table.c.id == transaction_id)
            .values(category_id=category_id)
        )
        session.commit()


def count_prior_occurrences(account_id: UUID, merchant_name: str, before: date, lookback_days: int = 40) -> int:
    since = before - timedelta(days=lookback_days)
    with SessionLocal() as session:
        rows = session.execute(
            select(transactions_table.c.id).where(
                transactions_table.c.account_id == account_id,
                transactions_table.c.merchant_name == merchant_name,
                transactions_table.c.txn_date >= since,
                transactions_table.c.txn_date < before,
            )
        ).all()
        return len(rows)
