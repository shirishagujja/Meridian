from app.db import average_category_spend, find_duplicate_charge, most_recent_prior_amount
from libs.events.schemas import AlertRaised, TransactionEnriched

_SPEND_SPIKE_MULTIPLIER = 3.0
_MIN_HISTORY_FOR_SPIKE = 5
_PRICE_INCREASE_THRESHOLD = 1.05  # a 5%+ jump on a recurring charge is worth flagging


def detect_anomalies(enriched: TransactionEnriched) -> list[AlertRaised]:
    alerts: list[AlertRaised] = []

    duplicate_id = find_duplicate_charge(
        enriched.account_id, enriched.merchant_name, enriched.amount_minor, enriched.txn_date, enriched.transaction_id
    )
    if duplicate_id is not None:
        alerts.append(
            AlertRaised(
                user_id=enriched.user_id,
                alert_type="duplicate_charge",
                severity="warning",
                title=f"Possible duplicate charge at {enriched.merchant_name}",
                detail=(
                    f"Two charges of the same amount from {enriched.merchant_name} landed within two days "
                    f"of each other on {enriched.txn_date}."
                ),
                related_transaction_id=enriched.transaction_id,
            )
        )

    if enriched.amount_minor < 0 and enriched.category_id is not None:
        avg_amount, count = average_category_spend(enriched.account_id, enriched.category_id, enriched.txn_date)
        if count >= _MIN_HISTORY_FOR_SPIKE and abs(enriched.amount_minor) > avg_amount * _SPEND_SPIKE_MULTIPLIER:
            alerts.append(
                AlertRaised(
                    user_id=enriched.user_id,
                    alert_type="spend_spike",
                    severity="warning",
                    title=f"Unusually large {enriched.category_name or 'category'} charge",
                    detail=(
                        f"{enriched.merchant_name} charged you more than {_SPEND_SPIKE_MULTIPLIER:.0f}x your "
                        f"typical spend in this category over the last 90 days."
                    ),
                    related_transaction_id=enriched.transaction_id,
                )
            )

    if enriched.is_recurring and enriched.amount_minor < 0:
        prior_amount = most_recent_prior_amount(
            enriched.account_id, enriched.merchant_name, enriched.txn_date, enriched.transaction_id
        )
        if (
            prior_amount is not None
            and prior_amount < 0
            and abs(enriched.amount_minor) > abs(prior_amount) * _PRICE_INCREASE_THRESHOLD
        ):
            alerts.append(
                AlertRaised(
                    user_id=enriched.user_id,
                    alert_type="subscription_price_increase",
                    severity="info",
                    title=f"{enriched.merchant_name} price increase",
                    detail=(
                        f"Your recurring charge from {enriched.merchant_name} went from "
                        f"${abs(prior_amount) / 100:.2f} to ${abs(enriched.amount_minor) / 100:.2f}."
                    ),
                    related_transaction_id=enriched.transaction_id,
                )
            )

    return alerts
