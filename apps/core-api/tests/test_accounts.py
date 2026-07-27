def test_create_and_list_account(client, auth_headers):
    create = client.post(
        "/api/v1/accounts",
        json={"name": "Everyday Checking", "type": "checking", "currency": "USD", "current_balance_minor": 150000},
        headers=auth_headers,
    )
    assert create.status_code == 201
    account = create.json()
    assert account["name"] == "Everyday Checking"

    listing = client.get("/api/v1/accounts", headers=auth_headers)
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_update_and_delete_account(client, auth_headers):
    create = client.post(
        "/api/v1/accounts",
        json={"name": "Savings", "type": "savings", "current_balance_minor": 0},
        headers=auth_headers,
    )
    account_id = create.json()["id"]

    update = client.patch(
        f"/api/v1/accounts/{account_id}",
        json={"current_balance_minor": 5000},
        headers=auth_headers,
    )
    assert update.status_code == 200
    assert update.json()["current_balance_minor"] == 5000

    delete = client.delete(f"/api/v1/accounts/{account_id}", headers=auth_headers)
    assert delete.status_code == 204

    get_after_delete = client.get(f"/api/v1/accounts/{account_id}", headers=auth_headers)
    assert get_after_delete.status_code == 404


def test_cannot_access_another_users_account(client, auth_headers):
    create = client.post(
        "/api/v1/accounts",
        json={"name": "Ada's Checking", "type": "checking", "current_balance_minor": 1000},
        headers=auth_headers,
    )
    account_id = create.json()["id"]

    other_user = client.post(
        "/api/v1/auth/register",
        json={"email": "mallory@example.com", "password": "correct-horse-battery"},
    )
    other_headers = {"Authorization": f"Bearer {other_user.json()['access_token']}"}

    response = client.get(f"/api/v1/accounts/{account_id}", headers=other_headers)
    assert response.status_code == 404
