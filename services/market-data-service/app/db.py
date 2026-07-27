from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import BigInteger, Column, DateTime, MetaData, String, Table, Uuid, create_engine, select, union
from sqlalchemy.orm import sessionmaker

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)

metadata = MetaData()

securities_table = Table(
    "securities",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("symbol", String),
    Column("latest_price_minor", BigInteger, nullable=True),
    Column("latest_price_at", DateTime(timezone=True), nullable=True),
)

holdings_table = Table(
    "holdings",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("security_id", Uuid),
)

watchlist_table = Table(
    "watchlist_items",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("security_id", Uuid),
)


def get_tracked_symbols() -> dict[str, UUID]:
    """Every symbol currently held or watchlisted by anyone — the only
    ones worth spending free-tier API quota on."""
    tracked_ids = union(
        select(holdings_table.c.security_id), select(watchlist_table.c.security_id)
    ).subquery()

    with SessionLocal() as session:
        rows = session.execute(
            select(securities_table.c.symbol, securities_table.c.id).where(
                securities_table.c.id.in_(select(tracked_ids))
            )
        ).all()
        return {symbol: security_id for symbol, security_id in rows}


def update_price(security_id: UUID, price_minor: int) -> None:
    with SessionLocal() as session:
        session.execute(
            securities_table.update()
            .where(securities_table.c.id == security_id)
            .values(latest_price_minor=price_minor, latest_price_at=datetime.now(timezone.utc))
        )
        session.commit()
