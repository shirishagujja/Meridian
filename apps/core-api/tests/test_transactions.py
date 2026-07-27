def _create_account(client, headers, name="Checking"):
    response = client.post(
        "/api/v1/accounts",
        json={"name": name, "type": "checking", "current_balance_minor": 100000},
        headers=headers,
    )
    return response.json()["id"]


def test_create_and_list_transaction(client, auth_headers):
    account_id = _create_account(client, auth_headers)

    create = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "merchant_name": "Blue Bottle Coffee",
            "amount_minor": -650,
            "txn_date": "2026-07-01",
        },
        headers=auth_headers,
    )
    assert create.status_code == 201

    listing = client.get("/api/v1/transactions", headers=auth_headers)
    assert listing.status_code == 200
    assert len(listing.json()) == 1
    assert listing.json()[0]["merchant_name"] == "Blue Bottle Coffee"


def test_filter_transactions_by_search_query(client, auth_headers):
    account_id = _create_account(client, auth_headers)
    for merchant, amount in [("Blue Bottle Coffee", -650), ("Netflix", -1599), ("Employer Payroll", 250000)]:
        client.post(
            "/api/v1/transactions",
            json={
                "account_id": account_id,
                "merchant_name": merchant,
                "amount_minor": amount,
                "txn_date": "2026-07-01",
            },
            headers=auth_headers,
        )

    response = client.get("/api/v1/transactions", params={"q": "netflix"}, headers=auth_headers)
    assert response.status_code == 200
    results = response.json()
    assert len(results) == 1
    assert results[0]["merchant_name"] == "Netflix"


def test_cannot_create_transaction_on_another_users_account(client, auth_headers):
    account_id = _create_account(client, auth_headers)

    other_user = client.post(
        "/api/v1/auth/register",
        json={"email": "mallory@example.com", "password": "correct-horse-battery"},
    )
    other_headers = {"Authorization": f"Bearer {other_user.json()['access_token']}"}

    response = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "merchant_name": "Unauthorized purchase",
            "amount_minor": -9999,
            "txn_date": "2026-07-01",
        },
        headers=other_headers,
    )
    assert response.status_code == 404
