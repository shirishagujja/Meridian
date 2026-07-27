"""One-off: re-run the rules categorizer against every still-uncategorized
transaction. Run inside the enrichment-service container:
`python -m scripts.backfill_categories`
"""

from sqlalchemy import select

from app.categorizer import categorize_by_rules
from app.db import SessionLocal, categories_table, transactions_table


def main() -> None:
    with SessionLocal() as session:
        category_ids = {
            row.name: row.id for row in session.execute(select(categories_table)).all()
        }
        uncategorized = session.execute(
            select(transactions_table.c.id, transactions_table.c.merchant_name).where(
                transactions_table.c.category_id.is_(None)
            )
        ).all()

        updated = 0
        for row in uncategorized:
            category_name = categorize_by_rules(row.merchant_name)
            if category_name is None:
                continue
            category_id = category_ids.get(category_name)
            if category_id is None:
                continue
            session.execute(
                transactions_table.update()
                .where(transactions_table.c.id == row.id)
                .values(category_id=category_id)
            )
            updated += 1

        session.commit()
        print(f"Checked {len(uncategorized)} uncategorized transactions, updated {updated}.")


if __name__ == "__main__":
    main()
